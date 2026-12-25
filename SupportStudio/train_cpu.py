"""Offline baseline. Run from the project folder with Python 3.11."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['MKL_NUM_THREADS']='2'
import io,json,time,random,re,sys,math
from pathlib import Path
import numpy as np
import soundfile as sf
import torch
from torch import nn
from torch.nn.utils.rnn import pad_sequence
torch.set_num_threads(3)
torch.manual_seed(42)
root=Path(__file__).resolve().parent
data=root/'dataset'
out=root/('expanded' if '--expanded' in sys.argv else 'experiment')
out.mkdir(exist_ok=True)
chars='_ '+''.join(dict.fromkeys("اآأإبپتٹثجچحخدڈذرڑزژسشصضطظعغفقکگلمنںوہھءیئےؤۃ"))
vocab={c:j for j,c in enumerate(chars)}
def clean(t):
    t=t.translate(str.maketrans('يكهى','یکہی'))
    return ' '.join(''.join(c if c in vocab and c!='_' else ' ' for c in t).split())
def feature(buf):
    x,s=sf.read(buf,dtype='float32')
    if x.ndim>1:x=x.mean(1)
    if s!=16000:
        from scipy.signal import resample_poly
        g=math.gcd(s,16000)
        x=resample_poly(x,16000//g,s//g)
    x=np.pad(x,(200,200))
    frames=np.lib.stride_tricks.sliding_window_view(x,400)[::320]
    z=np.abs(np.fft.rfft(frames*np.hanning(400).astype('f'),axis=1)[:,:192])
    z=np.log(1e-5+z.reshape(len(z),64,3).mean(2))
    return torch.from_numpy(((z-z.mean(0))/(z.std(0)+.1)).astype('f'))
class Net(nn.Module):
    def __init__(self):
        super().__init__()
        self.front=nn.Sequential(nn.Conv1d(64,128,7,2,3),nn.BatchNorm1d(128),nn.GELU())
        self.blocks=nn.ModuleList(nn.Sequential(nn.Conv1d(128,128,5,padding=2*d,dilation=d),nn.BatchNorm1d(128),nn.GELU(),nn.Dropout(.1)) for d in (1,2,4,8,1))
        self.end=nn.Conv1d(128,len(chars),1)
    def forward(self,x):
        x=self.front(x.transpose(1,2))
        for block in self.blocks:x=x+block(x)
        return self.end(x).permute(2,0,1).log_softmax(-1)
def decode(x):
    return ' '.join(''.join(chars[j] for j in x.argmax(-1).unique_consecutive().tolist() if j).split())
def distance(a,b):
    p=list(range(len(b)+1))
    for i,x in enumerate(a):
        q=[i+1]
        for j,y in enumerate(b):q.append(min(p[j+1]+1,q[-1]+1,p[j]+(x!=y)))
        p=q
    return p[-1]
def read(files):
    for path in files:
        cache=Path(str(path)+'.cache')
        if cache.exists():
            import struct
            with cache.open('rb') as f:
                while h:=f.read(8):
                    a,b=struct.unpack('<II',h)
                    yield f.read(a),clean(f.read(b).decode())
            continue
        import pyarrow.parquet as pq
        for batch in pq.ParquetFile(path).iter_batches(batch_size=128,columns=['audio','transcription']):
            for r in batch.to_pylist():
                yield r['audio']['bytes'],clean(r['transcription'])
def extract(files):
    rows=[]
    for i,(x,t) in enumerate(read(files)):
        if not t:continue
        z=feature(io.BytesIO(x))
        if len(z)//2<len(t)+sum(a==b for a,b in zip(t,t[1:])):continue
        rows.append((z.half(),t))
        if i%1000==0:print('decoded',i,flush=True)
    return rows
@torch.no_grad()
def score(m,rows):
    m.eval()
    wd=cd=w=c=0
    examples=[]
    for i in range(0,len(rows),32):
        batch=rows[i:i+32]
        pred=m(pad_sequence([x.float() for x,t in batch],batch_first=True))
        for j,(x,t) in enumerate(batch):
            h=decode(pred[:(len(x)+1)//2,j])
            if len(examples)<4:examples.append(dict(reference=t,prediction=h))
            wd+=distance(t.split(),h.split());cd+=distance(t,h);w+=len(t.split());c+=len(t)
    return dict(n=len(rows),WER=wd/w,CER=cd/c,examples=examples)
def run():
    m=Net()
    if len(sys.argv)>1 and sys.argv[1]=='predict':
        m.load_state_dict(torch.load(out/'ctc.pt',map_location='cpu',weights_only=True));m.eval()
        with torch.no_grad():print(decode(m(feature(sys.argv[2])[None])[:,0]))
        return
    expanded='--expanded' in sys.argv
    paths=sorted(data.glob('train*.parquet'))
    if expanded:
        paths+=sorted(data.glob('validation*.parquet'))
        assert len(paths)==4,'Finish fetch_remaining.py first'
    if not paths:raise FileNotFoundError('Download dataset shards with chunks.py first')
    rows=extract(paths)
    assert len(rows)>100,'No usable Urdu audio'
    random.Random(42).shuffle(rows)
    n=max(1,len(rows)//20)
    valid=rows[:n];rows=rows[n:]
    print('train, dev',len(rows),len(valid),flush=True)
    opt=torch.optim.AdamW(m.parameters(),lr=.0015)
    best=float('inf')
    stats=dict(expanded=expanded,train=len(rows),dev=len(valid),epochs=[])
    resume=out/'resume.pt'
    if expanded and resume.exists():
        saved=torch.load(resume,map_location='cpu',weights_only=True)
        m.load_state_dict(saved['model']);opt.load_state_dict(saved['opt'])
        stats=saved['stats'];best=saved['best']
        random.setstate(saved['rng']);torch.set_rng_state(saved['torch'])
        for prior in range(len(stats['epochs'])):random.Random(42+prior).shuffle(rows)
    elif expanded and (root/'experiment'/'ctc.pt').exists():
        # Expanded runs are independent from the pilot and use a fresh development split.
        print('Independent expanded experiment',flush=True)
    for epoch in range(len(stats['epochs']),int(os.getenv('EPOCHS','6'))):
        m.train()
        random.Random(42+epoch).shuffle(rows)
        losses=[]
        for i in range(0,len(rows),32):
            batch=rows[i:i+32]
            x=pad_sequence([a.float() for a,t in batch],batch_first=True)
            y=torch.tensor([vocab[c] for a,t in batch for c in t])
            opt.zero_grad()
            prob=m(x)
            loss=nn.functional.ctc_loss(prob,y,[(len(a)+1)//2 for a,t in batch],[len(t) for a,t in batch],zero_infinity=True)
            loss.backward()
            nn.utils.clip_grad_norm_(m.parameters(),5)
            opt.step()
            losses.append(loss.item())
        metrics=score(m,valid)
        stats['epochs'].append(dict(epoch=epoch+1,loss=float(np.mean(losses)),dev_CER=metrics['CER'],dev_WER=metrics['WER']))
        print(stats['epochs'][-1],flush=True)
        if metrics['CER']<best:
            best=metrics['CER'];torch.save(m.state_dict(),out/'ctc.pt')
        (out/'results.json').write_text(json.dumps(stats,indent=2),encoding='utf8')
        if expanded:
            tmp=out/'pending.pt'
            torch.save(dict(model=m.state_dict(),opt=opt.state_dict(),stats=stats,best=best,rng=random.getstate(),torch=torch.get_rng_state()),tmp)
            tmp.replace(resume)
    m.load_state_dict(torch.load(out/'ctc.pt',map_location='cpu',weights_only=True))
    stats['test']=score(m,extract(sorted(data.glob('test*.parquet'))))
    (out/'results.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2),encoding='utf8')
    print(stats['test']['WER'],stats['test']['CER'])
if __name__=='__main__':run()

