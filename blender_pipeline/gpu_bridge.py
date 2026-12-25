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
 def midpoint(o): return sum((o.matrix_world@Vector(c) for c in o.bound_box),Vector())/8
 w=midpoint(wheel)
 seat=min((o for o in s.objects if o.name.startswith('seat-back')),key=lambda o:abs(midpoint(o).x-w.x))
 b=midpoint(seat)
 direction=w-b; direction.z=0
 if direction.length<.01: direction=Vector((0,-1,0))
 direction.normalize()
 cam=s.camera
 cam.data.lens=22
 cam.data.clip_start=.015
 # Test several eye positions, with a soft cabin fill.
 bpy.ops.object.light_add(type='POINT',location=w-direction*.25+Vector((0,0,.35)))
 fill=bpy.context.object; fill.data.energy=12; fill.data.shadow_soft_size=.15
 report=json.loads((out/'quality.json').read_text())
 attempts=[]
 best=-1
 best_pose=None
 s.render.resolution_percentage=50
 old_samples=s.cycles.samples
 s.cycles.samples=12
 for back,height in [(.35,.30),(.50,.38),(.22,.25),(.42,.18),(.30,.42),(.55,.22)]:
  cam.location=w-direction*back+Vector((0,0,height))
  cam.rotation_euler=(direction+Vector((0,0,-.18))).to_track_quat('-Z','Y').to_euler()
  deps=bpy.context.evaluated_depsgraph_get()
  bpy.context.view_layer.update()
  rays=[]
  for x in (-.35,0,.35):
   for y in (-.25,0,.25):
    ray=cam.rotation_euler.to_quaternion()@Vector((x,y,-1)).normalized()
    hit,loc,normal,index,obj,matrix=s.ray_cast(deps,cam.location,ray,distance=.12)
    rays.append(bool(hit))
  obstruction=sum(rays)/len(rays)
  tmp=out/'driver_candidate.png'
  s.render.filepath=str(tmp)
  bpy.ops.render.render(write_still=True)
  im=bpy.data.images.load(str(tmp),check_existing=False)
  pixels=im.pixels[:]
  values=[max(pixels[i:i+3]) for i in range(0,len(pixels),4)]
  visible=sum(v>.035 for v in values)/len(values)
  mean=sum(values)/len(values)
  score=visible-abs(mean-.22)*.5-obstruction*2
  attempts.append({'back':back,'height':height,'visible_fraction':visible,'mean':mean,'score':score,'near_obstruction':obstruction})
  bpy.data.images.remove(im)
  if score>best:
   best=score;best_pose=(cam.location.copy(),cam.rotation_euler.copy())
 cam.location,cam.rotation_euler=best_pose
 s.render.resolution_percentage=100
 s.cycles.samples=old_samples
 s.render.filepath=str(out/'driver.png')
 bpy.ops.render.render(write_still=True)
 report['camera_attempts']=attempts
 selected=max(attempts,key=lambda a:a['score'])
 report['interior_brightness_gate']=selected['visible_fraction']>.25
 report['interior_geometry_gate']=selected['near_obstruction']<.34
 report['visual_review_required']=True
 # Preserve master asset; create a separate texture-reduced mobile candidate.
 bpy.ops.object.select_all(action='DESELECT')
 meshes=[o for o in s.objects if o.type=='MESH' and o.name!='Plane.001' and o.data.materials and not any(m and m.name=='studio-floor' for m in o.data.materials)]
 for o in meshes:
  o.select_set(True)
  o.data.calc_loop_triangles()
  if len(o.data.loop_triangles)>500:
   mod=o.modifiers.new('Mobile candidate reduction','DECIMATE')
   mod.ratio=.5
 deps=bpy.context.evaluated_depsgraph_get()
 bpy.context.view_layer.update()
 count=0
 for o in meshes:
  ev=o.evaluated_get(deps)
  mesh=ev.to_mesh()
  mesh.calc_loop_triangles()
  count+=len(mesh.loop_triangles)
  ev.to_mesh_clear()
 report['mobile_triangles']=count
 for im in bpy.data.images:
  if im.source=='FILE' and max(im.size)>1024:
   ratio=1024/max(im.size)
   im.scale(max(1,round(im.size[0]*ratio)),max(1,round(im.size[1]*ratio)))
 bpy.ops.export_scene.gltf(filepath=str(out/'mobile.glb'),export_format='GLB',use_selection=True,export_draco_mesh_compression_enable=True,export_apply=True)
 report['mobile_glb_bytes']=(out/'mobile.glb').stat().st_size
 report['mobile_size_gate']=report['mobile_glb_bytes']<15000000
 report['mobile_triangle_gate']=count<=60000
 (out/'quality.json').write_text(json.dumps(report,indent=2))

with zipfile.ZipFile(root/'gpu-results.zip','w',zipfile.ZIP_DEFLATED) as z:
 for name in ('cockpit.glb','gpu_cockpit.png','gpu_cockpit.blend'):
  f=out/name
  z.write(f,f.relative_to(root))
 if config.get('asset')=='generic_coupe':
  z.write(root/'imported_coupe'/'license.txt','license.txt')
  for name in ('driver.png','quality.json','mobile.glb'): z.write(out/name,'output/'+name)
print('GPU BRIDGE SUCCESS')
