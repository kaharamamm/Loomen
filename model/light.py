"""Turns the baked light into the Lens's pictures, with the same colours as the render.
Usage: light.py <raw folder> <Assets folder>"""
import sys,numpy as np
from PIL import Image
raw,out=sys.argv[1:3]; FLOOR=.045                 # glasses show black as see-through, so nothing is quite black
for k in 'abcde':
    x=np.load(f'{raw}/light-{k}.npy').astype('f4')*2**-.55
    y=np.where(x<=.0031308,12.92*x,1.055*np.clip(x,.0031308,None)**(1/2.4)-.055)
    y=FLOOR+(1-FLOOR)*np.clip(y,0,1); Image.fromarray((y*255+.5).astype('u1')).save(f'{out}/Textures/light-{k}.png',optimize=True)
    print(k,x.shape,'used',round(float((x.max(2)>0).mean()),2))
