# Run in the Colab notebook kernel, not a shell.
import pathlib, subprocess, time, json, requests, runpy, re
from google.colab import userdata
ROOT=pathlib.Path('/content/ashen-bridge')
BRANCH='chatgpt-blender-connection-test'
REPO='sidharthsuraj24-star/ashen-render-actions'
headers={'Authorization':'Bearer '+userdata.get('GITHUB_TOKEN'),'Accept':'application/vnd.github+json'}
deadline=time.monotonic()+30*60
failed=set()
print('V3.4 worker ready; stop the cell to exit. Maximum polling window: 30 minutes.',flush=True)
while time.monotonic()<deadline:
    try:
        subprocess.run(['git','pull','--ff-only','origin',BRANCH],cwd=ROOT,check=True,capture_output=True)
        job=json.loads((ROOT/'blender_pipeline/job.json').read_text())
        jid=job['id']
        if not re.fullmatch(r'[a-zA-Z0-9_-]{1,64}',jid): raise ValueError('Invalid job ID')
        if jid not in failed:
            states=[requests.get(f'https://api.github.com/repos/{REPO}/contents/gpu_results/{jid}.{ext}',headers=headers,params={'ref':BRANCH},timeout=30).status_code for ext in ('zip','png','manifest.json')]
            if states==[404,404,404]:
                print('Starting job:',jid,flush=True)
                try: runpy.run_path(str(ROOT/'blender_pipeline/colab_runner.py'),run_name='__main__',init_globals={'worker_headers':headers.copy()})
                except (Exception,SystemExit) as exc:
                    failed.add(jid)
                    print('Job stopped:',type(exc).__module__,type(exc).__name__,flush=True)
            elif states[1]==200 and (states[0]==200 or states[2]==200): pass
            elif all(s in (200,404) for s in states):
                failed.add(jid)
                print('Partial upload; manual repair required:',jid,flush=True)
            else: print('GitHub status:',states,flush=True)
    except Exception as exc:
        print('Polling error:',type(exc).__name__,flush=True)
    time.sleep(30)
print('Worker polling window ended.',flush=True)
