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
exterior_pose=(s.camera.location.copy(),s.camera.rotation_euler.copy(),s.camera.data.lens)
s.render.filepath=str(out/'gpu_cockpit.png')
bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=str(out/'gpu_cockpit.blend'))
if config.get('asset')=='generic_coupe':
 from mathutils import Vector
 wheel=next(o for o in s.objects if o.type=='MESH' and o.data is not None and o.name.startswith('steering-wheel-rim'))
 def midpoint(o): return sum((o.matrix_world@Vector(c) for c in o.bound_box),Vector())/8
 w=midpoint(wheel)
 from bpy_extras.object_utils import world_to_camera_view
 dashboard=next(o for o in s.objects if o.type=='MESH' and o.data is not None and o.name.startswith('dashboard-base_interior'))
 windshield=next(o for o in s.objects if o.type=='MESH' and o.data is not None and o.name.startswith('glass-windshield'))
 seat=min((o for o in s.objects if o.type=='MESH' and o.data is not None and o.name.startswith('seat-bottom')),key=lambda o:abs(midpoint(o).x-w.x))
 base=midpoint(seat)
 direction=midpoint(windshield)-midpoint(dashboard)
 direction.x=0
 direction.z=0
 direction.normalize()
 side=Vector((-direction.y,direction.x,0))
 cam=s.camera
 cam.data.clip_start=.01
 report=json.loads((out/'quality.json').read_text())
 attempts=[]
 best=-1e9
 best_pose=None
 old_samples=s.cycles.samples
 s.render.resolution_percentage=40
 s.cycles.samples=10
 bpy.ops.object.light_add(type='POINT',location=base+Vector((0,0,.45)))
 fill=bpy.context.object
 fill.data.energy=35
 fill.data.shadow_soft_size=.12
 # Search seat-relative positions and score actual visible cockpit geometry.
 targets=[wheel,dashboard,windshield]
 candidates=[]
 for height in (.32,.42,.52):
  for forward in (-.12,.05,.20):
   for lateral in (0,.10,-.10):
    eye=base+direction*forward+side*lateral+Vector((0,0,height))
    aim=w.lerp(midpoint(windshield),.35)
    cam.location=eye
    cam.rotation_euler=(aim-eye).to_track_quat('-Z','Y').to_euler()
    cam.data.lens=19
    bpy.context.view_layer.update()
    deps=bpy.context.evaluated_depsgraph_get()
    hits={}
    for target in targets:
     pts=[target.matrix_world@v.co for v in list(target.data.vertices)[::max(1,len(target.data.vertices)//40)]]
     visible=0
     for pt in pts:
      uv=world_to_camera_view(s,cam,pt)
      delta=pt-eye
      if uv.z<=0 or not (0<uv.x<1 and 0<uv.y<1) or delta.length<.02: continue
      hit,loc,normal,index,obj,matrix=s.ray_cast(deps,eye,delta.normalized(),distance=delta.length+.015)
      if hit and obj.original==target: visible+=1
     hits[target.name]=visible/max(1,len(pts))
    semantic=sum(hits.values())
    candidates.append((semantic,eye.copy(),cam.rotation_euler.copy(),hits))
 for semantic,eye,rotation,hits in sorted(candidates,key=lambda c:c[0],reverse=True)[:6]:
  cam.location=eye
  cam.rotation_euler=rotation
  fill.location=eye+side*.10
  tmp=out/'driver_candidate.png'
  s.render.filepath=str(tmp)
  bpy.ops.render.render(write_still=True)
  im=bpy.data.images.load(str(tmp),check_existing=False)
  pixels=im.pixels[:]
  values=[max(pixels[i:i+3]) for i in range(0,len(pixels),4)]
  mean=sum(values)/len(values)
  visible=sum(v>.08 for v in values)/len(values)
  score=semantic*3+visible-abs(mean-.25)
  attempts.append({'eye':list(eye),'semantic_visibility':hits,'mean':mean,'visible_fraction':visible,'score':score})
  bpy.data.images.remove(im)
  if score>best:
   best=score
   best_pose=(eye.copy(),rotation.copy())
 cam.location,cam.rotation_euler=best_pose
 fill.location=cam.location+side*.10
 s.render.resolution_percentage=100
 s.cycles.samples=old_samples
 s.render.filepath=str(out/'driver.png')
 bpy.ops.render.render(write_still=True)
 selected=max(attempts,key=lambda x:x['score'])
 report['camera_attempts']=attempts
 report['geometry_candidates']=len(candidates)
 report['interior_semantic_gate']=all(v>.05 for v in selected['semantic_visibility'].values())
 report['interior_brightness_gate']=selected['visible_fraction']>.4 and selected['mean']>.10
 report['visual_review_required']=True
 # Preserve master asset; create a separate texture-reduced mobile candidate.
 bpy.ops.object.select_all(action='DESELECT')
 meshes=[o for o in s.objects if o.type=='MESH' and not any(m and m.name.lower().replace('-',' ')=='studio floor' for m in o.data.materials)]
 original_names=[o.name for o in meshes]
 # Freeze world transforms before exporting selected meshes without their parents.
 def bounds(o):
  pts=[o.matrix_world@Vector(c) for c in o.bound_box]
  return [[min(p[i] for p in pts) for i in range(3)],[max(p[i] for p in pts) for i in range(3)]]
 def wheelpart(o): return o.name.startswith(('tire-low','wheel-full'))
 report['wheel_bounds_before']={o.name:bounds(o) for o in meshes if wheelpart(o)}
 for o in meshes:
  world=o.matrix_world.copy()
  o.parent=None
  o.matrix_world=world
 bpy.context.view_layer.update()
 # Explicit opaque rubber and rim materials avoid imported alpha masking.
 for o in meshes:
  if not wheelpart(o): continue
  for mat in o.data.materials:
   if not mat or not mat.use_nodes: continue
   for bs in mat.node_tree.nodes:
    if bs.type!='BSDF_PRINCIPLED': continue
    for key,val in [('Alpha',1),('Transmission Weight',0)]:
     socket=bs.inputs[key]
     for link in list(socket.links): mat.node_tree.links.remove(link)
     socket.default_value=val
 # Export wheel assemblies as independent nodes with centered pivots.
 for o in meshes:
  if not wheelpart(o): continue
  bpy.ops.object.select_all(action='DESELECT')
  o.select_set(True)
  bpy.context.view_layer.objects.active=o
  bpy.ops.object.origin_set(type='ORIGIN_GEOMETRY',center='BOUNDS')
 bpy.ops.object.select_all(action='DESELECT')
 for o in meshes: o.select_set(True)
 bpy.context.view_layer.update()
 report['protected_meshes']=[]
 for o in meshes:
  o.select_set(True)
  o.data.calc_loop_triangles()
  if any(k in o.name.lower() for k in ('tire','wheel','rim','body','glass','windshield','headlight','brake','bumper')):
   report['protected_meshes'].append(o.name)
  elif len(o.data.loop_triangles)>500:
   mod=o.modifiers.new('Mobile candidate reduction','DECIMATE')
   mod.ratio=.65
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
 bpy.ops.export_scene.gltf(filepath=str(out/'mobile.glb'),export_format='GLB',use_selection=True,export_draco_mesh_compression_enable=False,export_apply=True)
 report['mobile_glb_bytes']=(out/'mobile.glb').stat().st_size
 report['mobile_size_gate']=report['mobile_glb_bytes']<15000000
 report['mobile_triangle_gate']=count<=60000
 # Record game-space anchors using Blender coordinates (Z up).
 report['driver_camera']={'position':list(cam.location),'rotation_euler':list(cam.rotation_euler),'lens_mm':cam.data.lens}
 tires=[o for o in meshes if o.name.startswith('tire-low')]
 report['wheel_anchors']=[{'name':o.name,'center':list(midpoint(o))} for o in tires]
 report['forward_vector']=list(direction)
 report['wheel_anchor_gate']=len(tires)==4
 report['gameplay_verified']=False
 # Render the actual exported mobile model after fresh import.
 bpy.ops.object.select_all(action='DESELECT')
 for o in meshes: o.select_set(True)
 bpy.ops.object.delete(use_global=False)
 bpy.ops.import_scene.gltf(filepath=str(out/'mobile.glb'))
 fill.hide_render=True
 cam.location,cam.rotation_euler,cam.data.lens=exterior_pose
 s.render.filepath=str(out/'mobile_preview.png')
 bpy.ops.render.render(write_still=True)
 imported=[o for o in bpy.context.selected_objects if o.type=='MESH']
 report['mobile_reimport_meshes']=len(imported)
 report['reimport_tire_count']=sum(o.name.startswith('tire-low') for o in imported)
 report['reimport_tire_gate']=report['reimport_tire_count']==4
 report['original_vehicle_meshes']=len(original_names)
 report['mobile_mesh_count_gate']=len(imported)==len(original_names)
 report['wheel_bounds_after']={o.name:bounds(o) for o in imported if wheelpart(o)}
 report['wheel_parts_after']=len(report['wheel_bounds_after'])
 report['wheel_parts_before']=len(report['wheel_bounds_before'])
 # Verify cockpit from the exported asset, not the master scene.
 cam.location,cam.rotation_euler=best_pose
 cam.data.lens=19
 fill.hide_render=False
 s.render.filepath=str(out/'mobile_driver.png')
 bpy.ops.render.render(write_still=True)
 report['mobile_driver_rendered']=True
 report['license_text']=(root/'imported_coupe'/'license.txt').read_text(errors='replace')[:12000]
 (out/'quality.json').write_text(json.dumps(report,indent=2))

with zipfile.ZipFile(root/'gpu-results.zip','w',zipfile.ZIP_DEFLATED) as z:
 for name in ('cockpit.glb','gpu_cockpit.png','gpu_cockpit.blend'):
  f=out/name
  z.write(f,f.relative_to(root))
 if config.get('asset')=='generic_coupe':
  z.write(root/'imported_coupe'/'license.txt','license.txt')
  for name in ('driver.png','quality.json','mobile.glb','mobile_preview.png','mobile_driver.png'): z.write(out/name,'output/'+name)
print('GPU BRIDGE SUCCESS')
