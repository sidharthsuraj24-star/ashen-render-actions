import bpy, os, runpy, pathlib, zipfile, json
root=pathlib.Path(__file__).resolve().parent.parent
os.chdir(root)
config=json.loads((root/'blender_pipeline/job.json').read_text())
job=root/'blender_pipeline'/('import_coupe.py' if config.get('asset')=='generic_coupe' else 'interior.py')
if not job.is_file(): raise FileNotFoundError(job)
# Existing script creates the baseline scene and output files.
os.environ['ASHEN_GPU_ONLY']='1'
runpy.run_path(str(job),run_name='__main__')
s=bpy.context.scene
s.render.engine='CYCLES'
p=bpy.context.preferences.addons['cycles'].preferences
gpu=False
for backend in ('OPTIX','CUDA'):
 try:
  p.compute_device_type=backend
  p.get_devices()
  for d in p.devices: d.use=d.type==backend
  if any(d.use for d in p.devices):
   gpu=True
   break
 except Exception as exc:
  print('GPU backend unavailable:',backend,type(exc).__name__)
s.cycles.device='GPU' if gpu else 'CPU'
s.cycles.use_denoising=True
s.cycles.samples=128 if gpu else 32
s.render.resolution_x=1920 if gpu else 960
s.render.resolution_y=1080 if gpu else 540
print('RENDER DEVICE:',s.cycles.device,flush=True)
s.render.resolution_percentage=100
out=root/'output'
out.mkdir(exist_ok=True)
s.render.filepath=str(out/'gpu_cockpit.png')
bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=str(out/'gpu_cockpit.blend'))
if config.get('asset')=='generic_coupe':
 from mathutils import Vector
 wheel=next(o for o in s.objects if o.name.startswith('steering-wheel-rim'))
 seat=min((o for o in s.objects if o.name.startswith('seat-back')),key=lambda o:abs(o.matrix_world.translation.x-wheel.matrix_world.translation.x))
 def midpoint(o): return sum((o.matrix_world@Vector(c) for c in o.bound_box),Vector())/8
 w=midpoint(wheel); b=midpoint(seat)
 direction=w-b; direction.z=0; direction.normalize()
 cam=s.camera
 cam.location=b+direction*.18+Vector((0,0,.22))
 cam.rotation_euler=(direction+Vector((0,0,-.10))).to_track_quat('-Z','Y').to_euler()
 cam.data.lens=22
 cam.data.clip_start=.025
 s.render.filepath=str(out/'driver.png')
 bpy.ops.render.render(write_still=True)

with zipfile.ZipFile(root/'gpu-results.zip','w',zipfile.ZIP_DEFLATED) as z:
 for name in ('cockpit.glb','gpu_cockpit.png','gpu_cockpit.blend'):
  f=out/name
  z.write(f,f.relative_to(root))
 if config.get('asset')=='generic_coupe':
  z.write(root/'imported_coupe'/'license.txt','license.txt')
  for name in ('driver.png','quality.json'): z.write(out/name,'output/'+name)
print('GPU BRIDGE SUCCESS')
