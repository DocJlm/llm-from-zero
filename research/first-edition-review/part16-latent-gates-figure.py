"""Draw the actual two training inputs and their pre-update 8x8 code indices."""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont


def render(path,material,gate,font):
    with np.load(gate/"probe.npz") as f:
        codes=f["indices"]
        assert np.array_equal(np.rint((f["images"].transpose(0,2,3,1)+1)*127.5).astype(np.uint8),
                              np.load(material/"train.npy")[[0,215]])
    pixels=np.load(material/"train.npy")[[0,215]]
    canvas=Image.new("RGB",(480,518),"#fafaf7")
    pen=ImageDraw.Draw(canvas)
    label=ImageFont.truetype(str(font),17)
    number=ImageFont.truetype(str(font),15)
    for n,(picture,grid,row) in enumerate(zip(pixels,codes,[0,215],strict=True)):
        top=n*257+7
        pen.text((15,top),f"训练行 {row}",font=label,fill="#1b333c")
        pen.text((210,top),"量化后的 8 × 8 个编号",font=label,fill="#1b333c")
        canvas.paste(Image.fromarray(picture).resize((144,144),Image.Resampling.NEAREST),(16,top+54))
        for y,line in enumerate(grid):
            for x,index in enumerate(line):
                left,upper=210+31*x,top+31+27*y
                bg="#126777" if index==55 else "#e5ece9"
                pen.rectangle((left,upper,left+29,upper+25),fill=bg)
                pen.text((left+15,upper+12),str(index),anchor="mm",font=number,fill="white" if index==55 else "#183238")
        pen.text((16,top+207),f"编号 55：{int((grid==55).sum())} / 64",font=number,fill="#126777")
    canvas.save(path)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("out","material","gate","font"):p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args()
    render(a.out,a.material,a.gate,a.font)
