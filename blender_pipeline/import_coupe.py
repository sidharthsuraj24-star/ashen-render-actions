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
bpy.ops.export_scene.gltf(filepath=str(out/'cockpit.glb'),export_format='GLB')
def aim(o,p):o.rotation_euler=(p-o.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.mesh.primitive_plane_add(size=scale*200,location=(center.x,center.y,lo.z-scale*.005))
floor=bpy.context.object
m=bpy.data.materials.new('Studio floor');m.diffuse_color=(.12,.12,.12,1);floor.data.materials.append(m)
bpy.ops.object.camera_add(location=center+Vector((1.25,-1.55,.85))*scale)
cam=bpy.context.object;aim(cam,center);cam.data.lens=48; bpy.context.scene.camera=cam
for offset,power,size in [((-.6,-.6,1.2),900,1.0),((.8,.2,.9),650,.8),((0,1.1,.8),1100,.7)]:
 bpy.ops.object.light_add(type='AREA',location=center+Vector(offset)*scale)
 o=bpy.context.object;o.data.energy=power*scale**2;o.data.size=size*scale;aim(o,center)
s=bpy.context.scene;s.world.color=(.18,.18,.18)
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(out/'cockpit.blend'))
print('IMPORTED MESHES:',len(meshes),'BOUNDS:',lo,hi)
