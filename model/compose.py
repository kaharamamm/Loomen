# Draws the operator panel onto the renders, makes the page pictures and the movement clip.
import json,sys,subprocess,os,glob,run as R0
from PIL import Image,ImageDraw,ImageFont,ImageFilter
O='v7/'; DST=sys.argv[1]; os.makedirs(DST,exist_ok=True)
FC={}
def F(s): return FC.setdefault(s,ImageFont.truetype('font.ttf',s))
G=(94,230,193); W=(238,242,238); S=(150,166,161); BG=(19,27,28); CARD=(31,42,43); LN=(58,73,73); Y=(255,210,63); RD=(255,107,115); PW,PH=1280,800
def screen(state,left=0,u=0,blank=False):          # 1280x800 panel picture; u = place in the run, see run.py
    im=Image.new('RGB',(PW,PH),BG); d=ImageDraw.Draw(im); T=lambda x,y,t,s,c=W,a='la': d.text((x,y),t,font=F(s),fill=c,anchor=a)
    R=lambda b,c=CARD,r=12,o=None: d.rounded_rectangle(b,r,fill=c,outline=o,width=2)
    off=state=='off'; run=state=='run'; end=state=='end'; on=run or end; now=R0.seconds(u) if on else 0; kn=R0.load(now); pk=R0.load(min(now,R0.TP))
    # top line
    d.rectangle((0,0,PW,64),fill=(26,36,37)); d.ellipse((24,22,44,42),fill=Y if off else G if run else W)
    if not blank: T(60,32,{'off':'Not ready','ready':'Ready','run':'Loading' if now else 'Lowering','end':'Sample broken'}[state],38,G if run else W,'lm'); T(640,32,'Cylinder 50 x 100 mm, 0.25 MPa/s',30,S,'mm'); T(1256,32,'10:42',34,W,'rm')
    # graph
    R((16,80,820,592)); T(36,94,'Load (kN)',28,S); x0,y0,x1,y1=96,506,796,146
    for i in range(6): y=y0-(y0-y1)*i/5; d.line((x0,y,x1,y),fill=LN,width=2); T(x0-12,y,str(i*10),26,S,'rm')
    for i in range(6): x=x0+(x1-x0)*i/5; d.line((x,y0,x,y1),fill=LN,width=2); T(x-(14 if i==5 else 0),y0+8,str(i*20),26,S,'ma')
    T((x0+x1)/2,y0+44,'Time (s)',28,S,'ma')
    if now and not blank:
        ts=[min(now,R0.TP)*i/300 for i in range(301)]+[R0.TP+(now-R0.TP)*i/60 for i in range(61) if now>R0.TP]; q=[(x0+(x1-x0)*t/100,y0-(y0-y1)*R0.load(t)/50) for t in ts]; m=Image.new('L',(PW*3,PH*3)); e=ImageDraw.Draw(m); q=[(a*3,b*3) for a,b in q]; e.line(q,fill=255,width=18,joint='curve'); a,b=q[-1]; e.ellipse((a-27,b-27,a+27,b+27),fill=255); im.paste(Y,(0,0),m.resize((PW,PH),Image.LANCZOS))
    if end and not blank: xp=x0+(x1-x0)*R0.TP/100; yp=y0-(y0-y1)*R0.PEAK/50; T(xp,yp-14,f'Peak {R0.PEAK} kN',30,W,'mb')
    if off: R((196,280,696,402),(26,36,37),12,Y); [None if blank else T(446,318,f'{left} cable ends to connect',40,W,'mm')]; T(446,366,'Start stays locked until all are in',28,S,'mm')
    # live values
    for i,(n,v,u,c) in enumerate((('Load',f'{kn:.1f}','kN',Y if run else W),('Position',f'{R0.position(u) if on else 0:.1f}','mm',W),('Stress',f'{kn*1000/R0.AREA:.1f}','MPa',W),('Peak load',f'{pk:.1f}','kN',W))):
        x=836+(i%2)*218; y=80+(i//2)*150; R((x,y,x+210,y+138)); T(x+16,y+12,n,28,S); [None if blank else T(x+150,y+126,v,64,c,'rs')]; T(x+158,y+126,u,26,S,'ls')
    R((836,380,1264,592)); 
    for i,(n,ok,g,b) in enumerate((('Drive',not off,'Ready','No connection'),('Safety stop',True,'Released',''),('Limit switches',True,'Clear',''),('Load cell',True,'Zeroed',''))):
        y=408+i*47; d.ellipse((856,y-1,874,y+17),fill=G if ok else RD); T(888,y+8,n,30,W,'lm'); T(1248,y+8,g if ok else b,30,S if ok else RD,'rm')
    # keys
    def key(b,t,on=True,fill=(52,68,69),c=W): R(b,fill if on else CARD); T((b[0]+b[2])/2+(22 if t in('Up','Down') else 0),(b[1]+b[3])/2,t,38,c if on else (98,113,110),'mm')
    idle=state in('ready','end')
    for x,t in((16,'Up'),(182,'Down')):
        key((x,608,x+154,700),t,idle); cx,cy=x+28,654; k=-1 if t=='Up' else 1; d.polygon([(cx-11,cy-k*8),(cx+11,cy-k*8),(cx,cy+k*11)],fill=W if idle else (98,113,110))
    key((348,608,560,700),'Zero load',idle); key((572,608,820,700),'Raise',end )
    if run: key((836,608,1264,700),'Stop',True,W,(24,36,32))
    else: key((836,608,1264,700),'Start',state=='ready',G,(18,40,34))
    for i,t in enumerate(('Test','Methods','Settings','Results','Calibration')):
        x=16+i*250.5; R((x,716,x+242,784),(66,86,86) if i==0 else (26,36,37),10); T(x+121,750,t,34,W if i==0 else S,'mm')
    return im
# The panel pictures are put on the display inside the 3D scene (page/ui), so light, reflections and focus match.
ST=dict(hero=('ready',),s1=('off',4),s2=('off',4),s3=('off',4),s4=('off',4),s5=('off',3),s6=('off',2),s7=('ready',),s8=('end',0,R0.END_U))
what=sys.argv[2:]; FR=R0.FRAMES; small=lambda im:im.resize((960,600),Image.LANCZOS)
if 'ui' in what:
    os.makedirs(DST+'/ui',exist_ok=True)
    for n,a in ST.items(): small(screen(*a)).save(f'{DST}/ui/{n}.png')
    for n in range(FR): f=n*.4; small(screen('ready' if f<3 else 'run' if f<R0.PEAK_U+.3 else 'end',0,f)).save(f'{DST}/ui/a{n:03d}.png')
if 'lens' in what: [screen(n,0,60 if n=='run' else R0.END_U,True).save(f'{DST}/screen-{n}.png') for n in('off','ready','run','end')]      # empty panels: the Lens writes the numbers and the curve
if 'panel' in what: [screen(*a).save(f'{DST}/panel-{n}.png') for n,a in dict(off=('off',4),ready=('ready',),run=('run',0,60),end=('end',0,R0.END_U)).items()]
if 'still' in what:
    for n in ST: Image.open(O+n+'.png').convert('RGB').save(f'{DST}/{n}.jpg',quality=88)
if 'anim' in what:
    have=len(glob.glob(O+'a[0-9]*.png')); assert have==FR,have
    subprocess.run(['ffmpeg','-y','-loglevel','error','-framerate','30','-i',O+'a%03d.png','-vf','tpad=start_mode=clone:start_duration=0.5:stop_mode=clone:stop_duration=1.6','-c:v','libx264','-preset','slow','-pix_fmt','yuv420p','-crf','19','-threads','4','-movflags','+faststart',f'{DST}/press.mp4'],check=True)
