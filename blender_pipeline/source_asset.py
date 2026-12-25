import pathlib, requests, hashlib, struct, json
ROOT=pathlib.Path('/content/ashen-bridge')
URL='https://raw.githubusercontent.com/KhronosGroup/glTF-Sample-Assets/main/Models/ToyCar/glTF-Binary/ToyCar.glb'
LICENSE='https://creativecommons.org/publicdomain/zero/1.0/'
def source_asset():
    dest=ROOT/'output'
    dest.mkdir(exist_ok=True)
    path=dest/'sourced.glb'
    tmp=dest/'sourced.tmp'
    try:
        with requests.get(URL,stream=True,timeout=(15,60),allow_redirects=False) as r:
            r.raise_for_status()
            if r.status_code!=200: raise ValueError('Unexpected download status')
            n=0
            with tmp.open('wb') as f:
                for chunk in r.iter_content(65536):
                    n+=len(chunk)
                    if n>60*1024*1024: raise ValueError('Asset exceeds limit')
                    f.write(chunk)
        data=tmp.read_bytes()
        magic,version,length=struct.unpack_from('<4sII',data)
        if magic!=b'glTF' or version!=2 or length!=len(data): raise ValueError('Invalid GLB')
        size,kind=struct.unpack_from('<I4s',data,12)
        if kind!=b'JSON' or 20+size>len(data): raise ValueError('Invalid GLB JSON')
        model=json.loads(data[20:20+size])
        if any('uri' in x for x in model.get('buffers',[])+model.get('images',[])): raise ValueError('External dependencies not allowed')
        tmp.replace(path)
        report={'source':URL,'license':'CC0-1.0','license_url':LICENSE,'authors':['Guido Odendahl','Eric Chadwick'],'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'meshes':len(model.get('meshes',[]))}
        (dest/'source.json').write_text(json.dumps(report,indent=2))
        print('ASSET DOWNLOADED AND VALIDATED',flush=True)
    finally:
        tmp.unlink(missing_ok=True)
