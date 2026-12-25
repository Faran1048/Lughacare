"""Watch for complete files and train the expanded model once. Does not download in parallel."""
import sys,subprocess,os,time,json,hashlib
from pathlib import Path
base=Path(__file__).resolve().parent
root=base/'dataset'
target=base/'expanded'
target.mkdir(exist_ok=True)
log=target/'progress.log'
def tell(t):
    print(t,flush=True)
    with log.open('a',encoding='utf8') as f:f.write(time.strftime('%Y-%m-%d %H:%M')+' '+t+'\n')
def run():
    reader=sys.argv[1] if len(sys.argv)>1 else None
    manifest=json.loads((base/'checksums.json').read_text())
    for tick in range(360):
        files=sorted(root.glob('*.parquet'))
        if len(files)==5 and all(x.stat().st_size==manifest[x.name][0] for x in files):break
        if tick%5==0:
            tell('Waiting for dataset. Complete shards '+str(len(files))+'/5. Full-file downloads '+str(sum(x.stat().st_size for x in files+list(root.glob('*.part')))//1000000)+' MB of 1266 MB.')
        time.sleep(60)
    else:raise RuntimeError('Incomplete transfer after 6 hours. Resume downloads and restart queue.')
    for path in files:
        with path.open('rb') as file:
            if hashlib.file_digest(file,'sha256').hexdigest()!=manifest[path.name][1]:raise RuntimeError('Invalid shard '+path.name)
    tell('All five published SHA-256 checksums verified.')
    if reader:
        tell('Reading binary audio and labels')
        subprocess.run(['node','--max-old-space-size=4096',reader],check=True)
    tell('Starting expanded CPU training. Monitor expanded/results.json after each epoch.')
    with log.open('a',encoding='utf8') as f:
        subprocess.run([sys.executable,'-u',str(base/'train_cpu.py'),'--expanded'],stdout=f,stderr=subprocess.STDOUT,check=True)
    tell('Finished. Check expanded/results.json for test metrics.')
if __name__=='__main__':run()
