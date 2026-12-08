"""Render the earliest accepted slot in the fixed VQ, 16-step, scale-one, seed-11 job."""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
JOB=HERE/"part16-conditional-diffusion/samples/S-VQ-101-n16-s1-r11"
MATERIAL=ROOT/"labs/109-latent-image-generation/results/materials-first-v1"


def render(font):
    records=[json.loads(line) for f in sorted(JOB.glob("c*/slots.jsonl")) for line in f.read_bytes().splitlines()]
    assert len(records)==3072
    row=min((r for r in records if r["accepted"]),key=lambda r:r["slot"])
    assert (row["slot"],row["requested"],row["nearest"],row["matched"])==(2054,"c2s0p0","B/c2s0p3/v06",False)
    with np.load(JOB/row["requested"]/"outputs.npz") as a:
        rgb=np.rint((a["image"][row["slot"]%128].transpose(1,2,0).astype(np.float64)/2+.5)*255).astype(np.uint8)
    refs=[json.loads(line) for line in (MATERIAL/"evaluation-library.jsonl").read_bytes().splitlines()]
    pixels=np.load(MATERIAL/"evaluation-library.npy")
    pos={r["id"]:r["library_row"] for r in refs}
    imgs=[pixels[pos["B/c2s0p0/v06"]],rgb,pixels[pos[row["nearest"]]]]
    canvas=Image.new("RGB",(640,241),"#fafaf8")
    pen=ImageDraw.Draw(canvas)
    label=ImageFont.truetype(str(font),18)
    small=ImageFont.truetype(str(font),15)
    for i,(top,im,bottom) in enumerate(zip(("请求条件的一个模板","实际生成 · 槽 2054","评分器找到的最近模板"),
                                            imgs,("左上 · 蓝方形","右下 · 蓝方形","右下 · 变体 06"),strict=True)):
        cx=108+i*212
        pen.text((cx,20),top,fill="#20383e",font=label,anchor="mm")
        canvas.paste(Image.fromarray(im).resize((160,160),Image.Resampling.NEAREST),(cx-80,43))
        pen.text((cx,221),bottom,fill="#334b50",font=small,anchor="mm")
    out=ROOT/"docs/public/labs/conditional-ddim"
    out.mkdir(parents=True,exist_ok=True)
    canvas.save(out/"slot-2054.png")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--font",type=Path,required=True)
    render(p.parse_args().font)
