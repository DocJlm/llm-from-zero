"""Measure differences between screenshots without modifying the captured files."""
from pathlib import Path
import sys
from PIL import Image, ImageChops
from part17_reader_zip import ROOT,HERE,digest,read,write

NAME="record-weights"
MODES=("ordinary","staged")


def compare():
    evidence={m:read(HERE/f"{NAME}-{m}-browser.json") for m in MODES}
    assert all(v==evidence["staged"][k] for k,v in evidence["ordinary"].items() if k!="screenshots")
    rows=[]
    for key in sorted(evidence["ordinary"]["screenshots"]):
        images=[]
        for mode in MODES:
            path=ROOT/"tmp"/f"{NAME}-{mode}-reader"/(key+".png")
            assert digest(path)==evidence[mode]["screenshots"][key]
            with Image.open(path) as im:
                assert im.mode=="RGB" or (im.mode=="RGBA" and im.getchannel("A").getextrema()==(255,255))
                images.append(im.convert("RGB"))
        a,b=images
        assert a.size==b.size
        box=ImageChops.difference(a,b).getbbox()
        changed=[]
        if box is not None:
            x0,y0,x1,y1=box
            for y in range(y0,y1):
                for x in range(x0,x1):
                    p=list(a.getpixel((x,y)))
                    q=list(b.getpixel((x,y)))
                    if p!=q:
                        changed.append(dict(x=x,y=y,ordinary=p,staged=q))
        rows.append(dict(key=key,size=list(a.size),different_pixels=len(changed),first_ten=changed[:10]))
    return dict(script=digest(Path(__file__)),reports={m:digest(HERE/f"{NAME}-{m}-browser.json") for m in MODES},images=rows)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    result=compare()
    dest=HERE/(NAME+"-pixels.json")
    if sys.argv[1:]==["--write"]:
        write(dest,result)
    else:
        assert not sys.argv[1:] and result==read(dest)
    print([(r["key"],r["different_pixels"]) for r in result["images"]])
