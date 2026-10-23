"""Optional precise plot of decoded PCM envelopes, using Pillow only."""
import argparse,wave,struct
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from common import load,require
p=argparse.ArgumentParser();p.add_argument('--material',required=True);a=p.parse_args();d=Path(a.material);m=load(d/'material.json');out=d/'waveform.png';require(not out.exists(),'Plot exists');im=Image.new('RGB',(1200,480),'#f8f6ee');g=ImageDraw.Draw(im);font=ImageFont.load_default(size=19);small=ImageFont.load_default(size=16)
g.text((32,22),'Lab143 | original program signals | same timbre, separate content',font=font,fill='#242b32')
for lane,r in enumerate(m['files']):
    with wave.open(str(d/r['path']),'rb') as f:raw=f.readframes(f.getnframes());ys=struct.unpack('<'+'h'*(len(raw)//2),raw)
    center=150+lane*175;g.line((120,center,1160,center),fill='#c2c6c4');g.text((32,center-55),r['name'].upper(),font=font,fill=['#176b7d','#9c5d24'][lane]);n=len(ys)
    for x in range(1040):
        block=ys[x*n//1040:max(x*n//1040+1,(x+1)*n//1040)];lo=min(block)/32767;hi=max(block)/32767;g.line((120+x,center-hi*110,120+x,center-lo*110),fill=['#176b7d','#9c5d24'][lane])
    g.text((120,center+60),'0 s',font=small,fill='#4d565c');g.text((1050,center+60),f'{n/8000:.2f} s',font=small,fill='#4d565c')
g.text((32,440),'8 kHz mono PCM16 | labels describe program controls, not human speech',font=small,fill='#4d565c');im.save(out);print(str(out))
