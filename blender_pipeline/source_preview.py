import bpy, pathlib, json
from mathutils import Vector
root=pathlib.Path.cwd()
out=root/'output'
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(out/'sourced.glb'))
meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
assert meshes
bpy.context.view_layer.update()
pts=[o.matrix_world@Vector(c) for o in meshes for c in o.bound_box]
lo=Vector(tuple(min(p[i] for p in pts) for i in range(3)))
hi=Vector(tuple(max(p[i] for p in pts) for i in range(3)))
center=(lo+hi)/2
scale=max(hi-lo)
assert scale>0
def aim(o): o.rotation_euler=(center-o.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add(location=center+Vector((1.5,-1.7,1.1))*scale)
cam=bpy.context.object
aim(cam)
cam.data.lens=48
cam.data.clip_start=max(scale*.001,.00001)
s=bpy.context.scene
s.camera=cam
for offset,power in [((1,-1,2),500),((-1,1,1),350)]:
    bpy.ops.object.light_add(type='AREA',location=center+Vector(offset)*scale)
    o=bpy.context.object
    o.data.energy=power*scale**2
    o.data.size=scale
    aim(o)
s.world.use_nodes=True
s.world.node_tree.nodes.get('Background').inputs['Strength'].default_value=.5
s.render.engine='CYCLES'
s.cycles.samples=24
s.render.resolution_x=960
s.render.resolution_y=540
s.render.resolution_percentage=100
s.render.filepath=str(out/'gpu_cockpit.png')
bpy.ops.render.render(write_still=True)
report=json.loads((out/'source.json').read_text())
for o in meshes: o.data.calc_loop_triangles()
report['blender_meshes']=len(meshes)
report['triangles']=sum(len(o.data.loop_triangles) for o in meshes)
(out/'source.json').write_text(json.dumps(report,indent=2))
