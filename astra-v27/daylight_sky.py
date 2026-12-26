"""Render a physically based original daylight environment for Astra. Blender 4.x."""
import bpy, math, sys
from pathlib import Path
out=Path(sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'street-output').resolve(); out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene; w=bpy.data.worlds.new('Coastal daylight');s.world=w;w.use_nodes=True
n=w.node_tree.nodes; l=w.node_tree.links;n.clear()
sky=n.new('ShaderNodeTexSky');sky.sky_type='NISHITA';sky.sun_elevation=math.radians(38);sky.sun_rotation=math.radians(65);sky.sun_disc=False;sky.altitude=.12;sky.air_density=1.0;sky.dust_density=1.22;sky.ozone_density=1.0
coord=n.new('ShaderNodeTexCoord'); ray=n.new('ShaderNodeVectorMath');ray.operation='SCALE';ray.inputs['Scale'].default_value=-1;l.new(coord.outputs['Normal'],ray.inputs[0]);sep=n.new('ShaderNodeSeparateXYZ');l.new(ray.outputs[0],sep.inputs[0])
# Noise projected on a distant cloud layer; directional, seam-free equirectangular.
z=n.new('ShaderNodeMath');z.operation='MAXIMUM';l.new(sep.outputs['Z'],z.inputs[0]);z.inputs[1].default_value=.09
inv=n.new('ShaderNodeMath');inv.operation='DIVIDE';inv.inputs[0].default_value=.66;l.new(z.outputs[0],inv.inputs[1])
scale=n.new('ShaderNodeVectorMath');scale.operation='SCALE';l.new(ray.outputs[0],scale.inputs[0]);l.new(inv.outputs[0],scale.inputs['Scale'])
noise=n.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=2.65;noise.inputs['Detail'].default_value=5.3;noise.inputs['Roughness'].default_value=.67;l.new(scale.outputs[0],noise.inputs['Vector'])
r=n.new('ShaderNodeValToRGB');r.color_ramp.elements[0].position=.47;r.color_ramp.elements[0].color=(0,0,0,1);r.color_ramp.elements[1].position=.66;r.color_ramp.elements[1].color=(.84,.84,.84,1);l.new(noise.outputs['Fac'],r.inputs[0])
# Cloud brightness and a haze fade at the mathematical horizon.
fade=n.new('ShaderNodeMapRange');fade.inputs['From Min'].default_value=.02;fade.inputs['From Max'].default_value=.115;l.new(sep.outputs['Z'],fade.inputs['Value'])
mult=n.new('ShaderNodeMath');mult.operation='MULTIPLY';l.new(r.outputs[0],mult.inputs[0]);l.new(fade.outputs[0],mult.inputs[1])
cloud=n.new('ShaderNodeValToRGB');cloud.color_ramp.elements[0].position=.35;cloud.color_ramp.elements[0].color=(.42,.52,.67,1);cloud.color_ramp.elements[1].position=.72;cloud.color_ramp.elements[1].color=(2.8,2.75,2.57,1);l.new(noise.outputs['Fac'],cloud.inputs[0])
mix=n.new('ShaderNodeMixRGB');l.new(mult.outputs[0],mix.inputs[0]);l.new(sky.outputs[0],mix.inputs[1]);l.new(cloud.outputs[0],mix.inputs[2])
bg=n.new('ShaderNodeBackground');bg.inputs['Strength'].default_value=.42;l.new(mix.outputs[0],bg.inputs[0]);o=n.new('ShaderNodeOutputWorld');l.new(bg.outputs[0],o.inputs[0])
bpy.ops.object.camera_add(location=(0,0,0),rotation=(math.pi/2,0,0));cam=bpy.context.object;s.camera=cam;cam.data.type='PANO'
if hasattr(cam.data,'panorama_type'): cam.data.panorama_type='EQUIRECTANGULAR'
else: cam.data.cycles.panorama_type='EQUIRECTANGULAR'
s.render.engine='CYCLES';s.cycles.samples=8;s.cycles.use_denoising=False
s.render.resolution_x=2048;s.render.resolution_y=1024;s.render.resolution_percentage=100
s.view_settings.view_transform='Standard';s.view_settings.exposure=-.8;s.render.image_settings.file_format='PNG';s.render.filepath=str(out/'daylight-sky.png')
bpy.ops.render.render(write_still=True)
print('SKY_EXPORT_OK')
