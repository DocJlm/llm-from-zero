"""Render a fixed training row at the four registered checkpoint boundaries."""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image,ImageDraw,ImageFont


def render(record,out,fontfile):
    lab=Path(__file__).resolve().parents[2]/"labs/109-latent-image-generation"
    target=np.load(lab/"results/materials-first-v1/train.npy")[0]
    canvas=Image.new("RGB",(510,405),"#fafaf7")
    pen=ImageDraw.Draw(canvas)
    font=ImageFont.truetype(str(fontfile),16)
    pen.text((18,10),"训练行 0 的固定重建",font=font,fill="#173b41")
    pen.text((18,36),"同一张红方形，右侧浅色细线占五个像素",font=font,fill="#29474b")
    canvas.paste(Image.fromarray(target).resize((64,64),Image.Resampling.NEAREST),(410,5))
    for i,step in enumerate((0,300,1500,3000)):
        left=60+i*111
        pen.text((left+40,81),f"{step} 步",font=font,anchor="mm",fill="#173b41")
        for j,route in enumerate(("AE","KL","VQ")):
            top=102+j*100
            if i==0:pen.text((8,top+37),route,font=font,fill="#173b41")
            x=np.load(record/"train"/f"AT-{route}-101"/f"probe-{step:04d}.npy")[0]
            rgb=np.rint(np.clip(x/2+.5,0,1).transpose(1,2,0)*255).astype(np.uint8)
            canvas.paste(Image.fromarray(rgb).resize((88,88),Image.Resampling.NEAREST),(left,top))
    canvas.save(out)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("record","out","font"):p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args()
    render(a.record,a.out,a.font)
