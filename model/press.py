# Builds the unbranded bench press used on the design page. 1 unit = 1 cm, Z up, front = -Y.
# blender -b -P press.py -- <outdir> <shot,shot|anim> [width] [samples]
import bpy, bmesh, math, random, sys, json, os
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
from bpy_extras.object_utils import world_to_camera_view
sys.path.insert(0,os.path.dirname(os.path.abspath(sys.argv[sys.argv.index('-P')+1]))); import run
A=sys.argv[sys.argv.index('--')+1:]
OUT=os.path.abspath(A[0]); SHOTS=A[1].split(','); W=int(A[2]) if len(A)>2 else 800; SPP=int(A[3]) if len(A)>3 else 48
LOW=SHOTS==['lens']      # fewer segments for the version that runs in the Lens (lens.py)
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene; COL=S.collection; random.seed(4)

def mat(n,c,r=.5,m=0,emit=0,bump=0,scale=8,tr=0):
    k=bpy.data.materials.new(n); k.use_nodes=True; t=k.node_tree
    b=next(x for x in t.nodes if x.type=='BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value=(*c,1); b.inputs['Roughness'].default_value=r; b.inputs['Metallic'].default_value=m
    if emit: b.inputs['Emission Color'].default_value=(*c,1); b.inputs['Emission Strength'].default_value=emit
    if bump:
        no=t.nodes.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value=scale; no.inputs['Detail'].default_value=8
        co=t.nodes.new('ShaderNodeTexCoord'); bu=t.nodes.new('ShaderNodeBump'); bu.inputs['Strength'].default_value=bump; bu.inputs['Distance'].default_value=.1
        t.links.new(co.outputs['Object'],no.inputs['Vector']); t.links.new(no.outputs['Fac'],bu.inputs['Height']); t.links.new(bu.outputs['Normal'],b.inputs['Normal'])
        if bump>.4:
            mx=t.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'; ins=[i for i in mx.inputs if i.type=='RGBA']
            ins[0].default_value=(*[v*.72 for v in c],1); ins[1].default_value=(*[min(1,v*1.2) for v in c],1)
            t.links.new(no.outputs['Fac'],mx.inputs[0]); t.links.new([o for o in mx.outputs if o.type=='RGBA'][0],b.inputs['Base Color'])
    return k
M=dict(coat=mat('coat',(.62,.64,.62),.42,0,bump=.06,scale=60), dark=mat('dark',(.17,.19,.19),.45), zinc=mat('zinc',(.55,.56,.56),.38,.85),
 steel=mat('steel',(.7,.71,.72),.22,1), alu=mat('alu',(.72,.73,.74),.36,.9), black=mat('black',(.055,.058,.06),.5), drive=mat('drive',(.30,.32,.32),.5,bump=.05,scale=90),
 plastic=mat('plastic',(.66,.67,.65),.5), duct=mat('duct',(.47,.49,.49),.6), motor=mat('motor',(.10,.105,.11),.4,.3), green=mat('green',(.08,.36,.2),.5),
 red=mat('red',(.7,.03,.02),.35), yellow=mat('yellow',(.85,.55,.02),.45), white=mat('white',(.85,.85,.82),.5), concrete=mat('concrete',(.36,.35,.32),.95,bump=1,scale=2.2),
 belt=mat('belt',(.09,.09,.09),.7), cable=mat('cable',(.25,.26,.265),.55), brass=mat('brass',(.72,.5,.2),.3,1), glass=mat('glass',(.012,.013,.014),.14), led=mat('led',(.1,.9,.45),.4,0,6), ledoff=mat('ledoff',(.12,.2,.15),.3),
 lcd=mat('lcd',(.02,.03,.03),.15), bench=mat('bench',(.27,.18,.11),.6,bump=.5,scale=1.2), wall=mat('wall',(.33,.34,.33),.9), blue=mat('blue',(.045,.17,.42),.45), wireb=mat('wireb',(.27,.115,.045),.45), wirer=mat('wirer',(.42,.03,.025),.45), pcb=mat('pcb',(.02,.16,.085),.35), relayb=mat('relayb',(.03,.16,.45),.4), tag=mat('tag',(.8,.6,.05),.5), wireg=mat('wireg',(.42,.43,.44),.5), wirek=mat('wirek',(.07,.07,.075),.5), earth=mat('earth',(.13,.30,.07),.5), copper=mat('copper',(.72,.38,.2),.3,1), print=mat('print',(.78,.8,.78),.6), ink=mat('ink',(.05,.055,.06),.6), digit=mat('digit',(.95,.25,.1),.4,0,3), orange=mat('orange',(.75,.28,.04),.5))
Z0=53.0; ZC=47.4      # crosshead at rest, and where the plate touches the sample

def add(me,name,m,parent=None,smooth=False):
    o=bpy.data.objects.new(name,me); COL.objects.link(o); o.data.materials.append(M[m] if isinstance(m,str) else m)
    if smooth:
        for p in me.polygons: p.use_smooth=True
    if parent: o.parent=parent
    return o
def box(c,s,m,name='box',b=.12,parent=None,rot=None):
    if LOW and min(s)<.45: b=0
    bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1); bmesh.ops.scale(bm,vec=s,verts=bm.verts)
    if b: bmesh.ops.bevel(bm,geom=bm.edges[:],offset=min(b,min(s)*.3),segments=1 if LOW else 2,affect='EDGES',profile=.6)
    me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o=add(me,name,m,parent); o.location=c
    if rot: o.rotation_euler=rot
    return o
def cyl(c,r,h,m,axis='Z',name='cyl',seg=40,b=.06,parent=None,r2=None):
    if LOW: seg=min(seg,10 if r<.35 else 16 if r<1.3 else 32); b=0 if r<.5 else b
    bm=bmesh.new(); bmesh.ops.create_cone(bm,cap_ends=True,segments=seg,radius1=r,radius2=r if r2 is None else r2,depth=h)
    if b: bmesh.ops.bevel(bm,geom=[e for e in bm.edges if e.calc_face_angle(0)>1],offset=min(b,h*.3),segments=1 if LOW else 2,affect='EDGES')
    me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth=abs(p.normal.z)<.9
    o=add(me,name,m,parent); o.location=c
    if axis=='X': o.rotation_euler=(0,math.pi/2,0)
    if axis=='Y': o.rotation_euler=(math.pi/2,0,0)
    return o
def bolt(c,axis='Z',r=.42,parent=None):
    cyl(c,r,.4,'steel',axis,'bolt',24,.05,parent); d={'Z':(0,0,.2),'Y':(0,-.2,0),'X':(.2,0,0)}[axis]
    cyl(Vector(c)+Vector(d),r*.5,.06,'black',axis,'hex',6,0,parent)
def tube(pts,r,m,name='tube',cyclic=False,res=10):
    cu=bpy.data.curves.new(name,'CURVE'); cu.dimensions='3D'; cu.bevel_depth=r; cu.bevel_resolution=(0 if name=='thread' else 1) if LOW else 5; cu.resolution_u=min(res,1 if name=='thread' else 4) if LOW else res; cu.use_fill_caps=True
    sp=cu.splines.new('BEZIER'); sp.bezier_points.add(len(pts)-1); n=len(pts)
    for i,p in enumerate(pts):
        q=sp.bezier_points[i]; q.co=p; a=Vector(pts[max(0,i-1)]); c=Vector(pts[min(n-1,i+1)]); p=Vector(p)
        t=(c-a).normalized() if (c-a).length else Vector((0,0,1)); q.handle_left_type=q.handle_right_type='FREE'
        q.handle_left=p-t*(p-a).length*.36; q.handle_right=p+t*(c-p).length*.36
    o=bpy.data.objects.new(name,cu); COL.objects.link(o); cu.materials.append(M[m] if isinstance(m,str) else m); return o
def sample(o,n=90):
    dg=bpy.context.evaluated_depsgraph_get(); cu=o.data.copy(); cu.bevel_depth=0; t=bpy.data.objects.new('t',cu); COL.objects.link(t)
    bpy.context.view_layer.update(); me=t.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); v=[x.co.copy() for x in me.vertices]; bpy.data.objects.remove(t); return v

FONT=bpy.data.fonts.load(os.path.join(os.path.dirname(os.path.abspath(sys.argv[sys.argv.index('-P')+1])),'font.ttf'))
def text(t,c,size,m='print',rot=(math.pi/2,0,0),parent=None,al='CENTER'):
    cu=bpy.data.curves.new('text','FONT'); cu.body=t; cu.size=size; cu.font=FONT; cu.align_x=al; cu.align_y='CENTER'; cu.resolution_u=1 if LOW else 3
    o=bpy.data.objects.new('text',cu); COL.objects.link(o); cu.materials.append(M[m]); o.location=c; o.rotation_euler=rot
    if parent: o.parent=parent
    return o
def picture(path,c,w,h,parent=None,rot=(math.pi/2,0,0)):
    k=bpy.data.materials.new('pic'); k.use_nodes=True; t=k.node_tree; b=next(x for x in t.nodes if x.type=='BSDF_PRINCIPLED'); im=t.nodes.new('ShaderNodeTexImage'); im.image=bpy.data.images.load(path)
    t.links.new(im.outputs['Color'],b.inputs['Base Color']); t.links.new(im.outputs['Alpha'],b.inputs['Alpha']); b.inputs['Roughness'].default_value=.5
    me=bpy.data.meshes.new('pic'); me.from_pydata([(-w/2,-h/2,0),(w/2,-h/2,0),(w/2,h/2,0),(-w/2,h/2,0)],[],[(0,1,2,3)]); u=me.uv_layers.new()
    for i,q in enumerate(((0,0),(1,0),(1,1),(0,1))): u.data[i].uv=q
    o=add(me,'text',k,parent); o.location=c; o.rotation_euler=rot; return o
def warn(c,h,parent=None):
    bm=bmesh.new(); bm.faces.new([bm.verts.new(p) for p in((-h*.58,0,-h/2),(h*.58,0,-h/2),(0,0,h/2))]); me=bpy.data.meshes.new('text'); bm.to_mesh(me); bm.free(); o=add(me,'text','yellow',parent); o.location=c
    text('!',Vector(c)+Vector((0,-.02,-h*.1)),h*.72,'ink',parent=parent)
# ---------- room
box((0,0,-2),(260,120,4),'bench','bench',.3); box((0,62,60),(400,2,300),'wall','wall',0)
# ---------- base with the front cover off
for x in(-17,17):
    for y in(-11,11): cyl((x,y,1),1.5,2,'black',b=.2)
box((0,0,2.6),(40,30,1.2),'coat'); box((0,0,26),(42,31,2),'coat',b=.25)
box((0,14.2,14),(38,.3,21.6),'zinc','plate',.05)
for x in(-19.4,19.4):
    box((x,-13.6,14),(1.6,1.6,21.8),'coat'); box((x*1.02,.7,14),(.5,27,21.6),'coat',b=.1)
for x in(-16.5,16.5):
    for y in(-12.5,12.5): bolt((x,y,27.15))
for z in(5,23): 
    for x in(-19.4,19.4): cyl((x,-14.4,z),.28,.1,'black','Y',seg=20,b=0)       # cover screw holes
# ---------- servo drive
D=Vector((-13.5,6,13))
box(D,(5.6,15,16.8),'drive','drive',.2); box((-13.5,-1.6,13),(5.3,.5,16.4),'black','face',.15)
for i in range(13): box((-13.5,-.5+i*1.05,21.43),(4.4,.45,.1),'black',b=0)      # vent slots
for i in range(9): box((-10.68,3+i*1.1,13),(.12,.35,12),'black',b=0)             # heat sink side
box((-13.5,6,3.9),(5.0,13,.7),'alu'); box((-13.5,13.6,21.9),(3,.5,1.6),'alu')
LCD=box((-13.9,-1.95,19.6),(2.9,.15,1.3),'lcd','lcd',.03)
CHG=cyl((-11.6,-1.95,19.6),.16,.12,'ledoff','Y',seg=16,b=0)
PORT=dict(comms=17.4,sto=15.0,mains=12.2,power=9.0,enc=5.9)
for k,z in PORT.items():
    w,h=dict(comms=(1.7,1.5),sto=(2.6,1.2),mains=(3.4,1.6),power=(3.4,1.6),enc=(2.4,1.5))[k]
    box((-13.5,-1.95,z),(w+.35,.3,h+.35),'plastic',b=.05); box((-13.5,-2.08,z),(w,.12,h),'lcd','socket_'+k,.02)
    for i in range({'comms':8,'sto':8,'mains':3,'power':3,'enc':9}[k]):
        n={'comms':8,'sto':8,'mains':3,'power':3,'enc':9}[k]; box((-13.5+(i-(n-1)/2)*w*.86/n,-2.16,z),(w*.42/n,.06,h*.45),'brass',b=0)
for i,ch in enumerate('- 0 0 0 0'.split()): text(ch,(-14.95+i*.52,-2.04,19.6),.95,'digit')
for i in range(4):
    kx=-14.95+i*.8; box((kx,-1.93,18.5),(.64,.16,.46),'plastic','key',.05)
    if i in(1,2):
        bm=bmesh.new(); k=1 if i==1 else -1; bm.faces.new([bm.verts.new(p) for p in((-.13*k,0,-.09*k),(.13*k,0,-.09*k),(0,0,.12*k))]); me=bpy.data.meshes.new('text'); bm.to_mesh(me); bm.free(); add(me,'text','ink').location=(kx,-2.025,18.5)
    else: text('M' if i==0 else '<',(kx,-2.025,18.5),.3,'ink')
text('CN6',(-15.35,-1.88,17.4),.52)
for k,t in dict(sto='CN10',mains='L1  L2  PE',power='U  V  W',enc='CN2').items(): text(t,(-13.5,-1.88,PORT[k]+1.22),.52)
box((-13.5,-1.88,10.62),(5.0,.03,.05),'print','text',0); box((-13.5,-1.88,13.65),(5.0,.03,.05),'print','text',0)
warn((-11.35,-1.89,17.4),.85); text('AC SERVO DRIVE',(-13.5,-1.88,20.72),.4)
for i in range(9): box((-10.55,3+i*1.1,13),(.34,.16,13.2),'alu','fin',.03)
for x in(-15.7,-11.3): bolt((x,-1.8,4.95),'Y',.2)
box((-13.5,5.5,4.5),(4.6,10,.12),'black','fan',0)
box((-10.66,-.4,16),(.05,1.6,2.6),'plastic','text',0)
# ---------- mounting plate: two open wiring ducts, rail with the control gear, filter, earth bar
ZR=12.8
box((-2.0,13.6,ZR),(15.4,.8,3.5),'zinc','rail',.05)
def din(x,w,h,d,m,n): return box((x,13.2-d/2,ZR),(w,d,h),m,n,.15)
din(-6.9,3.6,8.4,6.6,'plastic','breaker'); box((-6.9,6.2,ZR),(3.4,1,4.4),'plastic',b=.12); box((-6.9,5.72,ZR+1.55),(3.2,.05,.7),'ink','text',0); text('C16',(-6.9,5.68,ZR+1.55),.55)
for x in(-7.8,-6.0): box((x,5.5,ZR+.1),(.85,1.5,1.0),'black',b=.12)
for x in(-7.8,-6.0):
    for z in(ZR+3.4,ZR-3.4): cyl((x,6.55,z),.34,.1,'steel','Y',seg=20,b=0); box((x,6.48,z),(.5,.05,.09),'black','text',0)
din(-2.5,4.2,9.6,9.4,'alu','psu'); box((-2.5,3.75,ZR),(4,.2,9.2),'plastic',b=.05); text('24 V',(-3.2,3.62,ZR+2.9),.85,'ink'); text('5 A',(-1.4,3.62,ZR+2.9),.55,'ink')
for i in range(6): box((-2.5,3.62,ZR-1.4+i*.55),(2.8,.06,.22),'black','text',b=0)
for i in range(4): cyl((-3.8+i*.87,3.6,ZR-3.9),.28,.12,'steel','Y',seg=16,b=0); box((-3.8+i*.87,3.52,ZR-3.9),(.4,.04,.08),'black','text',0)
PL=cyl((-1.3,3.6,ZR+3.9),.14,.1,'ledoff','Y',seg=12,b=0); cyl((-1.9,3.6,ZR+3.9),.2,.12,'steel','Y',seg=16,b=0)
din(1.8,2.3,10,10.4,'yellow','relay'); box((1.8,2.75,ZR),(2.1,.2,5.6),'plastic',b=.05); text('SAFETY',(1.8,2.63,ZR+2.3),.46,'ink')
for z in(ZR-4.1,ZR+4.1):
    for i in range(3): cyl((1.1+i*.7,2.7,z),.24,.12,'steel','Y',seg=16,b=0)
for i in range(3): cyl((2.4,2.62,ZR+1.3-i*.8),.12,.08,'ledoff','Y',seg=12,b=0); box((1.5,2.63,ZR+1.3-i*.8),(.7,.02,.1),'ink','text',0)
TB=[]
for i in range(5):       # terminal blocks
    x=3.45+i*.62; TB.append(x); box((x,10.6,ZR),(.56,5.2,5.4),('duct','duct','duct','blue','earth')[i],'terminal',.06)
    for z in(ZR-1.9,ZR+1.9): box((x,7.95,z),(.34,.14,.5),'orange','text',.03); box((x,7.98,z+(.55 if z>ZR else -.55)),(.3,.06,.3),'ink','text',0)
PB=(16.1,11.4,15.3); box(PB,(5.4,1.2,7.2),'black','carrier',.1); box((PB[0],10.62,PB[2]),(5.2,.16,7.0),'pcb','pcb',.02); PT=[13.95+i*.72 for i in range(7)]
def bit(x,z,w,h,m,d=.16): box((x,10.54-d/2,z),(w,d,h),m,'text',0)
for z,sg in((18.15,1),(12.45,-1)):      # green screw terminals along both edges
    box((PB[0],9.95,z),(5.1,1.2,.95),'green','terminals',.05)
    for x in PT: cyl((x,9.32,z+sg*.12),.17,.08,'steel','Y',seg=12,b=0); box((x,9.27,z+sg*.12),(.24,.03,.05),'ink','text',0); box((x+.36,9.34,z),(.04,.05,.9),'ink','text',0)
for i in range(3):
    x=14.35+i*1.75; bit(x,15.9,.62,.62,'ink',.12); bit(x,16.95,.95,.42,'yellow',.2)
    for k in range(6): bit(x-.36+k*.145,16.95,.07,.2,'white',.24)
    for k in range(4): bit(x-.5,15.55+k*.24,.12,.1,'brass',.05); bit(x+.5,15.55+k*.24,.12,.1,'plastic',.05)
for x in(14.6,16.0): bit(x,14.0,1.2,1.35,'relayb',1.0)
cyl((17.4,10.2,14.4),.3,.7,'black','Y',seg=24); cyl((17.4,9.84,14.4),.26,.03,'steel','Y',seg=24,b=0); bit(18.2,13.75,.55,.45,'brass',.35)
text('LOAD CELL',(17.75,10.51,15.05),.3,'print'); PCL=cyl((18.35,10.5,14.75),.09,.08,'ledoff','Y',seg=12,b=0)
for x in(13.75,18.45):
    for z in(17.3,13.3): cyl((x,10.5,z),.15,.06,'steel','Y',seg=12,b=0)
box((15.6,13.3,9.7),(6,.35,1.1),'copper','earthbar',.05); EB=[13.3+i*.92 for i in range(6)]
for x in EB: bolt((x,13.0,9.7),'Y',.3)
WM=['wireb','wirer','blue','wirek','wireg']; GAP={}
def duct(n,a,b_,z,h=3.0,d=3.6,p=1.05):     # U profile on the plate, slotted walls, front cover taken off
    L=b_-a; mid=(a+b_)/2; box((mid,13.92,z),(L,.14,h),'duct','duct',0); k=int((L-.5)/p); GAP[n]=[a+.25+p*(i+.5) for i in range(k)]
    for sg in(-1,1):
        box((mid,13.45,z+sg*h/2),(L,.95,.14),'duct','duct',0)
        for i in range(k+1): box((a+.25+p*i,13-(d-.9)/2,z+sg*h/2),(.5,d-.9,.14),'duct','duct',0); box((a+.25+p*i,13.9-d,z+sg*(h/2-.13)),(.5,.14,.36),'duct','duct',0)
    j=0
    for y in(11.0,11.75,12.5):
        for zz in(-.95,-.3,.35,1.0):
            rr=random.choice((.15,.18,.21,.24)); tube([(x_,y+random.uniform(-.1,.1),z+zz+random.uniform(-.07,.07)) for x_ in [a+.1+(L-.2)*q/7 for q in range(8)]],rr,WM[(j*3+int(y*4))%5],'fill'); j+=1
duct('A',-9.9,18.6,20.9); duct('B',-9.9,18.6,5.3)
def gap(n,x): return min(GAP[n],key=lambda g:abs(g-x))
LEADS=[]        # name, radius, colour, points
def up(x,y,z,m,rr=.16): g=gap('A',x); LEADS.append(('up',rr,m,[(x,y,z),(x*.6+g*.4,y+.5,z+.45),(g,11.0,18.75),(g,11.2,19.4),(g,11.4,20.3)]))
def dn(x,y,z,m,rr=.16): g=gap('B',x); LEADS.append(('dn',rr,m,[(x,y,z),(x*.6+g*.4,y+.5,z-.35),(g,11.0,7.35),(g,11.2,6.8),(g,11.4,6.0)]))
for x,m in((-7.8,'wireb'),(-6.0,'blue')): up(x,8.6,ZR+4.2,m,.2)
for x,m in((-3.9,'wireb'),(-2.9,'blue'),(-1.4,'earth')): up(x,9.0,ZR+4.8,m)
for x,m in((1.2,'wirer'),(2.2,'wirek')): up(x,9.2,ZR+5,m)
for x,m in zip(TB,('wirer','wirek','wireb','blue','earth')): up(x,9.4,ZR+2.7,m); dn(x,9.4,ZR-2.7,m)
for x,m in((-3.9,'wirer'),(-1.4,'wirek')): dn(x,10.4,ZR-4.8,m)
for x,m in((1.1,'wirer'),(2.6,'wirek')): dn(x,10.6,ZR-5,m)
for x,m in zip(PT[1:6],('wirer','wirek','wireg','earth','blue')): up(x,9.9,18.65,m,.12)
for x,m in zip(PT[0:7:2],('wirer','wirek','wireb','blue')): dn(x,9.9,11.95,m,.12)
for x in EB[1:5]: LEADS.append(('earth',.17,'earth',[(x,12.78,9.5),(x*.7+gap('B',x)*.3,12.2,8.4),(gap('B',x),11.4,7.4),(gap('B',x),11.3,6.8),(gap('B',x),11.4,6.0)]))
# ---------- motor, belt, screws
MX,MY=8,2
box((MX,MY,20.3),(9,8.5,.9),'zinc',b=.1)
for sx in(-1,1): box((MX+sx*4,MY+2.9,22.8),(.8,3,4.4),'zinc',b=.1)
box((MX,MY,19.4),(6,6,.9),'alu','flange',.1)
for sx in(-1,1):
    for sy in(-1,1): bolt((MX+sx*2.4,MY+sy*2.4,18.85),r=.3)
box((MX,MY,14.6),(5.7,5.7,8.8),'motor','body',.5)
for sx in(-1,1):
    for i in range(5): box((MX+sx*(1.1+.0*i),MY-2.9,14.6),(.16,.12,7.6),'black',b=0)
box((MX,MY,9.2),(5.6,5.6,2),'alu','brakehousing',.35); box((MX,MY,6.7),(5.2,5.2,3),'motor','encodercap',.5)
box((MX,MY-3.0,16.6),(3.4,.06,2.2),'alu','plateblank',0); text('AC SERVO MOTOR',(MX,MY-3.05,17.3),.36,'ink'); text('400 W   3000 rpm',(MX,MY-3.05,16.7),.34,'ink'); text('BRAKE 24 V',(MX,MY-3.05,16.1),.34,'ink')
for sx in(-1,1):
    for i in range(7): box((MX+sx*2.92,MY,11.2+i*1.0),(.22,4.6,.28),'motor','fin',.04)
for sx in(-1,1):
    for z in(8.6,9.8): cyl((MX+sx*2.2,MY-2.85,z),.16,.12,'steel','Y',seg=12,b=0)
def sock(c,s,axis): box(c,s,'black','sock',.15)
sock((MX+3.3,MY,15.4),(1,3,2.2),'X'); sock((MX+3.3,MY,11.0),(1,2.4,1.8),'X'); sock((MX,MY-3,6.9),(2.6,.9,1.9),'Y')
PUL=[]
def pulley(x,y,r):
    e=bpy.data.objects.new('pulley',None); COL.objects.link(e); e.location=(x,y,22.6)
    cyl((0,0,0),r,1.7,'alu',seg=48,parent=e)
    for z in(-.95,.95): cyl((0,0,z),r+.3,.16,'alu',seg=48,b=.03,parent=e)
    for i in range(5):
        a=i*math.tau/5; cyl((math.cos(a)*r*.6,math.sin(a)*r*.6,1.04),r*.17,.03,'black',seg=20,b=0,parent=e)
    PUL.append((e,r)); return e
DY=-6.0      # the press frame stands in the middle of the base
pulley(MX,MY,1.7); pulley(-14,4+DY,2.6); pulley(14,4+DY,2.6)
def belt_path(n=520):
    # hull of the three pulleys
    cs=[((MX,MY),1.78),((14,4+DY),2.68),((-14,4+DY),2.68)]; pts=[]
    P=[(c[0]+r*math.cos(a),c[1]+r*math.sin(a)) for c,r in cs for a in [i*math.tau/240 for i in range(240)]]
    P=sorted(set(P))
    def half(Q):
        h=[]
        for p in Q:
            while len(h)>1 and (h[-1][0]-h[-2][0])*(p[1]-h[-2][1])-(h[-1][1]-h[-2][1])*(p[0]-h[-2][0])<=0: h.pop()
            h.append(p)
        return h[:-1]
    H=half(P)+half(P[::-1]); H.append(H[0]); Ls=[0]
    for a,b in zip(H,H[1:]): Ls.append(Ls[-1]+math.dist(a,b))
    out=[];j=0
    for i in range(n):
        s=Ls[-1]*i/n
        while Ls[j+1]<s: j+=1
        t=(s-Ls[j])/(Ls[j+1]-Ls[j]); out.append((H[j][0]+(H[j+1][0]-H[j][0])*t,H[j][1]+(H[j+1][1]-H[j][1])*t))
    return out,Ls[-1]
BP,BL=belt_path(); bm=bmesh.new(); ring=[]
for i,(x,y) in enumerate(BP):
    a,b=BP[i-1],BP[(i+1)%len(BP)]; t=Vector((b[0]-a[0],b[1]-a[1])).normalized(); nx,ny=t.y,-t.x
    ring.append([bm.verts.new((x+nx*o,y+ny*o,22.6+z)) for o,z in((0,-.75),(.2,-.75),(.2,.75),(0,.75))])
for i in range(len(ring)):
    a,b=ring[i-1],ring[i]
    for k in range(4): bm.faces.new((a[k],b[k],b[(k+1)%4],a[(k+1)%4]))
me=bpy.data.meshes.new('belt'); bm.to_mesh(me); bm.free(); add(me,'belt','belt')
MARK=[box((0,0,0),(.9,.05,1.5),'white','beltmark',0) for _ in range(6)]
# ---------- press frame
BEFORE=set(COL.objects)
SCR=[]
for sx in(-14,14):
    e=bpy.data.objects.new('screw',None); COL.objects.link(e); e.location=(sx,4,0)
    cyl((0,0,41),.86,38,'steel',seg=32,parent=e); 
    h=tube([(1.02*math.cos(i*math.tau/8),1.02*math.sin(i*math.tau/8),27.6+i*1.15/8) for i in range(int(30.4/1.15*8))],.2,'steel','thread',res=2); h.parent=e; SCR.append(e)
    cyl((sx,9.2,42.5),1.35,31,'steel',seg=48)                     # guide column
    cyl((sx,4,27.9),2.5,1.8,'alu'); 
    for i in range(6): bolt((sx+1.9*math.cos(i*math.tau/6),4+1.9*math.sin(i*math.tau/6),28.9),r=.24)
box((0,6.6,59.5),(35,9.5,4),'coat','topbeam',.35)
for sx in(-14,14): bolt((sx,9.2,61.65),r=1.0); cyl((sx,4,61.7),1.5,.5,'alu')
XH=bpy.data.objects.new('crosshead',None); COL.objects.link(XH)
box((0,6.4,0),(35,9,4.6),'coat','xh',.4,XH)
for sx in(-14,14):
    cyl((sx,4,-2.9),1.9,1.6,'alu',parent=XH); cyl((sx,9.2,2.9),2,1.4,'alu',parent=XH); cyl((sx,4,2.6),1.9,.8,'alu',parent=XH)
    for i in range(4): bolt((sx+1.45*math.cos(i*math.pi/2+.78),4+1.45*math.sin(i*math.pi/2+.78),3.1),r=.2,parent=XH)
cyl((0,4,-3.7),3.2,3,'steel','Z','loadcell',48,.2,XH); cyl((0,4,-3.7),3.24,.5,'dark','Z','lcband',48,0,XH); box((0,.6,-3.7),(1.3,.8,1.1),'black',parent=XH)
cyl((0,4,-5.8),1.7,1.4,'steel',parent=XH); cyl((0,4,-7.2),4.2,1.6,'steel','Z','platen',64,.12,XH)
cyl((0,4,28.2),4.8,2.4,'steel','Z','lowplaten',64,.15); 
for r in(1.6,2.8,4.0): 
    t=tube([(r*math.cos(a*math.tau/24),4+r*math.sin(a*math.tau/24),29.42) for a in range(25)],.03,'dark',res=3)
CLX=[(0,.3,-3.9),(-1.5,-.6,-4.3),(-4.5,-.4,-4.2),(-7,1.2,-2.9),(-9.5,1.72,-1.3),(-14,1.72,-1.1),(-17.2,1.9,-1.1),(-18.1,3.4,-1.6)]
for x in(-9.5,-12,-14.5): box((x,1.7,-1.2),(.5,.55,.8),'white','clip',b=.05,parent=XH)
# limit switches on a rail
box((18.2,9.2,42.2),(.9,.9,30.4),'alu','rail2',.08); box((18.2,9.2,57.2),(1.2,1.2,.5),'black','cap',.1)
for i in range(29): box((18.2,8.73,28.5+i),(.5 if i%5 else .8,.03,.07),'ink','text',0)
for z in(39.5,55.6):
    box((18.3,7.7,z),(1.7,2,3.2),'plastic','switch',b=.2); box((18.3,6.68,z-.5),(1.1,.04,1.3),'ink','text',0); box((18.3,6.5,z+1),(.3,1.5,.25),'steel','lever',b=0); cyl((18.3,5.6,z+1),.45,.4,'black','X','roller',seg=24)
box((17.4,5.7,0),(2.6,.5,.6),'steel','actuator',.05,XH)
for i,(z,gy) in enumerate(((39.5,12.1),(55.6,13.0))):
    cyl((17.2,gy,27.35),.42,.7,'black',name='gland',seg=6,b=.05); g=gap('A',17.2)
    LEADS.append(('limit',.2,'cable',[(18.7,8.75+DY,z-.2),(19.0,9.9+DY+i*.5,z-.9),(19.0,10.4+DY+i*.6,z-4),(18.5,10.6+DY+i*.7,33-i),(17.4,gy+DY,29.5),(17.2,gy+DY,27.4),(17.2,gy+DY,24.9),(17.2,gy+DY+2.4,24.3),(g if i else gap('A',16.1),12.1+i*.55,23.3),(g if i else gap('A',16.1),12.0+i*.5,22.2),(g if i else gap('A',16.1),12.0+i*.4,21.2)]))
FRAME=[o for o in COL.objects if o not in BEFORE and not o.parent and o is not XH]
# brand plate, capacity, warnings, name plate
HERE=os.path.dirname(os.path.abspath(sys.argv[sys.argv.index('-P')+1]))
LOGO=os.path.join(os.path.dirname(os.path.abspath(sys.argv[sys.argv.index('-P')+1])),'logo.png')
FRAME.append(picture(LOGO,(0,1.82,59.55),8.0,3.075)); text('50 kN',(-14.6,1.88,1.0),1.5,'ink',parent=XH,al='LEFT'); warn((14.6,1.88,.1),2.0,XH)
box((-19.4,-14.45,21.2),(1.1,.04,1.5),'yellow','text',0); warn((-19.4,-14.48,21.2),.9); box((19.4,-14.45,17.5),(1.2,.04,3.2),'alu','text',0)
for i in range(6): box((19.4,-14.48,18.7-i*.45),(.8 if i%2 else .95,.02,.1),'ink','text',0)
for o in FRAME: o.location.y+=DY
# ---------- sample: a 5 x 10 cm concrete cylinder cut into pieces, so it can break
H=10.0; CZ=29.4+H/2; random.seed(11); PIECE=[]
def rp():
    a=random.uniform(0,math.tau); q=2.5*math.sqrt(random.random()); return Vector((q*math.cos(a),q*math.sin(a),random.uniform(-H/2,H/2)))
seeds=[rp() for _ in range(40)]
for _ in range(11):      # crushed spots near the skin: clusters of small chips
    a=random.uniform(0,math.tau); h=random.gauss(0,2.2); sp=Vector((2.2*math.cos(a),2.2*math.sin(a),max(-4.2,min(4.2,h))))
    seeds+=[q for q in(sp+Vector([random.gauss(0,.42) for _ in range(3)]) for _ in range(9)) if math.hypot(q.x,q.y)<2.5]
for i,sd in enumerate(seeds):
    bm=bmesh.new(); bmesh.ops.create_cone(bm,cap_ends=True,segments=48,radius1=2.5,radius2=2.5,depth=H)
    for j,t in enumerate(seeds):
        if i==j: continue
        q=bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=(sd+t)/2,plane_no=(t-sd).normalized(),clear_outer=True)
        ed=[e for e in q['geom_cut'] if isinstance(e,bmesh.types.BMEdge)]
        if ed: bmesh.ops.contextual_create(bm,geom=ed)
    if not bm.verts: bm.free(); continue
    c=sum((v.co for v in bm.verts),Vector())/len(bm.verts); bmesh.ops.translate(bm,verts=bm.verts,vec=-c); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); size=max(v.co.length for v in bm.verts)
    me=bpy.data.meshes.new('piece'); bm.to_mesh(me); bm.free(); o=add(me,'piece','concrete'); PIECE.append((o,c))
CRUMB=[]      # grit that only shows once the sample is broken
for i in range(150):
    bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=1,radius=random.uniform(.05,.15))
    for v in bm.verts: v.co*=random.uniform(.65,1.3)
    me=bpy.data.meshes.new('crumb'); bm.to_mesh(me); bm.free(); o=add(me,'crumb','concrete'); c=rp()*.93; CRUMB.append((o,c)); o.hide_render=True
FALL=os.path.join(HERE,'fall.json'); FD=[]; ORG=Vector((0,4+DY,CZ))
def simulate(frames=100):      # Bullet, 1 unit = 1 cm, 120 steps a second; every second step is kept
    bpy.context.preferences.edit.keyframe_new_interpolation_type='LINEAR'; random.seed(5)
    S.render.fps=120; S.gravity=(0,0,-981); S.frame_start=1; S.frame_end=frames*2+2; bpy.ops.rigidbody.world_add(); rw=S.rigidbody_world
    rc=bpy.data.collections.new('rb'); rw.collection=rc; rw.substeps_per_frame=12; rw.solver_iterations=40; rw.point_cache.frame_start=1; rw.point_cache.frame_end=S.frame_end
    def body(o,kind,shape,layers,fr=.75,bo=.08):
        rc.objects.link(o)
        if not o.rigid_body:
            with bpy.context.temp_override(object=o,active_object=o,selected_objects=[o]): bpy.ops.rigidbody.object_add()
        b=o.rigid_body; b.type=kind; b.collision_shape=shape; b.friction=fr; b.restitution=bo; b.use_margin=True; b.collision_margin=.01; b.collision_collections=[i in layers for i in range(20)]; return b
    T=[]
    def solid(o): T.append(o); return body(o,'PASSIVE','CONVEX_HULL',(0,1))
    solid(box((0,0,26),(42,31,2),'coat','t',0)); solid(cyl((0,4+DY,28.2),4.8,2.4,'steel','Z','t',48,0))
    for sx in(-14,14): solid(cyl((sx,4+DY,40),1.5,26,'steel','Z','t',24,0)); solid(cyl((sx,4+DY,28),1.9,2,'steel','Z','t',24,0))
    top=cyl((0,4+DY,40.25),4.2,1.6,'steel','Z','t',48,0); b=solid(top); b.kinematic=True; z0=top.location.z
    for n in range(0,17): e=min(1,n/15); top.location.z=z0-.6*e*(2-e); top.keyframe_insert('location',frame=1+n)
    for P,lay in((PIECE,(0,)),(CRUMB,(1,))):
        for o,c in P:
            o.location=ORG+c; o.rotation_euler=(0,0,0); b=body(o,'ACTIVE','CONVEX_HULL',lay); vol=max(v.co.length for v in o.data.vertices)**3
            b.mass=max(.02,vol*2.3); b.linear_damping=.04; b.angular_damping=.25; b.use_deactivation=True; b.deactivate_linear_velocity=1.5; b.deactivate_angular_velocity=.6
            rho=math.hypot(c.x,c.y); u=Vector((c.x,c.y,0)).normalized() if rho>.01 else Vector((1,0,0)); bulge=1-(abs(c.z)/(H/2))**2*.55
            v=u*(SPEED*(.25+rho/2.5)*bulge*random.uniform(.6,1.25))+Vector((random.uniform(-9,9),random.uniform(-9,9),-20*(c.z+H/2)/H)); spin=Vector([random.uniform(-4,4) for _ in range(3)])*(rho/2.5)
            o.keyframe_insert('location',frame=1); o.keyframe_insert('rotation_euler',frame=1); b.kinematic=True; b.keyframe_insert('kinematic',frame=1)
            o.location=ORG+c+v*(2/120); o.rotation_euler=spin*(2/120); o.keyframe_insert('location',frame=3); o.keyframe_insert('rotation_euler',frame=3); b.kinematic=False; b.keyframe_insert('kinematic',frame=3)
    out=[]
    for f in range(1,S.frame_end+1):
        S.frame_set(f)
        if f%2: dg=bpy.context.evaluated_depsgraph_get(); out.append([[round(x,3) for x in(*m.to_translation(),*m.to_quaternion())] for m in(o.evaluated_get(dg).matrix_world for o,_ in PIECE+CRUMB)])
    json.dump(out,open(FALL,'w'),separators=(',',':')); n=len(PIECE)
    mv=max((Vector(a[:3])-Vector(b[:3])).length for a,b in zip(out[-1],out[-7])); P=out[-1]
    print('SIM pieces',n,'crumbs',len(CRUMB),'frames',len(out)); print('SIM still moving, cm in 0.1 s:',round(mv,2))
    print('SIM on lower plate',sum(p[2]>29.3 for p in P[:n]),'on base',sum(26.9<p[2]<=29.3 for p in P[:n]),'below base',sum(p[2]<26.9 for p in P),'highest',round(max(p[2] for p in P),1),'x',round(min(p[0] for p in P),1),round(max(p[0] for p in P),1),'y',round(min(p[1] for p in P),1),round(max(p[1] for p in P),1))
SPEED=55
# ---------- control console: a sloped desk housing beside the press, 7 inch touch panel and emergency stop on its face
CW=21.6; PROF=[(-9,0),(-9,3),(-1,22.4),(5.5,22.4),(8,19),(8,0)]
PC=bpy.data.objects.new('console_e',None); COL.objects.link(PC); PC.location=(35,-4,.35); PC.rotation_euler=(0,0,math.radians(-13))
bm=bmesh.new(); L_,R_=[[bm.verts.new((x,y,z)) for y,z in PROF] for x in(-CW/2,CW/2)]; n=len(PROF); bm.faces.new(L_); bm.faces.new(R_[::-1])
for i in range(n): bm.faces.new((L_[i],R_[i],R_[(i+1)%n],L_[(i+1)%n]))
bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bmesh.ops.bevel(bm,geom=bm.edges[:],offset=.45,segments=3,affect='EDGES',profile=.5)
me=bpy.data.meshes.new('console'); bm.to_mesh(me); bm.free(); add(me,'console','coat',PC)
box((0,.2,.45),(CW+.12,16.6,.5),'dark','consolebase',.1,PC)
for x in(-8.6,8.6):
    for y in(-6.5,6): cyl((x,y,-.1),.9,.5,'black',b=.1,parent=PC)
for sx in(-1,1):
    for i in range(6): box((sx*CW/2,1.2+i*1.0,13),(.06,.35,5),'black','text',0,PC)
    for y,z in((-6.9,3.4),(6.2,3.4),(5.6,18.6)): cyl((sx*(CW/2+.02),y,z),.3,.14,'steel','X','bolt',20,.03,PC)
TILT=math.atan2(8,19.4); FT=13.2/21; FP=Vector((0,-9+8*FT,3+19.4*FT)); FN=Vector((0,-math.cos(TILT),math.sin(TILT)))
PE=bpy.data.objects.new('panel',None); COL.objects.link(PE); PE.parent=PC; PE.location=FP-FN*.5; PE.rotation_euler=(-TILT,0,0)
box((0,-.95,0),(19.4,.85,12.8),'alu','pframe',.32,PE); box((0,-1.4,0),(18.7,.1,12.1),'glass','pglass',.05,PE)
cyl((8.75,-1.46,-5.55),.09,.03,'led','Y','text',seg=12,b=0,parent=PE)
for sx in(-1,1):
    for sz in(-1,1): cyl((sx*9.35,-1.4,sz*6.05),.12,.06,'dark','Y','text',seg=12,b=0,parent=PE)
def lcdmat():       # a lit display behind glass: it glows, reflects the room and darkens towards the edge like the rest of the scene
    k=bpy.data.materials.new('display'); k.use_nodes=True; t=k.node_tree; b=next(x for x in t.nodes if x.type=='BSDF_PRINCIPLED'); im=t.nodes.new('ShaderNodeTexImage'); im.interpolation='Cubic'; im.extension='EXTEND'
    b.inputs['Base Color'].default_value=(.012,.014,.015,1); b.inputs['Roughness'].default_value=.16; b.inputs['Specular IOR Level'].default_value=.6; b.inputs['Emission Strength'].default_value=1.75
    t.links.new(im.outputs['Color'],b.inputs['Emission Color']); return k,im
LCDM,LCDI=lcdmat(); me=bpy.data.meshes.new('screen'); me.from_pydata([(-8,-1.462,-5),(8,-1.462,-5),(8,-1.462,5),(-8,-1.462,5)],[],[(0,1,2,3)]); u=me.uv_layers.new()
for i,q in enumerate(((0,0),(1,0),(1,1),(0,1))): u.data[i].uv=q
SCREEN=add(me,'screen',LCDM,PE)
def show(n):
    p=os.path.join(HERE,'page','ui',n+'.png'); old=LCDI.image; LCDI.image=bpy.data.images.load(p)
    if old: bpy.data.images.remove(old)
# emergency stop low on the right of the face, our logo small on the left
ES=(7.3,-.5,-9.6); cyl(ES,1.75,.12,'yellow','Y','ering',48,.03,PE); cyl((ES[0],-.75,ES[2]),1.15,.5,'dark','Y','ecollar',40,.06,PE); cyl((ES[0],-1.25,ES[2]),.75,.9,'dark','Y','estem',32,.03,PE); cyl((ES[0],-1.95,ES[2]),1.35,.8,'red','Y','ebutton',48,.28,PE)
for i in range(3):   # turn-to-release arrows
    a=i*math.tau/3; o=box((ES[0]+math.cos(a)*.75,-2.37,ES[2]+math.sin(a)*.75),(.42,.03,.12),'white','text',0,PE); o.rotation_euler=(0,-a+math.pi/2,0)
# ---------- glands where cables pass a panel
def gland(c,axis,rr): 
    for sg in(-1,1):
        d=Vector({'X':(sg*.55,0,0),'Z':(0,0,sg*1.2)}[axis]); cyl(Vector(c)+d,rr*1.75,.5,'black',axis,'gland',6,.05); cyl(Vector(c)+d*1.7,rr*1.4,.5,'black',axis,'gland',24,.05)
GY=(-1.0,1.6,4.2); GZ=7.2
for y,q in zip(GY,(.3,.27,.22)): gland((19.79,y,GZ),'X',q)
gland((-19.79,8,8.5),'X',.5)
for x in(-7.5,-5.6,-3.7): cyl((x,8.3,3.2),.45,.8,'black','Y','gland',6,.05,PC)
LEADS+=[('supply',.48,'cable',[(-46,40,.6),(-34,20,.6),(-28,10,2.6),(-24,8.2,7.4),(-21.4,8,8.5),(-19.8,8,8.5),(-18.6,8.2,8.7),(-17.95,9.6,11),(-17.9,11.6,16),(-17.6,12.2,20.5),(-15.6,12.2,22.6),(-12.4,12.1,22.6),(-10.4,12.0,21.6),(-8.8,12.0,21.0)]),
 ('cell',.2,'cable',[(-18.6,9.4+DY,27.4),(-18.6,9.4+DY,24.7),(-18.6,7,24.2),(-18.5,10.2,23.2),(-17.6,10.9,22.6),(-14,10.8,22.7),(-11.2,11.0,22.4),(-10.2,11.1,21.7),(-8.6,11.2,21.3)]),
 None,None]
cyl((-18.6,9.4+DY,27.35),.42,.7,'black',name='gland',seg=6,b=.05)
bpy.context.view_layer.update(); PW=lambda v: tuple(PC.matrix_world@Vector(v))
def outside(i):      # from the console's back, over the bench, into the base
    x=-7.5+i*1.9; y=GY[i]; return [PW((x,8.6,3.2)),PW((x,10.4,2.7)),(27.5-i*1.0,8.2+i*1.6,.75),(23.9-i*.2,5.2+i*2.0,.75),(22.2,y+1.6,2.6),(21.5,y+.3,5.6),(20.6,y,GZ),(19.79,y,GZ)]
gB=gap('B',18.0); gC=gap('B',16.9)
LEADS[-2]=('ppower',.27,'cable',outside(1)+[(18.6,GY[1],GZ),(17.8,4.2,7.0),(17.9,8.6,7.7),(gB,10.9,7.5),(gB,11.2,6.8),(gB,11.4,6.0)])
LEADS[-1]=('estop',.22,'cable',outside(2)+[(18.6,GY[2],GZ),(17.2,6.0,7.6),(16.9,9.0,7.9),(gC,11.0,7.6),(gC,11.2,6.8),(gC,11.4,6.0)])
HOLES=[(19.79,y,GZ) for y in GY]+[(-19.79,8,8.5),(17.2,12.1+DY,26),(17.2,13.0+DY,26),(-18.6,9.4+DY,26)]
# ---------- the six cables
F=-3.4
CAB=dict(
 mains=(.48,[(-6.9,8.4,8.5),(-6.9,7.6,6.4),(-7.4,1.0,4.0),(-8.4,-3.5,4.0),(-9.0,-6.2,4.6),(-9.6,-7.6,8.2),(-11.4,-6.6,11.6),(-13.5,F-.8,12.2)]),
 sto=(.27,[(1.8,6.4,7.7),(1.7,5.2,5.6),(1.2,1.5,3.8),(.4,-3,3.8),(-4,-6.0,3.6),(-8.0,-7.4,4.6),(-8.8,-8.4,9.5),(-10.8,-7,14.3),(-13.5,F-.6,15.0)]),
 comms=(.3,outside(0)+[(18.5,GY[0],GZ),(17.2,-3.2,6.0),(14.4,-7.2,4.2),(6,-9.2,3.6),(-3,-8.9,3.6),(-7.4,-9.4,4.6),(-8.0,-9.8,11),(-10.4,-7.8,16.6),(-13.5,F-.6,17.4)]),
 power=(.52,[(-13.5,F-.8,9.0),(-11.6,-7.0,7.8),(-9.4,-7.0,4.4),(-5,-7.2,3.8),(0,-5.4,3.8),(3.2,-3.4,3.8),(7.0,-2.7,3.8),(10.6,-2.4,3.9),(13.6,-1.9,5.2),(16.2,-.9,8.6),(17.0,.6,12.2),(16.4,1.7,14.8),(14.8,2,15.4),(12.65,2,15.4)]),
 enc=(.36,[(-13.5,F-.6,5.9),(-12.2,-6.8,5.0),(-9.4,-8.4,3.7),(-3,-8.0,3.6),(3,-7.9,3.6),(7.4,-7.4,4.2),(8.3,-5.6,6.2),(8,-1.5,6.9)]),
 brake=(.33,[(-2.6,6.6,7.9),(-2.6,5.4,5.8),(-2.4,2.2,3.8),(-1,-1.2,3.7),(4,.2,3.6),(8.6,1.6,3.6),(13.4,.4,4.6),(15.6,.6,7.6),(15.0,1.8,10.8),(12.65,2,11.0)]))
LOOSE=dict(  # before wiring: encoder lies free, one end of mains and of motor power hangs free
 enc=[(-6.5,-19,.6),(-2,-21.4,.45),(3,-18.6,.45),(8,-20.8,.45),(12.5,-18.6,.6)],
 mains=CAB['mains'][1][:4]+[(-9.6,-6.6,4.2),(-12.6,-9.4,4.2),(-15.2,-11.6,4.3)],
 power=[(-11.0,-13.1,4.3),(-10.4,-10.6,4.3),(-8.6,-8.0,4.2)]+CAB['power'][1][3:])
HAND=dict(enc=[(-13.5+3.6,-13,9.2),(-8.2,-13.6,6.2),(-5,-12.6,3.8),(0,-9.6,3.6),(4,-8.2,3.6),(7.4,-7.4,4.2),(8.3,-5.6,6.2),(8,-1.5,6.9)],
          mainsX=CAB['mains'][1][:5]+[(-9.8,-8.6,6.0),(-12.0,-8.4,7.8),(-13.4,-6.0,8.8),(-13.5,-3.35,9.0)])
SIZE=dict(comms=(1.4,1.2),sto=(2.4,1.0),mains=(3.2,1.4),power=(3.2,1.4),enc=(2.2,1.3))
TMP=[]; CO={}; PLG=[]
def tube_tmp(p): o=tube(p,.1,'cable','tmp'); TMP.append(o); o.hide_render=True; o.hide_viewport=False; return o
def plug(k,p,d):       # connector body on the end of a cable, d = direction it points
    w,h=SIZE.get(k,(1.8,1.3)); q=Vector(d).normalized(); r=q.to_track_quat('-Y','Z')
    m='green' if k in('mains',) else 'black' if k!='comms' else 'plastic'
    def bx(off,s,mm,b=.08):
        o=box((0,0,0),s,mm,'plug',b); o.rotation_mode='QUATERNION'; o.rotation_quaternion=r; o.location=Vector(p)+r@Vector(off); TMP.append(o); return o
    PLG.append((k,bx((0,-.2,0),(w,1.8,h),m),(w/2,.9,h/2))); bx((0,.95,0),(w*.55,.7,h*.62),'dark')
    if k in('mains','power'):
        for i in(-1,0,1): bx((i*w*.29,-.75,h/2),(.34,.34,.08),'steel',0)
    if k in('enc','sto'):
        for i in(-1,1): bx((i*w*.44,-.3,0),(.22,1.9,.3),'steel',.03)
def wires(k,p0,d,r):   # last bit of the jacket is stripped: three cores into the plug
    pass
EXC=('plug','gland','sleeve','marker','tie','sock','hex','socket','beltmark','piece','thread','text','clip','cab_','lead','fill','arm','crosshead','screen','lcd','bolt','wall')
def solids():
    bpy.context.view_layer.update(); V=[];P=[];N=[]
    for o in COL.objects:
        if o.type!='MESH' or o.name.startswith(EXC): continue
        b=len(V); mw=o.matrix_world; V+=[mw@v.co for v in o.data.vertices]
        for p in o.data.polygons: P.append([b+i for i in p.vertices]); N.append(o.name)
    return BVHTree.FromPolygons(V,P),N
def resample(pts,step=.4):
    v=[Vector(p) for p in pts]; L=[0]
    for a,b in zip(v,v[1:]): L.append(L[-1]+(b-a).length)
    n=max(8,int(L[-1]/step)); out=[];j=0
    for i in range(n+1):
        t=L[-1]*i/n
        while j<len(L)-2 and L[j+1]<t: j+=1
        out.append(v[j].lerp(v[j+1],(t-L[j])/max(1e-9,L[j+1]-L[j])))
    return out
def relax(C,obst,it=130):       # C: {name:(radius,points)}; keeps cables out of solids and out of each other
    bvh,N=SOL; K=list(C); X={k:resample(C[k][1]) for k in K}; O={k:[p.copy() for p in X[k]] for k in K}; H=[Vector(h) for h in HOLES]
    fix={k:[i<3 or i>len(X[k])-4 or any((p-h).length<1.5 for h in H) for i,p in enumerate(O[k])] for k in K}
    def hard(k,p):
        rr=C[k][0]+.05; q=bvh.find_nearest(p,rr+3)
        if q[0] is None: return p
        loc,n,_,d=q; inside=(p-loc).dot(n)<0
        if inside and d<1.6: return loc+n*rr
        return loc+(p-loc)*(rr/d) if (not inside and 1e-6<d<rr) else p
    for t in range(it):
        last=t>it-25; A=[(k,i,X[k][i]) for k in K for i in range(len(X[k]))]; kd=KDTree(len(A)+len(obst))
        for m,(k,i,p) in enumerate(A): kd.insert(p,m)
        for m,(p,rr,_) in enumerate(obst): kd.insert(p,len(A)+m)
        kd.balance()
        for k in K:
            x=X[k]; rr=C[k][0]
            for i in range(len(x)):
                if fix[k][i]: continue
                p=x[i]; w=.06 if last else .3
                p=p+((x[i-1]+x[i+1])/2-p)*w+(O[k][i]-p)*(0 if last else .03)
                for co,m,d in kd.find_range(p,rr+.62):
                    if m<len(A):
                        k2,i2,_=A[m]
                        if k2==k: continue
                        r2=C[k2][0]; sh=.5 if not fix[k2][i2] else 1
                    else: _,r2,_=obst[m-len(A)]; sh=1
                    g=rr+r2+.05-d
                    if g>0 and d>1e-6: p=p+(p-co)/d*g*sh
                x[i]=hard(k,p)
    return X
def audit(X,C,obst,tag):         # reports every place where a cable is still inside something
    bvh,N=SOL; H=[Vector(h) for h in HOLES]; bad=0
    for k,x in X.items():
        worst={}; rr=C[k][0]
        for i,p in enumerate(x):
            if min((p-x[0]).length,(p-x[-1]).length)<1.5 or any((p-h).length<1.6 for h in H): continue
            q=bvh.find_nearest(p,rr+2)
            if q[0] is not None:
                d=q[3]*(-1 if (p-q[0]).dot(q[1])<0 else 1)
                if rr-d>.06: worst[N[q[2]]]=max(worst.get(N[q[2]],0),round(rr-d,2))
            for k2,x2 in X.items():
                if k2>k:
                    for p2 in x2:
                        if min((p2-x2[0]).length,(p2-x2[-1]).length)<1.5: continue
                        g=rr+C[k2][0]-(p-p2).length
                        if g>.1: worst['cable '+k2]=max(worst.get('cable '+k2,0),round(g,2))
        if worst: bad+=1; print('CLASH',tag,k,worst)
    print('AUDIT',tag,len(X),'cables,',bad,'with a clash',flush=True); return bad
def poly(pts,rr,m,name):
    cu=bpy.data.curves.new(name,'CURVE'); cu.dimensions='3D'; cu.bevel_depth=rr; cu.bevel_resolution=1 if LOW else 4; cu.use_fill_caps=True; pts=[p for i,p in enumerate(pts) if i%2==0 or i==len(pts)-1] if LOW and len(pts)>8 else pts; sp=cu.splines.new('POLY'); sp.points.add(len(pts)-1)
    for q,p in zip(sp.points,pts): q.co=(*p,1)
    sp.use_smooth=True; o=bpy.data.objects.new(name,cu); COL.objects.link(o); cu.materials.append(M[m]); return o
SOL=solids(); LD={f'{n}{i}':(rr,p) for i,(n,rr,m,p) in enumerate(LEADS)}; LX=relax(LD,[],110); audit(LX,LD,[],'leads'); OBST=[]
for (k,x),(n,rr,m,_) in zip(LX.items(),LEADS):
    poly(x,rr,m,'lead'); OBST+=[(p,rr,k) for p in x]
    if n in('up','dn','earth'):      # crimped end and a yellow number tag on every small wire
        def ring(a,b,rad,mm):
            L=0; q=[]
            for u,w in zip(x,x[1:]):
                l=(w-u).length
                if L+l>=a and L<=b: q+=[u.lerp(w,max(0,(a-L)/l)),u.lerp(w,min(1,(b-L)/l))]
                L+=l
            if len(q)>1: poly(q,rad,mm,'sleeve')
        ring(0,.5,rr+.05,{'wirer':'red','earth':'yellow','blue':'relayb'}.get(m,'orange' if m!='wirek' else 'ink')); ring(.72,1.12,rr+.055,'tag'); ring(.89,.95,rr+.06,'ink')
    if m=='earth': poly([p+Vector((0,-rr*.55,rr*.3)) for p in x],rr*.62,'yellow','lead')
PTS={}
def cables(over={},hide=()):
    global TMP
    for o in TMP: bpy.data.objects.remove(o,do_unlink=True)
    TMP=[]; CO.clear(); PLG.clear()
    C={k:(r,[Vector(q) for q in sample(tube_tmp(over.get(k,p)))]) for k,(r,p) in CAB.items()}; X=relax(C,OBST); audit(X,C,OBST,'six'); PTS.clear(); PTS.update(X)
    for k,(r,p) in CAB.items():
        p=over.get(k,p); c=poly(X[k],r,'cable','cab_'+k); TMP.append(c); CO[k]=c
        ends=[(p[0],Vector(p[0])-Vector(p[1])),(p[-1],Vector(p[-1])-Vector(p[-2]))]
        full=p is CAB[k][1]
        if k in('mains','sto','comms'): 
            e=ends[1]; plug(k,Vector(e[0])+Vector((0,1.0,0)) if full else e[0],(0,1,0) if full else e[1])
            if k=='comms': pass
        elif k in('power','enc'):
            a,b=ends; plug(k,Vector(a[0])+Vector((0,1.0,0)) if a[0][1]==CAB[k][1][0][1] else a[0],(0,1,0) if a[0]==CAB[k][1][0] else a[1])
            plug('m'+k,Vector(b[0])+(Vector((.2,0,0)) if k=='power' else Vector((0,-.9,0))),(-1,0,0) if k=='power' else (0,1,0))
        else: plug('m'+k,Vector(ends[1][0])+Vector((.2,0,0)),(-1,0,0))
        for e,(x,q) in enumerate(ends):    # strain relief sleeve
            q=q.normalized(); s=cyl(Vector(x)-q*.9,r*1.35,1.1,'black',seg=24); s.rotation_mode='QUATERNION'; s.rotation_quaternion=q.to_track_quat('Z','Y'); TMP.append(s)
        pts=X[k]; L=len(pts)
        for f in(.12,.88) if full else ():  # printed marker sleeves
            i=int(L*f); q=(pts[min(L-1,i+1)]-pts[i-1]).normalized(); s=cyl(pts[i],r*1.12,1.0,'white',seg=24,b=0); s.rotation_mode='QUATERNION'; s.rotation_quaternion=q.to_track_quat('Z','Y'); TMP.append(s)
def auditplugs():      # no cable may run through another cable's plug, no plug through another plug
    bpy.context.view_layer.update(); bad=0; own=lambda k:k[1:] if k[1:] in CAB and k not in CAB else k
    def gap(o,h,p): q=o.matrix_world.inverted()@p; return Vector([max(0,abs(q[i])-h[i]) for i in range(3)]).length
    for k,o,h in PLG:
        for k2,x in PTS.items():
            if k2!=own(k):
                g=CAB[k2][0]-min(gap(o,h,p) for p in x)
                if g>.05: bad+=1; print('CLASH plug',k,'cable',k2,round(g,2))
        for k2,o2,h2 in PLG:
            if o2 is not o:
                c=[o2.matrix_world@Vector((a*h2[0],b*h2[1],c_*h2[2])) for a in(-1,0,1) for b in(-1,0,1) for c_ in(-1,0,1)]
                if min(gap(o,h,p) for p in c)<=0: bad+=1; print('CLASH plug',k,'plug',k2)
    for x in OBST: pass
    print('AUDIT plugs',len(PLG),'plugs,',bad,'clashes',flush=True)
def contact(red):     # everything that should be plugged in or screwed on must really touch something
    bpy.context.view_layer.update(); V=[];P=[]; dg=bpy.context.evaluated_depsgraph_get()
    for o in COL.objects:
        if o.name.startswith(('plug','sleeve','marker','tie','cab_','lead','tmp','piece','text','cyl.strain')) or o in TMP or o.type not in('MESH','CURVE'): continue
        me=o.evaluated_get(dg).to_mesh(); b=len(V); V+=[o.matrix_world@v.co for v in me.vertices]; P+=[[b+i for i in p.vertices] for p in me.polygons]
    T=BVHTree.FromPolygons(V,P); bad=n=0
    free=[Vector(PTS[k][i]) for k,i in red]
    for k,o,h in PLG:
        if min([(o.location-f).length for f in free]+[99])<2.5: continue               # this end hangs free on purpose
        ax=o.matrix_world.to_3x3()@Vector((0,-1,0)); tip=o.matrix_world@Vector((0,-.9,0)); n+=1      # middle of the connector's front
        g=T.ray_cast(tip-ax*.7,ax,6)[3]; g=9 if g is None else g-.7
        if g>.12: bad+=1; print('LOOSE plug',k,'gap',round(g,2))
    for name,x,rr in [(k,LX[k],LD[k][0]) for k in LX]+[(k,PTS[k],CAB[k][0]) for k in PTS]:
        for e in(0,-1):
            if any((x[e]-f).length<.01 for f in free) or x[e].y>35: continue
            p=x[e]; n+=1
            if (18.9<p.z<22.6 or 3.6<p.z<7) and p.y>10.4: continue                      # inside a cable duct
            if name in PTS and any((o.location-p).length<1.6 for _,o,_ in PLG): continue  # has a plug, checked above
            h=T.find_nearest(p); d=h[3]
            if d>rr+.05 and not((p-h[0]).dot(h[1])<0 and d<.7): bad+=1; print('LOOSE end',name,e,round(d,2))
    print('AUDIT contact',n,'plugs and ends,',bad,'touch nothing',flush=True)
FREE=dict(s1=[('enc',0),('enc',-1),('mains',-1),('power',0)],s4=[('enc',0),('enc',-1),('mains',-1),('power',0)],s5=[('enc',0),('mains',-1),('power',0)],s6=[('power',0)],s7=[])
def ties():          # tie mounts on the floor, each strap drawn round the cables that really pass there
    for x0 in(-4.6,1.6,11.0):
        q=[]
        for k,x in PTS.items():
            for a,b in zip(x,x[1:]):
                if (a.x-x0)*(b.x-x0)<=0 and a.z<5.6 and -10.5<a.y<-3.5: q.append((a.y,a.z,CAB[k][0])); break
        if not q: continue
        y0=min(y-rr for y,z,rr in q)-.12; y1=max(y+rr for y,z,rr in q)+.12; z1=max(z+rr for y,z,rr in q)+.1; m=(y0+y1)/2
        TMP.append(box((x0,m,3.27),(1.5,y1-y0+.9,.14),'white','tie',.03)); TMP.append(tube([(x0,y0,3.3),(x0,y0-.02,(3.3+z1)/2),(x0,y0+.35,z1),(x0,y1-.35,z1),(x0,y1+.02,(3.3+z1)/2),(x0,y1,3.3)],.09,'white','tie')); TMP.append(box((x0,y0-.1,3.9),(.42,.34,.42),'white','tie',.05))
COLR=dict(mains='#FFD23F',power='#FF9F1C',enc='#5EE6C1',brake='#8DB9FF',sto='#BDEB4B',comms='#DDA8FF',red='#FF4B55')
def lin(h): return tuple(((int(h[i:i+2],16)/255)/12.92 if int(h[i:i+2],16)<11 else ((int(h[i:i+2],16)/255+.055)/1.055)**2.4) for i in(1,3,5))
LIT={k:mat('lit_'+k,lin(v),.6,0,.95) for k,v in COLR.items()}

CL=[None]
def machine(z=Z0,broken=0,on=False,at=10**6):
    XH.location=(0,DY,z); turn=-(Z0-z)/1.15*math.tau
    if CL[0]: bpy.data.objects.remove(CL[0],do_unlink=True)
    CL[0]=tube([(a,b+DY,c_+z) for a,b,c_ in CLX]+[(-19.4,5.6+DY,z-5.5),(-20.0,7.8+DY,(z-5.5+30)/2),(-19.2,9.2+DY,30.2),(-18.6,9.4+DY,27.4)],.2,'cable','lead')
    for e in SCR: e.rotation_euler=(0,0,turn)
    s=turn*2.68
    for e,r in PUL: e.rotation_euler=(0,0,s/(r+.08))
    for i,m in enumerate(MARK):
        u=((-s/BL if False else s/BL)+i/6)%1; k=int(u*len(BP)); a=BP[k]; b=BP[(k+1)%len(BP)]; an=math.atan2(b[1]-a[1],b[0]-a[0])
        m.location=(a[0]+.22*math.sin(an),a[1]-.22*math.cos(an),22.6); m.rotation_euler=(0,0,an)
    if broken and not FD: FD.extend(json.load(open(FALL)))
    fr=FD[min(len(FD)-1,at)] if broken else None
    for i,(o,c) in enumerate(PIECE+CRUMB):
        o.rotation_mode='QUATERNION'; o.location,o.rotation_quaternion=(fr[i][:3],fr[i][3:]) if fr else (ORG+c,(1,0,0,0))
        if i>=len(PIECE): o.hide_render=not fr
    for o in(CHG,PL,PCL): o.data.materials[0]=M['led' if on else 'ledoff']
_cables=cables
def cables(*a,**k): _cables(*a,**k); ties(); auditplugs()
def setmat(lit,red=None):
    for k,c in CO.items(): c.data.materials[0]=LIT['red'] if k==red else LIT[k] if k in lit else M['cable']
# ---------- light and camera
w=bpy.data.worlds.new('w'); S.world=w; w.use_nodes=True; bg=next(n for n in w.node_tree.nodes if n.type=='BACKGROUND'); bg.inputs[0].default_value=(.75,.82,.9,1); bg.inputs[1].default_value=.35
def area(loc,to,size,p,c=(1,1,1)):
    l=bpy.data.lights.new('a','AREA'); l.size=size; l.energy=p; l.color=c; o=bpy.data.objects.new('a',l); COL.objects.link(o); o.location=loc; o.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
area((-70,-90,110),(0,0,25),60,170000,(1,.95,.88)); area((90,-70,60),(0,0,30),70,60000,(.85,.92,1)); area((0,-60,20),(0,0,12),40,16000)
cam=bpy.data.cameras.new('c'); CAM=bpy.data.objects.new('c',cam); COL.objects.link(CAM); S.camera=CAM; cam.sensor_fit='VERTICAL'; cam.angle_y=math.radians(37); cam.clip_end=1000; cam.clip_start=1
VIEW=dict(start=((16,-126,60),(10.6,0,27.2)),full=((16,-124,60),(10.6,0,29.6)),close=((4,-81,27),(-1.5,-1,14.6)))
def view(n):
    a,b=VIEW[n] if isinstance(n,str) else n; CAM.location=a; CAM.rotation_euler=(Vector(b)-Vector(a)).to_track_quat('-Z','Y').to_euler()
S.render.engine='CYCLES'; S.cycles.use_adaptive_sampling=True; S.cycles.adaptive_threshold=.02; S.cycles.samples=SPP; S.cycles.use_denoising=True; S.cycles.denoiser='OPENIMAGEDENOISE'; S.cycles.denoising_use_gpu=True; S.cycles.max_bounces=6
try:
    p=bpy.context.preferences.addons['cycles'].preferences
    for t in('OPTIX','CUDA'):
        try: p.compute_device_type=t; p.get_devices(); break
        except TypeError: pass
    for d in p.devices: d.use=d.type!='CPU'
    S.cycles.device='GPU'; print('DEV',[d.name for d in p.devices if d.use])
except Exception as e: print('CPU',e)
S.render.threads_mode='FIXED'; S.render.threads=4; S.render.use_persistent_data=True
S.render.resolution_x=W; S.render.resolution_y=int(W*740/640); S.view_settings.view_transform='Standard'; S.view_settings.exposure=-.55
S.render.image_settings.file_format='PNG'
def proj(p): q=world_to_camera_view(S,CAM,Vector(p)); return [round(q.x*640,1),round((1-q.y)*740,1)]
def info(lit):
    bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); o=CAM.matrix_world.translation; d={'cables':{},'ports':{}}
    for k,c in CO.items():
        P=PTS[k]; row=[]
        for p in P:
            v=p-o; h,loc,_,_,ob,_=S.ray_cast(dg,o,v.normalized(),distance=v.length-1.3); row.append(proj(p)+[1 if h and not(ob and ob.name.startswith('cab_'+k)) else 0])
        d['cables'][k]=row
    for k,z in PORT.items(): d['ports'][k]=proj((-13.5,-2.2,z))
    d['ports']['menc']=proj((MX,MY-3.5,6.9)); d['ports']['mpower']=proj((MX+4,MY,15.4))
    mw=PE.matrix_world; d['screen']=[proj(mw@Vector((x,-1.462,z))) for x,z in((-8,5),(8,5),(8,-5),(-8,-5))]
    return d
CFG=dict(hero=('full',{},['power','brake'],{}), s1=('start',LOOSE,[],{}), s2=('close',LOOSE,['brake'],{}), s3=('close',LOOSE,['brake','sto','comms'],{}),
 s4=('close',dict(LOOSE,enc=[(-4.5,-17,10),(-3.4,-18.4,6),(-1,-19.6,1.6),(4,-20,.5),(9,-19,.5),(13,-18.4,.7)]),['enc'],{}),
 s5=('close',dict(LOOSE,enc=HAND['enc']),['enc'],{}), s6=('close',dict(mains=HAND['mainsX'],power=LOOSE['power']),['mains'],{'red':'mains'}),
 s7=('full',{},[],{}), s8=('full',{},[],{'m':dict(z=46.75,broken=1,on=True)}))
bpy.context.view_layer.update()
if SHOTS==['glb']:
    cables(); machine(); 
    for o in list(COL.objects):
        if o.name.split('.')[0] in('bench','wall','a','c'): bpy.data.objects.remove(o)
    bpy.ops.export_scene.gltf(filepath=OUT+'/press.glb',export_apply=True); dg=bpy.context.evaluated_depsgraph_get(); print('TRIS',sum(len(o.evaluated_get(dg).to_mesh().loop_triangles) for o in COL.objects if o.type in('MESH','CURVE')))
elif SHOTS[0].startswith('anim'):
    rg,_,st=SHOTS[0][4:].partition('x'); a,b=map(int,rg.split('-')); st=int(st or 1); cables(); setmat([])      # 30 frames a second; u counts twelfths of a second
    for n in range(a,b,st):      # timing and load curve: run.py
        fn=f'{OUT}/a{n:03d}.png'
        if os.path.exists(fn): continue
        f=n*.4; br=run.broken(f); z=Z0-(Z0-ZC)*run.approach(f)-.1*run.squash(f)
        machine(z-.6*br,br,f>3,max(0,round((f-run.PEAK_U)/.4))); q=min(1,max(0,(f-10)/34)); q=q*q*q*(q*(6*q-15)+10); view(tuple(tuple(Vector(u).lerp(Vector(v),q)) for u,v in zip(VIEW['full'],((16,-119,59),(11.4,0,30.6)))))
        show(f'a{n:03d}'); S.render.filepath=fn; bpy.ops.render.render(write_still=True)
elif SHOTS==['fall']: simulate()
elif SHOTS==['lens']: exec(compile(open(os.path.join(HERE,'lens.py'),encoding='utf-8').read(),'lens.py','exec'))
elif SHOTS==['film']: exec(compile(open(os.path.join(HERE,'film.py'),encoding='utf-8').read(),'film.py','exec'))      # the demo video, see film_plan.py
elif SHOTS==['check']:
    B=0
    for n in('s7','s1','s4','s5','s6'): print('---',n); cables(CFG[n][1]); contact(FREE[n])
else:
    for n in SHOTS:
        v,ov,lit,x=CFG[n]; cables(ov); setmat(lit,x.get('red')); machine(**x.get('m',{})); show(n); view(v); json.dump(info(lit),open(f'{OUT}/{n}.json','w'))
        S.render.filepath=f'{OUT}/{n}.png'; bpy.ops.render.render(write_still=True); print('DONE',n,flush=True)
