"""Inspect selected pages and compare their embedded rasters against the pinned PNGs."""
from fractions import Fraction
from hashlib import sha1, sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import fitz
import numpy as np
from PIL import Image

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
BASE=ROOT/".references/datawhalechina/base-llm"
MANIFEST=ROOT/"research/manifests/datawhalechina--base-llm.json"
OUTPUT=Path(__file__).with_suffix(".json")
PDF="base-llm测试版.pdf"
PAGES=(266,267,268,269,270,456,520,531,547)
PICTURES=[
    (266,4898,"8_2_1","02_data_processing",110),
    (270,4910,"8_2_2","02_data_processing",291),
    (456,5990,"14_3_8","03_docker_deploy",265),
    (456,5992,"14_3_9","03_docker_deploy",273),
    (520,6394,"16_2_5","02_threat_modeling_analysis",177),
    (531,6487,"19_1_3","01_multimodal_definition",128),
    (547,6609,"20_1_5","01_blip2_llava",69)]
DETAILS=[(266,4898,(335,682,1815,1080),1),
         (456,5990,(125,370,1110,715),1),(456,5992,(103,630,1110,1188),1),
         (531,6487,(80,197,422,535),3),(531,6487,(945,160,1350,584),2)]


def digest(p):
    return sha256(p.read_bytes()).hexdigest()


def compare(doc,n,xref,p):
    item,=[v for v in doc[n-1].get_images() if v[0]==xref]
    info=doc.extract_image(xref)
    original=Image.open(p).convert("RGBA")
    rgb=Image.open(BytesIO(info["image"])).convert("RGB")
    assert original.size == rgb.size == (item[2],item[3])
    channels=np.asarray(original)
    a=channels[:,:,3]
    assert info["smask"]==item[1]
    if info["smask"]:
        mask=Image.open(BytesIO(doc.extract_image(info["smask"])["image"]))
        assert mask.mode=="L" and np.array_equal(a,np.asarray(mask))
    else:
        assert np.all(a==255)
    delta=np.abs(channels[:,:,:3].astype(int)-np.asarray(rgb)).max(2)
    visible=delta[a>0]
    mismatches=int(np.count_nonzero(delta))
    if n==520:
        assert mismatches==7475 and np.count_nonzero(visible)==197
        assert visible.max()==1 and delta[a==255].max()==0
    else:
        assert mismatches==0
    return dict(page=n,xref=xref,mask=item[1],size=list(original.size),
                rgb_differences=mismatches,visible_differences=int(np.count_nonzero(visible)),
                visible_max_delta=int(visible.max()),opaque_differences=int(np.count_nonzero(delta[a==255])))


def two_solutions():
    # Use the displayed equality as algebra, with the same symbol for the ratio.
    rows=[]
    for r1,r2,r3,k in [(3,1,4,3),(4,1,6,2)]:
        left=r1+k*k*(r2+r3)
        right=4*(r1+k*k*r2)
        assert left==right and k*k==Fraction(3*r1,r3-3*r2)
        rows.append(dict(R1=r1,R2=r2,R3=r3,k=k,left=left,right=right))
    return rows


def inspect(work,render):
    spec=json.loads(MANIFEST.read_bytes())
    assert spec["commit"]=="b46efecd456cde9b3b0a572d289996dd106a1425"
    files={v["path"]:v for v in spec["files"]}
    inputs={}
    def check(name):
        p=BASE/name
        if name.endswith("16_2_5.png"):
            p=ROOT/".references/base-llm-figures-20261212"/name
        if name.endswith("20_1_5.png"):
            p=ROOT/".references/base-llm-llava-20261211"/Path(name).name
        data=p.read_bytes()
        blob=sha1(("blob %d\0"%len(data)).encode()+data).hexdigest()
        assert blob==files[name]["blob_sha"] and len(data)==files[name]["bytes"]
        inputs[name]=dict(blob=blob,bytes=len(data),sha256=sha256(data).hexdigest())
        return p
    check("README.md")
    pdf=check(PDF)
    rows=[]
    with fitz.open(pdf) as f:
        assert len(f)==600
        for n,ix,key,title,line in PICTURES:
            root="docs/chapter"+key.split("_")[0]+"/"
            name=root+"images/"+key+".png"
            owner=root+title+".md"
            assert "./images/"+key+".png" in check(owner).read_text("utf8").splitlines()[line-1]
            rows.append(dict(file=name,markdown=owner,line=line,**compare(f,n,ix,check(name))))
        if render:
            for n in PAGES:
                subprocess.run(["pdftoppm","-f",str(n),"-l",str(n),"-singlefile","-scale-to","1080",
                                "-png",str(pdf),str(work/f"p{n}")],check=True)
            for n,ix,coords,scale in DETAILS:
                page=f[n-1]
                rect,=page.get_image_rects(ix)
                k=rect.width/f.extract_image(ix)["width"]
                part=fitz.Rect(*coords)*fitz.Matrix(k,k)+(rect.x0,rect.y0,rect.x0,rect.y0)
                page.get_pixmap(matrix=fitz.Matrix(scale/k,scale/k),clip=part).save(work/f"view{ix}-{scale}.png")
    views=[f"p{n}.png" for n in PAGES]+[f"view{ix}-{scale}.png" for n,ix,_,scale in DETAILS]
    return dict(commit=spec["commit"],manifest=digest(MANIFEST),script=digest(Path(__file__)),
                inputs=inputs,figures=rows,views={k:digest(work/k) for k in views},algebra=two_solutions())


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Assertions required")
    if len(sys.argv)==3 and sys.argv[1]=="--record-inspected":
        data=inspect(Path(sys.argv[2]),False)
        OUTPUT.write_bytes((json.dumps(data,ensure_ascii=False,indent=2)+"\n").encode())
    else:
        assert len(sys.argv)==1
        with TemporaryDirectory() as temp:
            data=inspect(Path(temp),True)
        assert data==json.loads(OUTPUT.read_bytes())
    print(len(data["figures"]),len(data["views"]),data["algebra"])
