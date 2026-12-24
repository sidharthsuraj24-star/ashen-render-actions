import bpy, os, math
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=os.path.abspath('output/cockpit.blend'))
s=bpy.context.scene
s.cycles.use_denoising=False
s.cycles.samples=64
s.render.resolution_x=1280
s.render.resolution_y=720
s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG'
cam=s.camera
def aim(o,p): o.rotation_euler=(Vector(p)-o.location).to_track_quat('-Z','Y').to_euler()
def view(loc,target,lens):
 cam.location=loc; aim(cam,target); cam.data.lens=lens
def render(name):
 s.render.filepath=os.path.abspath('output/'+name+'.png'); bpy.ops.render.render(write_still=True)
lights=[o for o in s.objects if o.type=='LIGHT']
original=[(o.data.energy,tuple(o.data.color)) for o in lights]
view((-.53,-.37,1.24),(-.48,1.1,.88),24)
render('driver_studio')
s.world.use_nodes=True
bg=s.world.node_tree.nodes.get('Background')
bg.inputs[0].default_value=(.55,.7,1,1); bg.inputs[1].default_value=.6
bpy.ops.object.light_add(type='SUN',rotation=(.5,-.5,-.6))
sun=bpy.context.object; sun.data.energy=2.5
render('driver_daylight')
sun.hide_render=True
bg.inputs[1].default_value=.025
for o,(energy,color) in zip(lights,original): o.data.energy=energy*.035
render('driver_night')
for o,(energy,color) in zip(lights,original): o.data.energy=energy; o.data.color=color
bg.inputs[1].default_value=.3
for name,loc,target,lens in [
 ('leather_closeup',(-.53,.05,.75),(-.53,-.55,.32),45),
 ('carbon_closeup',(.25,-.65,.9),(0,.1,.55),55),
 ('glass_closeup',(.1,.1,1.2),(0,.72,.96),65)]:
 view(loc,target,lens); render(name)
