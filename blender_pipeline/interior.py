import bpy, math, os
from mathutils import Vector
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
def mat(n,c,m=0,r=.4):
 a=bpy.data.materials.new(n); a.use_nodes=True; p=a.node_tree.nodes.get('Principled BSDF'); p.inputs['Base Color'].default_value=(*c,1); p.inputs['Metallic'].default_value=m; p.inputs['Roughness'].default_value=r; return a
leather=mat('Graphite leather',(.035,.04,.045),0,.48)
red=mat('Crimson leather',(.28,.015,.022),0,.42)
metal=mat('Brushed aluminium',(.32,.35,.38),.85,.28)
carbon=mat('Carbon-look trim',(.018,.022,.027),.55,.26)
screen=mat('Instrument glass',(.015,.035,.055),.2,.12)
glow=mat('Ice blue illumination',(.02,.35,.65))
p=glow.node_tree.nodes.get('Principled BSDF'); p.inputs['Emission Color'].default_value=(.02,.4,1,1); p.inputs['Emission Strength'].default_value=3
def box(n,l,d,m,b=.04,rot=0):
 bpy.ops.mesh.primitive_cube_add(size=1,location=l); o=bpy.context.object; o.name=n; o.dimensions=d; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); o.rotation_euler.x=rot; o.data.materials.append(m); mod=o.modifiers.new('Rounded','BEVEL'); mod.width=b; mod.segments=5; return o
box('Cabin floor',(0,0,.05),(1.9,2.8,.1),leather)
box('Dashboard',(0,1.0,.85),(1.85,.48,.32),leather,.12)
box('Dashboard trim',(0,.755,.85),(1.75,.035,.07),metal,.015)
box('Center tunnel',(0,-.15,.33),(.32,1.65,.42),carbon,.08)
box('Infotainment',(0,.72,.96),(.36,.05,.22),screen,.025)
for x in (-.53,.53):
 box('Seat base',(x,-.55,.27),(.55,.65,.24),red,.12)
 box('Seat back',(x,-.87,.65),(.52,.2,.75),leather,.1,-.15)
 box('Headrest',(x,-.96,1.08),(.32,.19,.23),red,.08)
 for dx in (-.22,.22): box('Seat bolster',(x+dx,-.55,.39),(.11,.62,.15),leather,.05)
for x in (-.9,.9):
 box('Door panel',(x,0,.55),(.13,2.5,.65),leather,.06)
 box('Ambient strip',(x*.94,0,.76),(.015,2.25,.018),glow,.005)
box('Instrument cluster',(-.53,.72,1.02),(.43,.07,.22),screen,.04)
for i in range(9): box('Display tick',(-.71+i*.045,.675,1.03),(.025,.012,.055),glow,.004)
bpy.ops.mesh.primitive_torus_add(major_radius=.17,minor_radius=.027,location=(-.53,.47,.91),rotation=(math.pi/2,0,0)); bpy.context.object.name='Steering rim'; bpy.context.object.data.materials.append(leather)
box('Steering hub',(-.53,.47,.91),(.13,.07,.1),carbon,.025)
for dx in (-.11,.11): box('Steering spoke',(-.53+dx,.47,.91),(.12,.045,.045),metal,.012)
for i in range(6): box('Console switch',(-.09+i*.035,.1,.55),(.023,.07,.025),metal,.008)
os.makedirs('output',exist_ok=True)
bpy.ops.export_scene.gltf(filepath='output/cockpit.glb',export_format='GLB')
def aim(o,p): o.rotation_euler=(Vector(p)-o.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add(location=(.25,-1.95,1.65)); cam=bpy.context.object; aim(cam,(0,.55,.65)); cam.data.lens=24; bpy.context.scene.camera=cam
for l,e,size,c in [((0,.2,2.5),450,2,(.75,.85,1)),((-1,-.5,1.8),250,1,(1,.75,.6)),((1,1.4,2),350,1,(.6,.8,1))]:
 bpy.ops.object.light_add(type='AREA',location=l); o=bpy.context.object; o.data.energy=e; o.data.size=size; o.data.color=c; aim(o,(0,.3,.6))
s=bpy.context.scene; s.render.engine='CYCLES'; s.cycles.samples=128; s.cycles.use_denoising=False; s.render.resolution_x=1280; s.render.resolution_y=720; s.render.resolution_percentage=100; s.render.filepath='output/cockpit.png'
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('output/cockpit.blend'))
if not os.environ.get('ASHEN_GPU_ONLY'):
 bpy.ops.render.render(write_still=True)
