import bpy, math, os
from mathutils import Vector
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
def mat(name,color,metal=0,rough=.4):
 m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
 p=m.node_tree.nodes.get('Principled BSDF'); p.inputs['Base Color'].default_value=(*color,1); p.inputs['Metallic'].default_value=metal; p.inputs['Roughness'].default_value=rough
 return m
paint=mat('Metallic blue',(.025,.15,.45),.7,.24)
rubber=mat('Rubber',(.025,.025,.025),0,.8)
glass=mat('Dark glass',(.04,.07,.09),.4,.15)
def box(name,loc,scale,material,bevel=.12):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=bpy.context.object; o.name=name; o.dimensions=scale; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); o.data.materials.append(material)
 b=o.modifiers.new('Rounded edges','BEVEL'); b.width=bevel; b.segments=4
 if hasattr(o.data, 'use_auto_smooth'): o.data.use_auto_smooth=True
 o.modifiers.new('Normals','WEIGHTED_NORMAL'); return o
box('Body',(0,0,.65),(1.9,4.3,.65),paint,.25)
box('Cabin',(0,-.2,1.12),(1.45,1.9,.55),glass,.23)
for x in (-.95,.95):
 for y in (-1.35,1.35):
  bpy.ops.mesh.primitive_cylinder_add(vertices=48,radius=.38,depth=.26,location=(x,y,.39),rotation=(0,math.pi/2,0)); o=bpy.context.object; o.name='Wheel'; o.data.materials.append(rubber)
os.makedirs('output',exist_ok=True)
bpy.ops.export_scene.gltf(filepath='output/test-car.glb',export_format='GLB')
box('Studio floor',(0,0,-.08),(200,200,.1),mat('Floor',(.12,.12,.12)),.01)
def aim(o,p): o.rotation_euler=(Vector(p)-o.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add(location=(6,-8,4)); cam=bpy.context.object; aim(cam,(0,0,.6)); bpy.context.scene.camera=cam
for loc,power,size in [((4,-3,6),1800,5),((-4,2,4),1400,4),((0,5,6),2000,4)]:
 bpy.ops.object.light_add(type='AREA',location=loc); o=bpy.context.object; o.data.energy=power; o.data.shape='DISK'; o.data.size=size; aim(o,(0,0,.5))
s=bpy.context.scene; s.render.engine='CYCLES'; s.cycles.samples=64; s.cycles.use_denoising=False; s.render.resolution_x=960; s.render.resolution_y=540; s.render.resolution_percentage=100; s.render.filepath='output/preview.png'
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('output/test-car.blend'))
bpy.ops.render.render(write_still=True)
