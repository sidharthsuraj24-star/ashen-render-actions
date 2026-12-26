"""Original Astra street furniture. Blender 4.x: blender -b -t 6 -P street_assets.py -- /path/output."""
import bpy, math, json, sys, random
from mathutils import Vector, Matrix
from pathlib import Path
out=Path(sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'street-output').resolve()
out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
def mat(name,color,metal=0,rough=.5):
    m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF'); p.inputs['Base Color'].default_value=(*color,1); p.inputs['Metallic'].default_value=metal; p.inputs['Roughness'].default_value=rough
    return m
metal=mat('Powder-coated charcoal',(.043,.053,.062),.65,.29)
steel=mat('Brushed aluminium',(.28,.33,.35),.82,.32)
glass=mat('Tinted safety glazing',(.125,.23,.27),.58,.13)
concrete=mat('Precast grey concrete',(.36,.34,.29),0,.83)
wood=mat('Oiled teak',(.22,.103,.043),0,.49)
soil=mat('Dark soil',(.045,.034,.022),0,.95)
leaves=[mat('Leaf '+str(i),c,0,.72) for i,c in enumerate([(.042,.14,.025),(.08,.23,.042),(.16,.35,.055),(.11,.23,.045)])]
flower=mat('Warm ochre flowers',(.89,.49,.035),0,.65)
white=mat('Porcelain white',(.78,.78,.68),0,.35)
yellow=mat('Safety ochre',(.85,.39,.048),.1,.4)
red=mat('Dark red lens',(.42,.009,.006),.1,.25)
green=mat('Green lens',(.018,.51,.1),.1,.21)
amber=mat('Amber lens',(.82,.24,.008),.08,.21)
blue=mat('Transit signage',(.035,.17,.27),.1,.43)
black=mat('Rubber and gasket',(.014,.016,.018),0,.74)
parts=[]
def add(o,m):
    o.data.materials.append(m); parts.append(o); return o
def box(loc,dim,m,bevel=0):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=bpy.context.object; o.scale=dim
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    if bevel:
        mod=o.modifiers.new('Rounded manufactured edges','BEVEL'); mod.width=bevel; mod.segments=1
    return add(o,m)
def cyl(loc,r,h,m,vertices=10,rot=(0,0,0)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices,radius=r,depth=h,location=loc,rotation=rot)
    return add(bpy.context.object,m)
def leaf(loc,scale,rot,m):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=1,location=loc); o=bpy.context.object; o.scale=scale; o.rotation_euler=rot; return add(o,m)
def shelter():
    # 3.65 m wide, 1.25 m deep, 2.65 m high. Road-facing side open.
    for x in (-1.69,1.69):
        for y in (-.48,.48): box((x,y,1.30),(.09,.09,2.6),metal,.015)
        box((x,.0,1.47),(.055,1.03,1.9),glass,.012)
    for x in (-1.08,0,1.08):
        box((x,.51,1.43),(1.01,.055,1.91),glass,.009)
    for x in (-1.62,-.55,.55,1.62): box((x,.54,1.44),(.061,.07,1.99),steel,.008)
    box((0,0,2.61),(3.82,1.35,.15),metal,.045)
    box((0,-.671,2.61),(3.68,.032,.09),steel,.009)
    box((0,.46,.42),(2.68,.32,.11),wood,.022)
    for x in (-1.12,1.12): box((x,.47,.21),(.07,.19,.42),metal,.012)
    box((0,.47,.84),(2.68,.075,.18),wood,.026)
    box((-.99,-.57,2.38),(1.27,.055,.25),blue,.008)
    for x in (-1.42,-1.26,-1.1,-.94,-.78,-.62):
        box((x,-.606,2.38),(.083,.012,.07),white)
    box((1.33,.46,1.45),(.41,.10,.69),blue,.014)
    box((1.33,.391,1.45),(.34,.015,.59),white,.006)
    for k in range(6):box((1.33,.381,1.65-k*.08),(.25,.008,.016),blue)
def planter():
    box((0,0,.25),(1.42,1.08,.50),concrete,.065)
    box((0,0,.50),(1.46,1.12,.14),concrete,.03)
    box((0,0,.58),(1.24,.9,.05),soil,.018)
    for i in range(24):
        r=random.Random(258+i); a=r.uniform(0,math.tau); rad=r.uniform(.04,.49)
        x=math.cos(a)*rad; y=math.sin(a)*rad*.75
        leaf((x,y,.71+r.random()*.36),(.13,.085,.25),(r.uniform(-.8,.8),r.uniform(-.8,.8),a),leaves[i%4])
    for i in range(8):
        a=i*2.39996; leaf((.39*math.cos(a),.31*math.sin(a),1.04),(.062,.062,.052),(0,0,a),flower)
def signal():
    cyl((0,0,.10),.23,.20,concrete,12)
    cyl((0,0,1.83),.080,3.5,metal,12)
    cyl((0,0,.34),.116,.46,metal,12)
    box((0,-.16,3.35),(.39,.31,.87),black,.055)
    for i,m in enumerate((red,amber,green)):
        z=3.65-i*.29
        cyl((0,-.35,z),.105,.122,metal,14,(math.pi/2,0,0))
        cyl((0,-.418,z),.079,.022,m,14,(math.pi/2,0,0))
        box((0,-.421,z+.089),(.23,.23,.04),black,.012)
    box((.14,-.04,1.3),(.18,.20,.25),metal,.02)
    cyl((.14,-.16,1.30),.05,.025,yellow,12,(math.pi/2,0,0))
def bollard_bin():
    # Bench and bin set, as seen at a shopfront.
    for x in (-.79,.79):
        box((x,0,.24),(.085,.45,.48),metal,.018)
        box((x,.20,.64),(.07,.08,.84),metal,.008)
    for j in range(5): box((0,-.22+j*.105,.48),(1.93,.092,.085),wood,.014)
    for j in range(3): box((0,.266,.70+j*.13),(1.93,.075,.115),wood,.014)
    cyl((1.32,0,.40),.268,.80,metal,12)
    cyl((1.32,0,.80),.287,.10,steel,12)
    cyl((1.32,0,.862),.16,.026,black,12)
    for j in range(12):
        a=j*math.tau/12
        box((1.32+.267*math.cos(a),.267*math.sin(a),.43),(.031,.031,.58),steel,.005)
makers=[shelter,planter,signal,bollard_bin]
names=['shelter','planter','signal','bench']
all_parts=[]; meshes=[]
deps=bpy.context.evaluated_depsgraph_get()
for name,fn in zip(names,makers):
    parts=[]; fn()
    bpy.context.view_layer.update()
    verts=[]; colors=[]; triangles=[]
    for o in parts:
        ob=o.evaluated_get(deps); mesh=ob.to_mesh(); mesh.calc_loop_triangles()
        n0=len(verts)
        for v in mesh.vertices:
            t=o.matrix_world@v.co
            # browser coordinates x=Blender x, y=Blender z, z=Blender -y
            verts.append([round(t.x,4),round(t.z,4),round(-t.y,4)])
        base=tuple(o.data.materials[0].diffuse_color[:3])
        for tri in mesh.loop_triangles:
            n=(o.matrix_world.to_3x3()@tri.normal).normalized()
            shade=.54+.46*max(0,n.dot(Vector((-.5,-.5,.70)).normalized()))
            col=[round(v*shade,4) for v in base]
            triangles.append([*[n0+i for i in tri.vertices],*col])
        ob.to_mesh_clear()
    meshes.append({'name':name,'v':verts,'t':triangles})
    all_parts.append(parts[:])
(out/'street-meshes.json').write_text(json.dumps(meshes,separators=(',',':')))
# Each of 16 cells contains one real Blender model, rotated 4 ways.
# Camera direction fixed, local front +Z in game; first view looks at front.
cam=bpy.data.objects.new('Atlas camera',bpy.data.cameras.new('Atlas camera'))
scene.collection.objects.link(cam); scene.camera=cam
forward=Vector((0,1,-.20)).normalized(); up=Vector((0,.20,1)).normalized(); right=Vector((1,0,0))
cell=4.75
cam.location=-forward*35;cam.rotation_euler=forward.to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=cell*4
for row,group in enumerate(all_parts):
    for col in range(4):
        angle=col*math.pi/2
        # Base point at 0.45 m from bottom of cell.
        p=right*((col-1.5)*cell)+up*((1.5-row)*cell-cell*.40)
        rot=Matrix.Rotation(angle,4,'Z')
        for obj in group:
            du=obj.copy(); du.data=obj.data; scene.collection.objects.link(du)
            du.matrix_world=Matrix.Translation(p)@rot@obj.matrix_world
    for obj in group: bpy.data.objects.remove(obj,do_unlink=True)
def area(name,loc,power,size):
    data=bpy.data.lights.new(name,'AREA');data.energy=power;data.shape='DISK';data.size=size
    o=bpy.data.objects.new(name,data);scene.collection.objects.link(o);o.location=loc;o.rotation_euler=(-o.location).to_track_quat('-Z','Y').to_euler()
area('Large sky softbox',(-8,-14,16),6500,23)
area('Cool reflected light',(10,-6,11),2500,18)
sun=bpy.data.lights.new('Sun','SUN');sun.energy=1.8;sun.angle=math.radians(9)
so=bpy.data.objects.new('Sun',sun);scene.collection.objects.link(so);so.rotation_euler=(.48,-.53,-.15)
scene.world=bpy.data.worlds.new('Sky');scene.world.use_nodes=True
scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.43,.58,.76,1)
scene.world.node_tree.nodes['Background'].inputs[1].default_value=.65
scene.render.engine='CYCLES';scene.cycles.samples=32;scene.cycles.use_denoising=False;scene.cycles.max_bounces=3
scene.render.film_transparent=True;scene.render.resolution_x=1536;scene.render.resolution_y=1536;scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGBA'
scene.view_settings.view_transform='AgX'
scene.render.filepath=str(out/'street-atlas.png')
bpy.ops.wm.save_as_mainfile(filepath=str(out/'street-atlas.blend'))
bpy.ops.render.render(write_still=True)
print('ASSET_EXPORT_OK',[(m['name'],len(m['v']),len(m['t'])) for m in meshes])
