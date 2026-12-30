"""Detent D-01 / an original product animation. Run in a fresh background process.
blender -b --factory-startup -P blender/detent.py -- --out frames --start 1 --end 288
"""
import bpy, math, sys, argparse
from math import pi, cos, sin, radians
from pathlib import Path
from mathutils import Vector

def options():
    p = argparse.ArgumentParser()
    p.add_argument('--out', default='frames')
    p.add_argument('--start', type=int, default=1)
    p.add_argument('--end', type=int, default=288)
    p.add_argument('--only', type=int, nargs='+')
    p.add_argument('--width', type=int, default=1600)
    p.add_argument('--samples', type=int, default=16)
    p.add_argument('--device', choices=['CPU','OPTIX','CUDA','METAL'], default='CPU')
    p.add_argument('--save', action='store_true')
    a = p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    if not bpy.app.background or not 1<=a.start<=a.end<=288:
        raise SystemExit('Use a separate, background Blender process and a valid frame range.')
    return a

opt = options()
out = Path(opt.out).resolve()
out.mkdir(exist_ok=True, parents=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine='CYCLES'
scene.render.resolution_x = opt.width
scene.render.resolution_y = opt.width * 3 // 4
scene.render.resolution_percentage = 100
scene.render.fps = 24
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGB'
scene.render.image_settings.compression = 18
scene.render.use_persistent_data = True
scene.render.use_file_extension = True
scene.cycles.samples = opt.samples
scene.cycles.use_adaptive_sampling=False
scene.cycles.use_denoising=True
scene.cycles.max_bounces=5
scene.cycles.diffuse_bounces=2
scene.cycles.glossy_bounces=3
scene.cycles.sample_clamp_indirect=6
scene.frame_start,scene.frame_end=1,288
scene.world=bpy.data.worlds.new('Seamless studio')
scene.world.use_nodes=True
world=scene.world.node_tree.nodes.get('Background')
world.inputs[0].default_value=(0.57,0.65,0.77,1)
world.inputs[1].default_value=.47
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - Medium High Contrast'
if opt.device!='CPU':
    prefs=bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type=opt.device
    prefs.refresh_devices()
    for dev in prefs.devices:
        dev.use=dev.type==opt.device
    if not any(d.use for d in prefs.devices):
        raise RuntimeError('Requested GPU not available. Retry with --device CPU')
    scene.cycles.device='GPU'
    if opt.device=='OPTIX': scene.cycles.denoiser='OPTIX'

def mat(label, base, metal=0, rough=.36, grain=0):
    m=bpy.data.materials.new(label)
    m.diffuse_color=(*base,1)
    m.use_nodes=True
    nodes=m.node_tree.nodes
    shader=nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value=(*base,1)
    shader.inputs['Metallic'].default_value=metal
    shader.inputs['Roughness'].default_value=rough
    if grain:
        n=nodes.new('ShaderNodeTexNoise')
        n.inputs['Scale'].default_value=174
        n.inputs['Detail'].default_value=2.0
        bump=nodes.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value=grain
        bump.inputs['Distance'].default_value=.004
        m.node_tree.links.new(n.outputs['Fac'],bump.inputs['Height'])
        m.node_tree.links.new(bump.outputs['Normal'],shader.inputs['Normal'])
    return m
al=mat('Glass-bead aluminium',(.61,.67,.70),.77,.32,.17)
cap=mat('Mandarin anodized metal',(.95,.126,.013),.56,.275,.13)
capface=mat('Turned top',(.94,.131,.012),.45,.31,.14)
anod=mat('Blue graphite',(.055,.076,.099),.74,.30,.14)
mark=mat('Ink',(.013,.022,.030),.13,.36)
rubber=mat('Silicone',(.015,.021,.029),.09,.54)
white=mat('Enamel',(.90,.935,.94),.25,.25)
dark=mat('Socket black',(.001,.002,.004),.16,.4)
solder=mat('Tin',(.58,.59,.58),.89,.25)
gold=mat('Brass',(.86,.49,.095),.78,.24)
green=mat('Solder mask',(.012,.174,.118),.25,.28)
trace=mat('Buried copper',(.057,.29,.212),.39,.31)
floor=mat('Cove',(.53,.60,.675),0,.63)
parts={}
def put(ob,name,material=None,parent=None,edge=0):
    ob.name=name
    if material: ob.data.materials.append(material)
    if parent: ob.parent=parts[parent]
    if edge:
        be=ob.modifiers.new('Edge break','BEVEL')
        be.width=edge
        be.segments=4
        be.limit_method='ANGLE'
        be.harden_normals=True
        normal=ob.modifiers.new('Surface normals','WEIGHTED_NORMAL')
        normal.keep_sharp=True
    return ob
def group(name):
    ob=bpy.data.objects.new(name,None)
    scene.collection.objects.link(ob)
    parts[name]=ob
for label in ['Chassis','Circuit','Encoder','Cover','Dial','Fasteners']: group(label)
def mesh(name,coords,faces,material,parent,edge=0):
    me=bpy.data.meshes.new(name)
    me.from_pydata(coords,[],faces)
    me.update()
    ob=bpy.data.objects.new(name,me)
    scene.collection.objects.link(ob)
    return put(ob,name,material,parent,edge)
def box(name,xyz,whd,m,g=None,be=.01,rot=0):
    bpy.ops.mesh.primitive_cube_add(size=1,location=xyz)
    ob=bpy.context.object
    ob.data.transform(__import__('mathutils').Matrix.Diagonal((*whd,1)))
    ob.rotation_euler.z=rot
    return put(ob,name,m,g,be)
def circ(r,n=96,phase=0):
    return [(r*cos(phase+2*pi*i/n),r*sin(phase+2*pi*i/n)) for i in range(n)]
def rect(w,d,r=0.36,n=17):
    pts=[]
    for j,(sx,sy) in enumerate([(1,1),(-1,1),(-1,-1),(1,-1)]):
        for i in range(n):
            u=pi*(j+i/(n-1))/2
            pts.append((sx*(w/2-r)+r*cos(u),sy*(d/2-r)+r*sin(u)))
    return pts
def slab(name,xy,p,z0,z1,m,g,be=.01,inside=None):
    rings=[(p,z0),(p,z1)]
    if inside: rings += [(inside,z1),(inside,z0)]
    verts=[(x+xy[0],y+xy[1],z) for pp,z in rings for x,y in pp]
    n=len(p)
    faces=[]
    for k in (range(4) if inside else [0]):
        for i in range(n):
            j=(i+1)%n
            b=k*n
            t=(k+1)%len(rings)*n
            faces.append((b+i,b+j,t+j,t+i))
    if not inside: faces += [tuple(reversed(range(n))),tuple(range(n,n*2))]
    o=mesh(name,verts,faces,m,g,be)
    for i,f in enumerate(o.data.polygons):
        if i<n or (inside and 2*n<=i<3*n): f.use_smooth=True
    return o
def cylinder(name,x,y,z0,z1,r,m,g,be=.008,n=80):
    return slab(name,(x,y),circ(r,n),z0,z1,m,g,be)
def ring(name,x,y,z0,z1,r,ri,m,g,be=.002,n=96):
    return slab(name,(x,y),circ(r,n),z0,z1,m,g,be,circ(ri,n))
def caption(s,xyz,size,m,g,spin=0):
    c=bpy.data.curves.new(s,'FONT')
    c.body=s
    c.align_x='CENTER'
    c.align_y='CENTER'
    c.size=size
    c.space_character=1.14
    c.extrude=.0008
    ob=bpy.data.objects.new(s,c)
    scene.collection.objects.link(ob)
    ob.location=xyz
    ob.rotation_euler.z=spin
    return put(ob,s,m,g)
def point(obj,at):
    obj.rotation_euler=(Vector(at)-obj.location).to_track_quat('-Z','Y').to_euler()
def slot(ob,x,y,r,bot,top):
    cutter=cylinder('Temporary bore',x,y,bot,top,r,mark,None,0,48)
    diff=ob.modifiers.new('Drill','BOOLEAN')
    diff.operation='DIFFERENCE'
    diff.object=cutter
    diff.solver='EXACT'
    bpy.context.view_layer.objects.active=ob
    bpy.ops.object.modifier_move_to_index(modifier=diff.name,index=0)
    bpy.ops.object.modifier_apply(modifier=diff.name)
    bpy.data.objects.remove(cutter,do_unlink=True)

# Separate shells with a recessed seat, isolating feet, threaded bosses and axial through bore.
base='Chassis'
screws=[(x,y) for x in (-1.63,1.63) for y in (-1.63,1.63)]
slab('Chassis floor',(0,0),rect(3.98,3.98),.065,.268,anod,base,.048)
slab('Perimeter',(0,0),rect(3.98,3.98),.223,.785,anod,base,.026,rect(3.66,3.66,.26))
slab('Insulating seal',(0,0),rect(3.94,3.94),.778,.812,rubber,base,.007,rect(3.72,3.72,.27))
for x,y in screws:
    cylinder('Anti-slip foot',x*.90,y*.90,.001,.09,.246,rubber,base,.02)
    ring('Mounting boss',x,y,.254,.78,.183,.060,anod,base,.012)
    ring('Insert',x,y,.486,.786,.105,.054,gold,base)
for x in [-.99,.99]:
    for y in [-1.22,1.22]:
        cylinder('PCB pad',x,y,.26,.368,.102,gold,base)
for j in range(5):
    box('Vent',(1.99,.13*j+.34,.474),(.012,.055,.218),dark,base,.005)
# Front connector and red status light
for w,h,y,m in [(.71,.248,-1.990,rubber),(.63,.18,-2.001,solder),(.596,.15,-2.011,dark),(.446,.037,-2.019,anod)]:
    ob=slab('Service port',(0,0),rect(w,h,h*.48),-.009,.009,m,base,.003)
    ob.rotation_euler[0]=pi/2
    ob.location=(0,y,.495)
for j in range(9):
    box('Contact',((j-4)*.042,-2.029,.5),(.02,.006,.014),gold,base,.001)
for k in range(3):
    box('Status strip',(-1.48+k*.086,-1.994,.5),(.055,.012,.055),cap if k==0 else mark,base,.005)
# Circuit board and solder details
c='Circuit'
slab('Four layer PCB',(0,0),rect(3.16,3.16,.36),.368,.438,green,c,.012)
for y in [-1.16,1.16]:
    for k in range(17):
        x=(k-8)*.135
        cylinder('Via',x,y,.438,.442,.039,gold,c,.001,20)
        cylinder('Via opening',x,y,.441,.445,.023,mark,c,.0004,16)
        box('Conductor',(x,y*.78,.439),(.012,.40,.0014),trace,c,.0002)
for i in range(8):
    for j in (-1,1):
        x=j*(.45+i*.09)
        box('Signal route',(x,0,.44),(.015,1.85,.002),trace,c,.0004)
for x,y in [(-.97,-.26),(.92,.56)]:
    box('Controller',(x,y,.505),(.411,.56,.117),rubber,c,.025)
    for j in [-1,1]:
        for i in range(8):
            box('Lead',(x+j*.245,y+(i-3.5)*.066,.473),(.104,.032,.042),solder,c,.006)
    cylinder('Pin 1',x-.129,y-.204,.565,.57,.024,al,c,.002)
    caption('MF 01',(x,y,.566),.091,al,c)
for x,y in [(-1.31,1.32),(1.31,1.32),(-1.31,-1.32),(1.31,-1.32)]:
    ring('Ground pad',x,y,.437,.448,.099,.057,gold,c)
    cylinder('Ground hole',x,y,.438,.45,.055,mark,c,.001,32)
for x,y in [(.94,-.68),(-.8,.59),(-.51,-.76)]:
    for j in range(5):
        xx=x+(j-2)*.115
        box('Resistor',(xx,y,.47),(.071,.187,.055),solder,c,.004)
        box('Body',(xx,y,.481),(.074,.118,.039),mark,c,.002)
caption('DETENT   /   REV A',(0,-1.405,.441),.118,white,c)
caption('CONTROL   01',(0,1.398,.441),.104,white,c)
g='Encoder'
box('Encoder housing',(0,0,.574),(.695,.68,.272),solder,g,.048)
for x in [-.31,.31]:
    for y in [-.22,.22]: box('Spring latch',(x,y,.614),(.109,.144,.227),anod,g,.016)
cylinder('Sleeve',0,0,.7,.927,.289,gold,g,.012)
for i in range(6):
    ring('Thread',0,0,.743+i*.032,.76+i*.032,.302,.268,gold,g,.004,64)
cylinder('Spindle',0,0,.915,1.49,.16,solder,g,.01)
for i in range(22):
    t=2*pi*i/22
    box('Spline',(.159*cos(t),.159*sin(t),1.255),(.018,.023,.435),solder,g,.003,t)

# Cover with through-bores and a graduated, printed dial.
g='Cover'
lid=slab('Machined cover',(0,0),rect(4,4),.810,1.128,al,g,.038)
slot(lid,0,0,.34,.74,1.25)
for x,y in screws:
    slot(lid,x,y,.079,.74,1.25)
    slot(lid,x,y,.15,1.057,1.3)
ring('Recess',0,0,1.126,1.142,1.236,.34,mark,g)
ring('Running surface',0,0,1.14,1.18,1.185,.34,anod,g)
for i in range(51):
    t=radians(230-i*5.6)
    major=not i%5
    r=1.393 if major else 1.355
    box('Scale',(cos(t)*r,sin(t)*r,1.13),(.193 if major else .116,.038 if major else .016,.004),cap if i==25 else mark,g,.0009,t)
caption('D E T E N T',(0,-1.56,1.131),.145,mark,g)
caption('D – 01',(0,-1.753,1.131),.085,anod,g)
for j in [-1,1]:
    cylinder('Stop',j*.981,-1.162,1.129,1.135,.037,mark,g,.001,24)
g='Fasteners'
for x,y in screws:
    cylinder('Bolt shank',x,y,.568,1.067,.056,anod,g,.004,32)
    for j in range(9):
        cylinder('Bolt thread',x,y,.579+.031*j,.596+.031*j,.064,anod,g,.003,24)
    cylinder('Cap screw',x,y,1.060,1.113,.130,anod,g,.009)
    cylinder('Hex socket',x,y,1.111,1.117,.069,dark,g,.001,6)
    ring('Screw face',x,y,1.11,1.133,.129,.065,anod,g,.005,72)
    ring('Drive socket',x,y,1.114,1.133,.068,.055,anod,g,.001,6)
# The screws wind about their own axes as they lift.
from mathutils import Matrix
for fastener in parts['Fasteners'].children:
    verts=fastener.data.vertices
    origin=sum((v.co for v in verts), Vector((0,0,0)))/len(verts)
    origin.z=0
    fastener.data.transform(Matrix.Translation(-origin))
    fastener.location=origin
g='Dial'
ring('Coupling',0,0,1.19,1.52,.55,.182,anod,g,.019)
ring('Flange',0,0,1.202,1.37,1.101,.48,cap,g,.035)
ring('Shadow line',0,0,1.261,1.306,1.126,1.08,anod,g,.008)
# 96 individually profiled flutes follow the circular edge.
profile=[]
for i in range(96):
    for delta,r in [(0,1.092),(.18,1.131),(.52,1.131),(.82,1.092)]:
        u=2*pi*(i+delta)/96
        profile.append((r*cos(u),r*sin(u)))
slab('Fluted grip',(0,0),profile,1.307,2.003,cap,g,.006,circ(.34,len(profile)))
cylinder('Crown',0,0,1.956,2.072,1.099,cap,g,.034,144)
cylinder('Face',0,0,2.066,2.086,1.041,capface,g,.007,160)
ring('Index groove',0,0,2.084,2.088,.963,.952,cap,g,.001,160)
slab('Index line',(0,.808),rect(.078,.365,.038),2.084,2.094,white,g,.003)
# Softbox lighting in fixed world space, camera moves around product.
box('Studio floor',(0,0,-.065),(200,200,.129),floor,None,0)
def soft(name,pos,w,h,power,color,aim=(0,0,1.2)):
    lamp=bpy.data.lights.new(name,'AREA')
    lamp.shape='RECTANGLE'
    lamp.size=w
    lamp.size_y=h
    lamp.energy=power
    lamp.color=color
    ob=bpy.data.objects.new(name,lamp)
    scene.collection.objects.link(ob)
    ob.location=pos
    point(ob,aim)
soft('North',(-4,-4,9),5.2,5.2,880,(1,.962,.904))
soft('Rim',(2,5,7),5,2,1080,(.81,.898,1))
soft('Edge strip',(5,-3,4),1,6,345,(.90,.962,1))
soft('Back strip',(-6,3,3.5),1.2,7,510,(1,.891,.799))
data=bpy.data.cameras.new('Product lens')
cam=bpy.data.objects.new('Orbit',data)
scene.collection.objects.link(cam)
scene.camera=cam
data.lens=75
data.sensor_fit='HORIZONTAL'
data.clip_start=.05
data.clip_end=300
def smooth(a,b,f):
    t=max(0,min(1,(f-a)/(b-a)))
    return t*t*t*(10+t*(-15+6*t))
def lift(f,a,b):
    return smooth(a,b,f)-smooth(289-b,289-a,f)
def transform(f):
    for name,a,b,h in [('Dial',54,115,5.24),('Fasteners',49,113,4.3),('Cover',65,120,3.61),('Encoder',76,124,2.30),('Circuit',82,128,1.27)]:
        group=parts[name]
        group.location.z=h*lift(f,a,b)
        group.keyframe_insert(data_path='location',frame=f)
    # Dial returns to the same position after a detent sweep.
    parts['Dial'].rotation_euler.z=radians(55-118*lift(f,6,51))
    parts['Dial'].keyframe_insert(data_path='rotation_euler',frame=f)
    for ob in parts['Fasteners'].children:
        ob.rotation_euler.z=4*pi*lift(f,45,78)
        ob.keyframe_insert(data_path='rotation_euler',frame=f)
    opened=lift(f,43,123)
    theta=radians(32+19*sin(2*pi*(f-1)/288)+9*sin(4*pi*(f-1)/288))
    elevation=radians(36+12*lift(f,2,42)-27*opened)
    distance=18.10+12.95*opened-1.23*lift(f,3,46)
    target=Vector((0,0,.794+2.42*opened))
    cam.location=target+Vector((sin(theta)*cos(elevation),-cos(theta)*cos(elevation),sin(elevation)))*distance
    point(cam,target)
    for key in ['location','rotation_euler']:
        cam.keyframe_insert(data_path=key,frame=f)
for frame in range(1,290): transform(frame)
for name,frame in [('Seat',1),('Turn',40),('Release',72),('Stack',136),('Rebuild',205),('Lock',256)]:
    scene.timeline_markers.new(name,frame=frame)
if opt.save:
    scene.frame_set(136)
    scene.render.filepath='//frame_'
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'Detent-D01.blend'),compress=True)
for f in opt.only or range(opt.start,opt.end+1):
    if not 1<=f<=288: raise ValueError(f)
    path=out/f'frame_{f:04}.png'
    if path.exists(): continue
    scene.frame_set(f)
    scene.render.filepath=str(path)
    bpy.ops.render.render(write_still=True)
