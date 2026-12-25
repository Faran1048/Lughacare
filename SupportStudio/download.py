import requests,pathlib
repo='HowMannyMore/urdu-audiodataset'
root=pathlib.Path(__file__).parent/'dataset'
root.mkdir(exist_ok=True)
for f in requests.get('https://huggingface.co/api/datasets/'+repo,timeout=30).json()['siblings']:
    name=f['rfilename']
    if name.endswith(('.md','.parquet')):
        dest=root/pathlib.Path(name).name
        if dest.exists(): continue
        print(name,flush=True)
        with requests.get('https://huggingface.co/datasets/'+repo+'/resolve/main/'+name,stream=True,timeout=90) as r:
            r.raise_for_status()
            with dest.with_suffix('.part').open('wb') as out:
                for chunk in r.iter_content(1048576): out.write(chunk)
            dest.with_suffix('.part').replace(dest)
