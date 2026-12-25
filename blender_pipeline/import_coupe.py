import bpy, pathlib, zipfile, math
from mathutils import Vector
root=pathlib.Path.cwd()
src=pathlib.Path('/content/generic_sport_coupe_car.zip')
if not src.is_file(): raise FileNotFoundError('Upload generic_sport_coupe_car.zip to /content first')
dest=root/'imported_coupe'
dest.mkdir(exist_ok=True)
with zipfile.ZipFile(src) as z:
 for member in z.infolist():
  if not (dest/member.filename).resolve().is_relative_to(dest.resolve()): raise ValueError('Unsafe archive path')
 z.extractall(dest)
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(dest/'scene.gltf'))
meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
assert meshes
bpy.context.view_layer.update()
pts=[o.matrix_world@Vector(c) for o in meshes for c in o.bound_box]
lo=Vector(tuple(min(p[i] for p in pts) for i in range(3)))
hi=Vector(tuple(max(p[i] for p in pts) for i in range(3)))
center=(lo+hi)/2
scale=max(hi-lo)
out=root/'output';out.mkdir(exist_ok=True)
tires=[o for o in meshes if o.name.startswith('tire-low')]
assert len(tires)==4, 'Expected four tires'
ground=min((o.matrix_world@Vector(c)).z for o in tires for c in o.bound_box)

def aim(o,p):o.rotation_euler=(p-o.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.mesh.primitive_plane_add(size=scale*200,location=(center.x,center.y,ground-scale*.0002))
floor=bpy.context.object
m=bpy.data.materials.new('Studio floor');m.use_nodes=True; bs=m.node_tree.nodes.get('Principled BSDF'); bs.inputs['Base Color'].default_value=(.055,.055,.055,1); bs.inputs['Roughness'].default_value=.55; floor.data.materials.append(m)
bpy.ops.object.camera_add(location=center+Vector((1.25,-1.55,.85))*scale)
cam=bpy.context.object;aim(cam,center);cam.data.lens=48; bpy.context.scene.camera=cam
for offset,power,size in [((-.6,-.6,1.2),110,1.0),((.8,.2,.9),65,.8),((0,1.1,.8),150,.7)]:
 bpy.ops.object.light_add(type='AREA',location=center+Vector(offset)*scale)
 o=bpy.context.object;o.data.energy=power*scale**2;o.data.size=size*scale;aim(o,center)
s=bpy.context.scene;s.world.use_nodes=True
s.world.node_tree.nodes.get('Background').inputs['Color'].default_value=(.18,.18,.18,1)
s.world.node_tree.nodes.get('Background').inputs['Strength'].default_value=.25
s.view_settings.view_transform='AgX'
for mat in bpy.data.materials:
 if not mat.use_nodes: continue
 for bs in mat.node_tree.nodes:
  if bs.type!='BSDF_PRINCIPLED': continue
  if mat.name.startswith('Glass ext'):
   for key,val in [('Base Color',(.85,.91,.96,1)),('Roughness',.08),('Metallic',0),('Transmission Weight',1),('Alpha',1)]:
    socket=bs.inputs[key]
    for link in list(socket.links): mat.node_tree.links.remove(link)
    socket.default_value=val
  elif mat.name=='car-body':
   for key,val in [('Metallic',.45),('Roughness',.27)]:
    socket=bs.inputs[key]
    for link in list(socket.links): mat.node_tree.links.remove(link)
    socket.default_value=val
   bs.inputs['Coat Weight'].default_value=.25
   bs.inputs['Coat Roughness'].default_value=.12

# Export only vehicle meshes after material corrections.
bpy.ops.object.select_all(action='DESELECT')
for o in meshes: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=str(out/'cockpit.glb'),export_format='GLB',use_selection=True)
import json
for o in meshes: o.data.calc_loop_triangles()
report={'mesh_count':len(meshes),'triangles':sum(len(o.data.loop_triangles) for o in meshes),'tire_count':len(tires),'ground_z':ground,'glb_bytes':(out/'cockpit.glb').stat().st_size,'textures':[{'name':i.name,'size':list(i.size)} for i in bpy.data.images if i.source=='FILE']}
(out/'quality.json').write_text(json.dumps(report,indent=2))
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(out/'cockpit.blend'))
print('IMPORTED MESHES:',len(meshes),'BOUNDS:',lo,hi)
