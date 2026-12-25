from pathlib import Path
import requests, concurrent.futures,time,hashlib
repo='HowMannyMore/urdu-audiodataset'
dest=Path(__file__).parent/'dataset'
dest.mkdir(exist_ok=True)
meta=requests.get('https://huggingface.co/api/datasets/'+repo+'?blobs=true',timeout=60).json()
def get(args):
    path,start,end=args
    part=dest/(Path(path).name+'.'+str(start))
    if part.exists() and part.stat().st_size==end-start+1:return part
    for i in range(5):
        try:
            res=requests.get('https://huggingface.co/datasets/'+repo+'/resolve/main/'+path+'?download=true',headers={'Range':f'bytes={start}-{end}'},timeout=80)
            if res.status_code==206 and res.headers['Content-Range'].startswith(f'bytes {start}-{end}/') and len(res.content)==end-start+1:
                part.write_bytes(res.content)
                return part
        except requests.RequestException:pass
        time.sleep(3*(i+1))
    raise RuntimeError(str(part))
with concurrent.futures.ThreadPoolExecutor(5) as pool:
    for f in meta['siblings']:
        path=f['rfilename']
        if not path.endswith('.parquet'):continue
        target=dest/Path(path).name
        size=f['size']
        if target.exists() and target.stat().st_size==size:continue
        chunk=4*1024*1024
        pieces=list(pool.map(get,[(path,i,min(size,i+chunk)-1) for i in range(0,size,chunk)]))
        tmp=target.with_suffix('.assemble')
        sha=hashlib.sha256()
        with tmp.open('wb') as out:
            for part in pieces:
                block=part.read_bytes()
                sha.update(block);out.write(block)
        assert tmp.stat().st_size==size and sha.hexdigest()==f['lfs']['sha256']
        tmp.replace(target)
        for part in pieces:part.unlink()
        print(target,flush=True)
