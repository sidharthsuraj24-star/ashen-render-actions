import json, pathlib, subprocess, requests, base64, zipfile, re, sys
from google.colab import userdata
ROOT=pathlib.Path('/content/ashen-bridge')
REPO='sidharthsuraj24-star/ashen-render-actions'
BRANCH='chatgpt-blender-connection-test'
BLENDER='/content/blender-4.5.0-linux-x64/blender'
def run(*args):
    with subprocess.Popen(args, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1) as proc:
        for line in proc.stdout:
            print(line, end='', flush=True)
        if proc.wait(): raise subprocess.CalledProcessError(proc.returncode,args)
run('git','pull','--ff-only','origin',BRANCH)
job=json.loads((ROOT/'blender_pipeline/job.json').read_text())
jid=job['id']
assert re.fullmatch(r'[a-zA-Z0-9_-]{1,64}',jid)
script=job['script']
assert script in ('blender_pipeline/gpu_bridge.py','blender_pipeline/source_preview.py'), 'Unapproved script'
headers=globals().get('worker_headers')
if headers is None:
    headers={'Authorization':'Bearer '+userdata.get('GITHUB_TOKEN'),'Accept':'application/vnd.github+json'}
url=f'https://api.github.com/repos/{REPO}/contents/gpu_results/{jid}.zip'
r=requests.get(url,headers=headers,params={'ref':BRANCH},timeout=30)
if r.status_code==200:
    print('JOB ALREADY COMPLETED:',jid)
    sys.exit(0)
if r.status_code!=404: r.raise_for_status()
script_path = (ROOT / script).resolve()
assert script_path.is_file(), f'Missing script: {script_path}'
print('Blender script:', script_path, flush=True)
(ROOT/'gpu-results.zip').unlink(missing_ok=True)
if script=='blender_pipeline/source_preview.py':
    import runpy
    runpy.run_path(str(ROOT/'blender_pipeline/source_asset.py'))['source_asset']()
run(BLENDER,'-b','--python-exit-code','1','--python',str(script_path))
if script=='blender_pipeline/source_preview.py':
    with zipfile.ZipFile(ROOT/'gpu-results.zip','w',zipfile.ZIP_DEFLATED) as z:
        for name in ('sourced.glb','source.json','gpu_cockpit.png'):
            z.write(ROOT/'output'/name,'output/'+name)

p=ROOT/'gpu-results.zip'
with zipfile.ZipFile(p) as z:
    assert z.testzip() is None
    assert 'output/gpu_cockpit.png' in z.namelist()
preview=ROOT/'output/gpu_cockpit.png'
def upload(name,data):
    endpoint=f'https://api.github.com/repos/{REPO}/contents/gpu_results/{name}'
    existing=requests.get(endpoint,headers=headers,params={'ref':BRANCH},timeout=30)
    if existing.status_code==200: return
    if existing.status_code!=404: existing.raise_for_status()
    response=requests.put(endpoint,headers=headers,json={'message':'GPU output '+name,'branch':BRANCH,'content':base64.b64encode(data).decode()},timeout=180)
    if not response.ok: print('Upload HTTP status:',response.status_code,flush=True)
    response.raise_for_status()
upload(jid+'.png',preview.read_bytes())
print('PREVIEW UPLOADED',flush=True)
if script=='blender_pipeline/source_preview.py':
    upload(jid+'.source.json',(ROOT/'output/source.json').read_bytes())
if job.get('asset')=='generic_coupe':
    upload(jid+'.driver.png',(ROOT/'output/driver.png').read_bytes())
    upload(jid+'.quality.json',(ROOT/'output/quality.json').read_bytes())
    if (ROOT/'output/mobile_preview.png').is_file():
        upload(jid+'.mobile.png',(ROOT/'output/mobile_preview.png').read_bytes())
    if (ROOT/'output/mobile_driver.png').is_file():
        upload(jid+'.mobile-driver.png',(ROOT/'output/mobile_driver.png').read_bytes())
if p.stat().st_size<=8*1024*1024:
    upload(jid+'.zip',p.read_bytes())
else:
    import hashlib
    parts=[]
    with p.open('rb') as f:
        while True:
            data=f.read(4*1024*1024)
            if not data: break
            name=f'{jid}.part{len(parts):03d}'
            upload(name,data)
            parts.append({'name':name,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()})
    upload(jid+'.manifest.json',json.dumps({'parts':parts,'bytes':p.stat().st_size}).encode())
print('JOB COMPLETE:',jid)
