"""Match seven PDF pages to the exact source tree and reproduce the visual sampling list."""
import argparse
from fractions import Fraction
from hashlib import sha1,sha256
import json
import math
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from PIL import Image

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
BASE=ROOT/".references/datawhalechina/base-llm"
MANIFEST=ROOT/"research/manifests/datawhalechina--base-llm.json"
PDF="base-llm测试版.pdf"
GIF=["docs/chapter1/images/1_1_1.gif","docs/chapter2/images/2_3_1.gif"]
SAMPLES={5:("chapter1/01_nlp_intro.md",33,37),31:("chapter2/05_Word2Vec.md",17,37),
         88:("chapter4/12_transformer.md",13,33),129:("chapter5/14_GPT.md",161,211),
         130:("chapter5/14_GPT.md",161,211),216:("chapter7/01_text_classification.md",9,27),
         575:("chapter20/03_simplified_omni.md",555,615)}


def digest(file):
    return sha256(file.read_bytes()).hexdigest()


def render(work):
    for n in SAMPLES:
        subprocess.run(["pdftoppm","-f",str(n),"-l",str(n),"-singlefile","-scale-to","920","-png",
                        str(BASE/PDF),str(work/f"page-{n}")],check=True)
    for i,(name,last) in enumerate(zip(GIF,[1631,1049]),1):
        command=["ffmpeg","-nostdin","-hide_banner","-loglevel","error","-n","-threads","2","-i",str(BASE/name)]
        subprocess.run(command+["-vf",f"select='not(mod(n,30))+eq(n,{last})',scale=480:-1,tile=3x3:padding=2:color=0x999999",
                                "-fps_mode","vfr","-threads","2",str(work/f"g{i}-%02d.png")],check=True)
        if i==2:
            subprocess.run(command+["-vf","select='eq(n,990)'","-frames:v","1","-threads","1",str(work/"matrix-990.png")],check=True)


def counterexample():
    # Columns of U are (1,1)/sqrt(2) and (1,-1)/sqrt(2). Products are exact fractions.
    u=[[1,1],[1,-1]]
    result=[]
    for sign in (1,-1):
        v=[[a,b*sign] for a,b in u]
        assert [[sum(r[i]*r[j] for r in v) for j in range(2)] for i in range(2)]==[[2,0],[0,2]]
        x=[[sum(Fraction(v[i][k]*sigma*v[j][k],2) for k,sigma in enumerate((3,1)))
            for j in range(2)] for i in range(2)]
        assert x==[[2,1],[1,2]]
        result.append(dict(U_numerators=v,sigma=[3,1],Ht_numerators=v,
                           reconstructed=[[int(n) for n in r] for r in x]))
    return result


def inspect(work):
    spec=json.loads(MANIFEST.read_bytes())
    assert spec["commit"]=="b46efecd456cde9b3b0a572d289996dd106a1425"
    frozen={entry["path"]:entry for entry in spec["files"]}
    sources={}
    for path in sorted({"README.md",PDF,*GIF,*("docs/"+v[0] for v in SAMPLES.values())}):
        data=(BASE/path).read_bytes()
        blob=sha1(("blob "+str(len(data))+"\0").encode()+data).hexdigest()
        assert blob==frozen[path]["blob_sha"] and len(data)==frozen[path]["bytes"],path
        sources[path]=dict(blob=blob,sha256=sha256(data).hexdigest(),size=len(data))
    samples=[]
    for i,path in enumerate(GIF,1):
        with Image.open(BASE/path) as im:
            count=im.n_frames
            frames=sorted(set(range(0,count,30))|{count-1})
            sheets={name:digest(work/name) for name in
                    (f"g{i}-{n:02d}.png" for n in range(1,1+math.ceil(len(frames)/9)))}
            assert count==[1632,1050][i-1]
            samples.append(dict(path=path,width=im.width,height=im.height,frames=count,sample=frames,sheets=sheets))
    pages=[]
    for n,(rel,first,last) in SAMPLES.items():
        text=(BASE/"docs"/rel).read_text("utf8").splitlines()
        assert last<=len(text)
        pages.append(dict(page=n,path="docs/"+rel,lines=[first,last],
                     passage_sha256=sha256("\n".join(text[first-1:last]).encode()).hexdigest(),
                     png_sha256=digest(work/f"page-{n}.png")))
    return dict(commit=spec["commit"],sources=sources,pages=pages,gif=samples,
                full_size_matrix_990=digest(work/"matrix-990.png"),svd=counterexample())


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    parser=argparse.ArgumentParser()
    parser.add_argument("--record",type=Path)
    args=parser.parse_args()
    output=Path(__file__).with_suffix(".json")
    if args.record:
        data=inspect(args.record)
        output.write_bytes((json.dumps(data,ensure_ascii=False,indent=2)+"\n").encode())
    else:
        with TemporaryDirectory() as dest:
            render(Path(dest))
            data=inspect(Path(dest))
            assert data==json.loads(output.read_bytes())
    print(len(data["pages"]),[len(g["sample"]) for g in data["gif"]],len(data["sources"]))
