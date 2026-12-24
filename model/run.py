# One test run, shared by the model's movement (press.py) and the panel (compose.py).
# u = twelfths of a second in the clip: 0-5 still, 5-40 down to the sample, 40-70 load, 70-73 breaks, then hold.
# After 70 the falling pieces play at half speed: one clip frame = 1/60 s of the physics simulation (fall.json).
# The panel counts real test seconds from the moment the plates touch. The clip shows them about 35 times faster.
import math
CONTACT,PEAK_U,BROKEN_U,END_U,FRAMES=40,70,73,96,241
AREA=1963.5; RATE=.25*AREA/1000    # mm2 of a 50 x 100 mm cylinder; 0.25 MPa a second = 0.49 kN a second
TOE,KNEE,PEAK,ENDSLOPE,FALL=4.,36.5,39.3,.35,1.6
TK=KNEE/RATE+TOE; TD=(PEAK-KNEE)/(RATE*(1+ENDSLOPE)/2); TP=TK+TD    # seconds: knee, knee to peak, peak
def load(t):          # kN: short seating toe, straight at the set rate, bends just before the peak, then a brittle drop
    if t<=0: return 0
    if t<TK: return min(KNEE,RATE*(t-TOE*(1-math.exp(-t/TOE))))
    if t<=TP: s=t-TK; return KNEE+RATE*(s-(1-ENDSLOPE)*s*s/(2*TD))
    s=min(1,(t-TP)/FALL); return PEAK*(.06+.94*math.exp(-6*s)*(1-s))
def seconds(u): return 0 if u<CONTACT else TP*(u-CONTACT)/(PEAK_U-CONTACT) if u<PEAK_U else TP+FALL*min(1,(u-PEAK_U)/(BROKEN_U-PEAK_U))
def broken(u): b=min(1,max(0,(u-PEAK_U)/(BROKEN_U-PEAK_U))); return b*(2-b)
def approach(u): t=min(1,max(0,(u-5)/35)); return t*t*(3-2*t)*.5+t*.5      # 0..1 of the way to the sample
def squash(u): t=min(TP,seconds(u)); return .5*(.25*(1-math.exp(-t/TOE))+.75*load(t)/PEAK)    # mm while loading
def position(u): return 56*approach(u)+squash(u)+6*broken(u)
