# Runs inside press.py: blender -b -P press.py -- <outdir> lens
# Makes the version of the machine that runs in the Lens: the render's light is baked into pictures (small moving
# parts and the falling pieces: into vertex colours), moving parts are separate, and cable paths, plug places and the falling pieces go into a data file.
import base64, numpy as np
from collections import defaultdict
L3=lambda p:[round(p[0],3),round(p[2],3),round(-p[1],3)]       # Blender (Z up) to Lens Studio (Y up), centimetres
LIFT=.022                                                      # darkest tone; the display shows black as see-through
D3={}
# ---------- cable paths for every arrangement
N=64
def even(pts,n=N):
    v=[Vector(p) for p in pts]; S_=[0]
    for a,b in zip(v,v[1:]): S_.append(S_[-1]+(b-a).length)
    out=[];j=0
    for i in range(n):
        t=S_[-1]*i/(n-1)
        while j<len(v)-2 and S_[j+1]<t: j+=1
        out.append(v[j].lerp(v[j+1],(t-S_[j])/max(1e-9,S_[j+1]-S_[j])))
    return out
encM=[(-6.6,-14.6,4.2),(-6.2,-12.2,3.9),(-4.4,-10.2,3.7),(0,-9.0,3.6),(4,-8.2,3.6)]+CAB['enc'][1][5:]
encD=CAB['enc'][1][:5]+[(5.6,-10.8,3.8),(7.4,-13.0,4.0),(7.8,-14.8,4.2)]
def deep(tag):        # every cable against every part that is really there, small parts too
    bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); V=[];P=[];N=[]
    for o in COL.objects:
        if o in TMP or o.type not in('MESH','CURVE') or o.name.startswith(('tmp','cab_','plug','tie','bench','wall','piece','crumb')): continue
        me=o.evaluated_get(dg).to_mesh(); b=len(V); V+=[o.matrix_world@v.co for v in me.vertices]; P+=[[b+i for i in p.vertices] for p in me.polygons]; N+=[o.name]*len(me.polygons)
    T=BVHTree.FromPolygons(V,P)
    for k in CAB:
        w={}; x=even(PTS[k],200); r=CAB[k][0]
        for p in x:
            if min((p-x[0]).length,(p-x[-1]).length)<1.8: continue
            q=T.find_nearest(p,r)
            if q[0] is not None and r-q[3]>.08: w.setdefault(N[q[2]],[]).append((round(r-q[3],2),tuple(round(v,1) for v in p)))
        print('DEEP',tag,k,{n:max(v) for n,v in w.items()} or 'clear',flush=True)
PATH={k:{} for k in CAB}
for tag,ov in(('d',dict(LOOSE,enc=encD)),('m',dict(LOOSE,enc=encM)),('loose',LOOSE),('full',{})):
    cables(ov); deep(tag)
    for k in CAB:
        if tag=='full' or (k=='enc') or (tag=='loose' and k in LOOSE): PATH[k][tag]=[L3(p) for p in even(PTS[k])]
full={k:[Vector(p) for p in even(PTS[k],160)] for k in CAB}; REACH={}
for k in CAB:       # touch size along the cable: wide, but never into the neighbour
    REACH[k]=[round(max(.35,min(1.3,min((p-q).length for j in CAB if j!=k for q in full[j])*.5)),2) for p in even(PTS[k])]
D3['cables']={k:dict(r=CAB[k][0],paths=PATH[k],reach=REACH[k]) for k in CAB}
pl={}
for k in('mains','sto','comms','power','enc'): e=CAB[k][1][0 if k in('power','enc') else -1]; pl[k]=(Vector(e)+Vector((0,1,0)),(0,1,0))
for k in('power','brake'): pl['m'+k]=(Vector(CAB[k][1][-1])+Vector((.2,0,0)),(-1,0,0))
pl['menc']=(Vector(CAB['enc'][1][-1])+Vector((0,-.9,0)),(0,1,0))
D3['plugs']={k:dict(at=L3(p),dir=L3(d)) for k,(p,d) in pl.items()}
D3['ports']={**{k:L3((-13.5,-2.2,z)) for k,z in PORT.items()},'mpower':L3((MX+4,MY,15.4)),'mbrake':L3((MX+4,MY,11.0)),'menc':L3((MX,MY-3.5,6.9))}
if os.environ.get('PATHS_ONLY'): json.dump(D3,open(OUT+'/paths.json','w')); print('PATHS OK',flush=True); sys.stdout.flush(); os._exit(0)
for o in TMP[:]:                                                 # cables and plugs are drawn by the Lens; ties stay
    if not o.name.startswith('tie'): bpy.data.objects.remove(o,do_unlink=True)
machine()
bpy.context.view_layer.update()
mw=PE.matrix_world
D3['screen']=[L3(mw@Vector((x,-1.50,z))) for x,z in((-8,-5),(8,-5),(8,5),(-8,5))]
D3['belt']=[L3((x,y,22.6)) for x,y in BP[::4]]; D3['beltLen']=round(BL,3)
D3['pulleys']=[dict(at=L3(e.location),r=r) for e,r in PUL]; D3['screws']=[L3(e.location) for e in SCR]; D3['clx']=[[a,b+DY,c] for a,b,c in CLX]; D3['dy']=DY; D3['z0']=Z0; D3['zc']=ZC
# ---------- a real workbench to stand on
for o in list(COL.objects):
    if o.name.split('.')[0]=='bench': bpy.data.objects.remove(o,do_unlink=True)
M['bench']=mat('bench2',(.36,.25,.155),.6,bump=.42,scale=1.2)
BN=[box((9,2,-1.6),(118,64,3.2),'bench','bench',.3)]
for x in(-44,62):
    for y in(-24,28): BN.append(box((x,y,-45.6),(5,5,84.8),'dark','bench',.3))
    BN.append(box((x,2,-9),(4,48,6),'dark','bench',.2)); BN.append(box((x,2,-74),(4,48,4),'dark','bench',.2))
BN.append(box((9,28,-9),(102,4,6),'dark','bench',.2)); BN.append(box((9,2,-73),(104,50,2.4),'bench','bench',.2))
# ---------- groups
dg=bpy.context.evaluated_depsgraph_get()
def under(o,e):
    while o:
        if o is e: return True
        o=o.parent
    return False
# pictures that hold the light, and the parts drawn with each
ATLAS={'a':['frame','frame~','screw0','screw1'],'b':['case'],'c':['body'],'d':['bench'],'e':['xh','xh~','sample','console']}; TEXP=int(os.environ.get('LIGHT_PX','2048')); TEXS=int(os.environ.get('LIGHT_SPP','512'))
TEXG={g for v in ATLAS.values() for g in v}
STICK=('text','logo','picture','warn')
FR=set(FRAME); groups=defaultdict(list); org={}
for o in COL.objects:
    n=o.name.split('.')[0]
    if o.type not in('MESH','CURVE','FONT') or n in('wall','screen','t','tmp') or o.hide_viewport: continue
    g=None
    if o.type=='MESH' and o.data.materials and o.data.materials[0].name.startswith('pic'): continue     # the Lens draws the brand picture itself
    if o in(CHG,PL,PCL): g='leds'
    elif o is CL[0]: continue
    elif o in MARK: g='mark' if o is MARK[0] else None
    elif n=='bench': g='bench'
    elif any(o is p for p,_ in PIECE): i=[p for p,_ in PIECE].index(o); g=f'p{i:03d}'; org[g]=o.location.copy()
    elif any(o is p for p,_ in CRUMB): i=[p for p,_ in CRUMB].index(o); g=f'c{i:03d}' if i<40 else None; org[g]=o.location.copy()
    elif under(o,XH): g='xh'; org[g]=XH.location.copy()
    elif any(under(o,e) for e in SCR): i=[under(o,e) for e in SCR].index(True); g=f'screw{i}'; org[g]=SCR[i].location.copy()
    elif any(under(o,e) for e,_ in PUL): i=[under(o,e) for e,_ in PUL].index(True); g=f'pulley{i}'; org[g]=PUL[i][0].location.copy()
    elif under(o,PC): g='console'
    elif o in FR: g='frame'
    else: g='body' if n in('lead','sleeve','fill','duct','terminal','terminals','text') else 'case'
    if g in('xh','frame') and n in STICK: g+='~'                   # stickers: own object while baking, so they leave no shadow under themselves
    if g: groups[g].append(o)
org['xh~']=XH.location.copy()
if MARK: org['mark']=MARK[0].location.copy()
smp=cyl((0,4+DY,CZ),2.5,H,'concrete','Z','sample',32,0); groups['sample']=[smp]
def split_long(bm,lim):
    for _ in range(7):
        e=[x for x in bm.edges if x.calc_length()>lim]
        if not e or len(bm.faces)>30000: return
        bmesh.ops.subdivide_edges(bm,edges=e,cuts=1,use_grid_fill=True)
        bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>4])
GO={}
bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get()
for g,obs in groups.items():
    J=bmesh.new(); mats=[]; o0=org.get(g,Vector((0,0,0)))
    for o in obs:
        me=bpy.data.meshes.new_from_object(o.evaluated_get(dg),depsgraph=dg); bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.transform(bm,matrix=Matrix.Translation(-o0)@o.matrix_world,verts=bm.verts)
        n=o.name.split('.')[0]
        if g not in TEXG and n not in('text','lead','sleeve','fill','thread','piece','crumb') and max(o.dimensions)>3: split_long(bm,(4 if max(o.dimensions)>100 else 12) if g=='bench' else 2.4)
        idx=[]
        for m in me.materials:
            if m not in mats: mats.append(m)
            idx.append(mats.index(m))
        for f in bm.faces: f.material_index=idx[min(f.material_index,len(idx)-1)] if idx else 0
        t=bpy.data.meshes.new('t'); bm.to_mesh(t); bm.free(); J.from_mesh(t); bpy.data.meshes.remove(t)
    bmesh.ops.triangulate(J,faces=J.faces[:]); me=bpy.data.meshes.new(g); J.to_mesh(me); J.free()
    for m in mats: me.materials.append(m)
    GO[g]=(me,o0)
for o in list(COL.objects):
    if o.type in('MESH','CURVE','FONT') and o.name.split('.')[0]!='wall': bpy.data.objects.remove(o,do_unlink=True)
for g,(me,o0) in list(GO.items()): o=bpy.data.objects.new('L_'+g,me); COL.objects.link(o); o.location=o0; GO[g]=o
tris={g:len(o.data.polygons) for g,o in GO.items()}; print('TRIS',{g:n for g,n in tris.items() if g[0] not in 'pc' or not g[1:].isdigit()},'total',sum(tris.values()),flush=True)
# ---------- bake the light into the corners, then average corners that share a vertex and a normal
view('full'); S.cycles.samples=64; S.cycles.use_denoising=False; S.render.bake.target='VERTEX_COLORS'; S.render.bake.view_from='ACTIVE_CAMERA'
PCS=[o for g,o in GO.items() if g[0] in 'pc' and g[1:].isdigit()]; K=2**-.55
def bake(obs):
    for o in obs:
        a=o.data.color_attributes.new('Col','FLOAT_COLOR','CORNER'); o.data.color_attributes.active_color=a; o.data.color_attributes.render_color_index=0
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active=obs[0]; bpy.ops.object.bake(type='COMBINED',target='VERTEX_COLORS')
GO['sample'].hide_render=False
for o in PCS: o.hide_render=True
ST=[GO['xh~'],GO['frame~']]                                        # the crosshead moves, so its shadow must not stay on the screws and columns
def only(*hide):
    for o in [GO['xh'],*ST]: o.hide_render=o in hide
only(GO['xh'],*ST); bake([o for g,o in GO.items() if o not in PCS and g not in TEXG])
# ---------- the big parts: unwrap, then bake the light into pictures
def pick(obs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active=obs[0]
def unwrap(obs):
    back={}
    for o in obs:
        me=o.data
        for l in list(me.uv_layers): me.uv_layers.remove(l)         # one map with one name, or joining loses it
        me.uv_layers.new(name='UV'); m=len(me.polygons); nr=np.empty(m*3,'f'); me.polygons.foreach_get('normal',nr); c=np.empty(m*3,'f'); me.polygons.foreach_get('center',c)
        to=np.array(CAM.location-o.location)-c.reshape(-1,3); back[o]=(nr.reshape(-1,3)*to).sum(1)<-.05*np.linalg.norm(to,axis=1)     # these parts are not turned or scaled
    pick(obs); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_mode(type='FACE')
    for turn in(0,1):                       # faces turned away from the viewer get a tenth of the pixels
        bpy.ops.object.mode_set(mode='OBJECT')
        for o in obs: o.data.polygons.foreach_set('select',back[o] if turn else ~back[o]); o.data.update()
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.uv.smart_project(angle_limit=math.radians(50),island_margin=0,area_weight=0,correct_aspect=False,scale_to_bounds=False)
    bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode='OBJECT')
    for o in obs:
        me=o.data; n=len(me.loops); u=np.empty(n*2,'f'); me.uv_layers.active.data.foreach_get('uv',u); lt=np.empty(len(me.polygons),'i'); me.polygons.foreach_get('loop_total',lt)
        u=u.reshape(-1,2); u[np.repeat(back[o],lt)]*=.32; me.uv_layers.active.data.foreach_set('uv',u.ravel())
    pick(obs); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.pack_islands(rotate=True,rotate_method='CARDINAL',scale=True,margin_method='FRACTION',margin=4/TEXP,shape_method='AABB'); bpy.ops.object.mode_set(mode='OBJECT')
def paint(obs,im):
    for m in {m for o in obs for m in o.data.materials}:
        t=m.node_tree.nodes; k=t.get('LIGHT') or t.new('ShaderNodeTexImage'); k.name='LIGHT'; k.image=im
        for x in t: x.select=False
        k.select=True; t.active=k
    pick(obs); bpy.ops.object.bake(type='COMBINED',target='IMAGE_TEXTURES',use_clear=False,margin=2,margin_type='EXTEND')
S.cycles.samples=TEXS; S.cycles.use_adaptive_sampling=True; S.cycles.adaptive_threshold=.01
for k,gs in ATLAS.items():
    obs=[GO[g] for g in gs]; unwrap(obs); print('UNWRAPPED',k,flush=True)
    im=bpy.data.images.new('light-'+k,TEXP,TEXP,float_buffer=True,is_data=True)
    rest=[GO[g] for g in gs if '~' not in g and g!='xh']; scr=[o for o in rest if o.name.startswith('L_screw')]; only(GO['xh'],*ST); paint([o for o in rest if o not in scr],im)
    if scr: GO['frame'].hide_render=True; paint(scr,im); GO['frame'].hide_render=False      # the thread slides, so what the beam covers must be lit too
    if 'xh' in gs: only(*ST); paint([GO['xh']],im)
    st=[GO[g] for g in gs if '~' in g]
    if st: only(); paint(st,im)
    px=np.empty(TEXP*TEXP*4,'f'); im.pixels.foreach_get(px); np.save(OUT+f'/light-{k}.npy',px.reshape(TEXP,TEXP,4)[::-1,:,:3].astype('f2')); print('PAINTED',k,flush=True)
only(); S.cycles.samples=64; S.cycles.use_adaptive_sampling=False
GO['sample'].hide_render=True                                     # pieces: spread out, so their broken faces get light too
for i,o in enumerate(PCS): o.hide_render=False; o['h']=list(o.location); o.location=(-24+(i%16)*3.2,-30-(i//16)*3.4,34)
bake(PCS)
for o in PCS: o.location=o['h']
rng=np.random.default_rng(3)
for g,o in GO.items():
    if g in TEXG: o.data.materials.clear(); o.data.materials.append(bpy.data.materials.get('baked') or bpy.data.materials.new('baked')); continue
    me=o.data; n=len(me.loops); c=np.empty(n*4,'f'); a=me.color_attributes['Col']; a.data.foreach_get('color',c); c=c.reshape(-1,4)[:,:3]*K
    vi=np.empty(n,'i'); me.loops.foreach_get('vertex_index',vi); nr=np.empty(n*3,'f'); me.corner_normals.foreach_get('vector',nr); nr=np.round(nr.reshape(-1,3)*8).astype('i')
    key=np.column_stack([vi,nr]); _,inv=np.unique(key,axis=0,return_inverse=True); inv=inv.ravel(); cnt=np.bincount(inv); c=np.column_stack([np.bincount(inv,c[:,i])/cnt for i in range(3)])
    c=np.minimum(c,4); c=np.where(c>.8,.8+.2*(1-np.exp(-(c-.8)/.4)),c)       # soft shoulder instead of hard white
    if g=='sample' or o in PCS: c*=rng.uniform(.78,1.14,(len(c),1))        # grain of the concrete
    if g=='leds': c[:]=1
    c=LIFT+(1-LIFT)*c; q=np.ones((n,4),'f'); q[:,:3]=c[inv]; a.data.foreach_set('color',q.ravel()); me.materials.clear()
    m=bpy.data.materials.get('baked') or bpy.data.materials.new('baked'); me.materials.append(m)
print('BAKED',flush=True)
for g in('xh','frame'):                                           # stickers go back into the part they sit on
    bpy.ops.object.select_all(action='DESELECT'); k=GO.pop(g+'~'); k.select_set(True); GO[g].select_set(True); bpy.context.view_layer.objects.active=GO[g]; bpy.ops.object.join()
for o in list(COL.objects):
    if o not in GO.values(): bpy.data.objects.remove(o,do_unlink=True)
root=bpy.data.objects.new('Press',None); COL.objects.link(root)
for o in GO.values(): o.parent=root
root.scale=(.01,)*3
bpy.ops.export_scene.gltf(filepath=OUT+'/PressModel.glb',export_yup=True,export_vertex_color='ACTIVE',export_all_vertex_colors=False,export_animations=False,export_normals=True,export_texcoords=True)
D3['at']={g:L3(v) for g,v in org.items() if g and v is not None and '~' not in g and not(g[0] in 'pc' and g[1:].isdigit())}
# ---------- plugs, one mesh each, pointing away from the viewer; shaded by the Lens
PM={}
for k in('mains','power','enc','sto','comms','mpower','menc','mbrake'):
    TMP.clear(); PLG.clear(); plug(k,(0,0,0),(0,1,0)); r=CAB[k if k in CAB else k[1:]][0]; TMP.append(cyl((0,-1.9,0),r*1.35,1.1,'black','Y',seg=16)); bpy.context.view_layer.update(); V=[];I=[]
    for o in TMP:
        me=o.data; me.calc_loop_triangles(); col=next(x for x in me.materials[0].node_tree.nodes if x.type=='BSDF_PRINCIPLED').inputs['Base Color'].default_value; m3=o.matrix_world.to_3x3()
        for t in me.loop_triangles:
            for li,v in zip(t.loops,t.vertices): p=L3(o.matrix_world@me.vertices[v].co); nn=L3((m3@me.corner_normals[li].vector).normalized()); V+=[*p,*nn,*[round(float(c),3) for c in col[:3]]]
    PM[k]=V
D3['plugMesh']=PM
# ---------- falling pieces: every second step, positions in 1/200 cm and turns as 16 bit
fd=json.load(open(FALL)); keep=list(range(len(PIECE)))+[len(PIECE)+i for i in range(40)]; fd=fd[::2]
out=[]
for f in fd:
    for i in keep:
        x,y,z,w,a,b,c=f[i]; out+=[round(x*200),round(z*200),round(-y*200),round(w*32767),round(a*32767),round(c*32767),round(-b*32767)]
arr=np.array(out); assert np.abs(arr).max()<=32767,np.abs(arr).max()
D3['fall']=dict(frames=len(fd),count=len(keep),pieces=len(PIECE),data=base64.b64encode(arr.astype('<i2').tobytes()).decode())
open(OUT+'/PressData.ts','w',newline='\n').write('// Made by model/lens.py. Centimetres, machine space: x right, y up, z towards the viewer.\nexport const PRESS: any = '+json.dumps(D3,separators=(',',':'))+'\n')
print('OK glb',os.path.getsize(OUT+'/PressModel.glb')//1024,'KB data',os.path.getsize(OUT+'/PressData.ts')//1024,'KB',flush=True)
