"""Original cityscape and street reflection environment rendered by Blender Cycles."""
import bpy, math, random, sys, os
from pathlib import Path
from mathutils import Vector
out=Path(sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'render-output').resolve();out.mkdir(parents=True,exist_ok=True)
rng=random.Random(2801)
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
world=bpy.data.worlds.new('Coastal atmosphere');s.world=world;world.use_nodes=True
n=world.node_tree.nodes;l=world.node_tree.links
sky=n.new('ShaderNodeTexSky');sky.sky_type='NISHITA';sky.sun_elevation=math.radians(39);sky.sun_rotation=math.radians(58);sky.sun_disc=False;sky.air_density=1.23;sky.dust_density=1.6
l.new(sky.outputs[0],n['Background'].inputs['Color']);n['Background'].inputs['Strength'].default_value=.32
def material(name,color,rough,metal=0):
 m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True
 p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*color,1);p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal
 return m
walls=[material('Limestone',(.43,.41,.36),.68),material('Concrete',(.27,.29,.30),.73),material('Warm sandstone',(.51,.44,.34),.81),material('White precast',(.64,.64,.59),.64)]
glass=[material('Glazing '+str(i),c,.17+.035*i,.53) for i,c in enumerate([(.05,.10,.13),(.085,.14,.18),(.13,.20,.22),(.15,.17,.17),(.24,.22,.18)])]
roof=material('Roof membrane',(.10,.11,.115),.86);ground=material('Weathered asphalt',(.085,.088,.09),.91)
steel=material('Dark metal',(.055,.06,.063),.45,.43)
batches={}
def box(mat,x,y,z,w,d,h):
 verts,faces=batches.setdefault(mat.name,([],[]));i=len(verts)
 verts.extend([(x+u*w/2,y+v*d/2,z+t*h/2) for u,v,t in [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]])
 faces.extend(tuple(i+j for j in q) for q in [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
def building(x,y,w,d,levels):
 wall=rng.choice(walls);floor=rng.uniform(3.1,3.8);h=levels*floor
 box(wall,x,y,h/2,w,d,h);box(roof,x,y,h+.25,w+.25,d+.25,.5)
 for k in range(levels):
  z=(k+.58)*floor
  for sign in (-1,1):
   for axis in (0,1):
    extent=w if axis==0 else d;span=max(1,round(extent/3.1));cell=extent/span
    for j in range(span):
     t=(j+.5)*cell-extent/2;g=rng.choices(glass,[4,4,2,1,1])[0]
     if axis==0:box(g,x+t,y+sign*(d/2+.018),z,cell*.77,.07,floor*.70)
     else:box(g,x+sign*(w/2+.018),y+t,z,.07,cell*.77,floor*.70)
 if rng.random()<.68:box(wall,x+w*.12,y-d*.08,h+1.4,w*.30,d*.33,2.8)
 if rng.random()<.25:box(steel,x,y,h+3,.11,.11,6)
def flush():
 for name,(v,f) in batches.items():
  mesh=bpy.data.meshes.new(name);mesh.from_pydata(v,[],f);mesh.update();obj=bpy.data.objects.new(name,mesh);s.collection.objects.link(obj);obj.data.materials.append(bpy.data.materials[name])
 batches.clear()
def camera_render(filename,resx,resy,location):
 bpy.ops.object.camera_add(location=location,rotation=(math.pi/2,0,0));cam=bpy.context.object;s.camera=cam;cam.data.type='PANO'
 if hasattr(cam.data,'panorama_type'):cam.data.panorama_type='EQUIRECTANGULAR'
 else:cam.data.cycles.panorama_type='EQUIRECTANGULAR'
 s.render.engine='CYCLES';s.cycles.samples=20;s.cycles.use_denoising=False
 if os.environ.get('ASTRA_CYCLES_GPU')=='1':
  try:
   prefs=bpy.context.preferences.addons['cycles'].preferences
   prefs.compute_device_type='CUDA';prefs.get_devices()
   devices=[d for d in prefs.devices if d.type=='CUDA']
   if devices:
    for d in prefs.devices:d.use=d.type=='CUDA'
    s.cycles.device='GPU'
    print('CUDA rendering enabled')
  except Exception as exc: print('CUDA unavailable, using CPU:',exc)
 s.cycles.max_bounces=4;s.render.resolution_x=resx;s.render.resolution_y=resy;s.render.resolution_percentage=100
 s.view_settings.view_transform='AgX';s.view_settings.exposure=-.1;s.render.image_settings.file_format='PNG';s.render.filepath=str(out/filename)
 bpy.ops.render.render(write_still=True);bpy.data.objects.remove(cam,do_unlink=True)
bpy.ops.object.light_add(type='SUN',location=(0,0,50));sun=bpy.context.object;sun.data.energy=2.25;sun.data.angle=math.radians(2.5);sun.rotation_euler=(math.radians(51),0,math.radians(58))
box(ground,0,0,-.3,2200,2200,.6)
for layer,radius,n in [(0,640,75),(1,950,96)]:
 for i in range(n):
  a=(i+rng.uniform(-.28,.28))*math.tau/n;rad=radius+rng.uniform(-26,26)
  building(math.sin(a)*rad,math.cos(a)*rad,rng.uniform(16,31),rng.uniform(16,30),rng.choice([7,9,11,13,17,21,24,29]) if layer==0 else rng.randint(10,36))
flush();camera_render('cityscape.png',3072,1536,(0,0,3.4))
for sign in [-1,1]:
 for j in range(-3,4):
  building(sign*(24+rng.uniform(-1,2)),j*36+10,rng.uniform(15,21),rng.uniform(25,32),rng.randint(5,13))
flush();camera_render('street-probe.png',1024,512,(0,0,1.8))
bpy.ops.wm.save_as_mainfile(filepath=str(out/'coastal-panorama.blend'))
print('ASTRA_V28_RENDER_COMPLETE')
