"""Join the fixed reading manifest, public source files, page renders and stored output observations."""
import ast
from base64 import b64decode
from hashlib import sha1
from io import BytesIO
from statistics import mean
import subprocess

import fitz
from PIL import Image

from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
UP = ROOT/".references/datawhalechina/leedl-tutorial/Homework/HW12_RL"
WORK = ROOT/".references/leedl-rl-20261213"
MAN = ROOT/"research/manifests"
FIXED = UP/"HW12-RL.ipynb"
CLASS = WORK/"class12.ipynb"


def sha(raw):
    return sha256(raw).hexdigest()


def source():
    local,public = FIXED.read_bytes(),CLASS.read_bytes()
    assert sha(local)=="bc97e618a39278edaf0703f45ab7b7a05b5b9296dbe0a099d0d2f9b1dc1ef3c8"
    assert sha(public)=="005477a2081b045b9948e020cc6377e3d23f7df8697c088c522a4b9f198cc5f8"
    return json.loads(local)["cells"],json.loads(public)["cells"]


def report(**data):
    data.update(driver=sha(Path(__file__).read_bytes()),fixed=sha(FIXED.read_bytes()),course=sha(CLASS.read_bytes()))
    raw = (json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+"\n").encode()
    path = MAN/(Path(__file__).stem+".json")
    if path.exists():
        assert path.read_bytes()==raw
    else:
        with path.open("xb") as f:
            f.write(raw)
    print(path.name,sha(raw))


def images(doc):
    return [[sha(fitz.Pixmap(doc,f[0]).samples) for f in page.get_images()] for page in doc]


def slides(path,name):
    out = ROOT/"tmp/pdfs/leedl-rl-20261213"
    out.mkdir(parents=True,exist_ok=True)
    subprocess.run(["pdftoppm","-png","-scale-to","900",str(path),str(out/name)],check=True,capture_output=True)
    with fitz.open(path) as doc:
        rgb = []
        for i in range(len(doc)):
            with Image.open(out/f"{name}-{i+1:02d}.png") as im:
                assert im.width==900
                rgb.append(sha(im.convert("RGB").tobytes()))
        return dict(bytes=path.stat().st_size,sha256=sha(path.read_bytes()),pages=len(doc),renders=rgb,
                    embedded=images(doc),text=[sha(p.get_text().encode()) for p in doc],
                    web_links={str(i+1):[v["uri"] for v in p.get_links() if v.get("uri","").startswith("https://")]
                               for i,p in enumerate(doc) if p.get_links()})


def cell_index(cells):
    result = []
    for i,c in enumerate(cells):
        plots = []
        for j,o in enumerate(c.get("outputs",[])):
            if "image/png" in o.get("data",{}):
                raw = b64decode("".join(o["data"]["image/png"]))
                with Image.open(BytesIO(raw)) as im:
                    im.load()
                    plots.append(dict(output=j,sha256=sha(raw),size=im.size))
        result.append(dict(i=i,kind=c["cell_type"],source=sha("".join(c["source"]).encode()),
                           execution=c.get("execution_count"),plots=plots))
    return result


def saved(c):
    def text(i):
        return "".join("".join(o.get("text",[])) for o in c[i].get("outputs",[])).splitlines()
    final = float(text(26)[-1])
    listed = ast.literal_eval(text(27)[0])
    counts = ast.literal_eval(text(28)[0])
    actor = ast.literal_eval(text(42)[-2])
    assert len(listed)==len(actor)==5 and listed[-1]!=final and sum(counts.values())==5*201
    assert text(27)[-1].endswith("(5, 201)") and f"{mean(listed):.2f}"==text(32)[-1].split()[-1]
    assert [float(s.split()[-1]) for s in text(32) if s.startswith("Your reward")]==[round(n,2) for n in listed]
    assert text(41)[-2:]==text(42)[-2:] and abs(mean(actor)-float(text(41)[-1]))<1e-9
    assert sum("step: 301 " in line for line in text(42))==5
    assert "0.25.2" in text(2)[0]
    return dict(last_print_26=final,values_27=listed,mean_27=mean(listed),counts_28=counts,
                replay_32=round(mean(listed),2),values_41_42=actor,mean_42=mean(actor),
                lengths_42=[301]*5,scope="Output text in the fixed file only. No checkpoint or historical replay.")


def main():
    d = json.loads((MAN/"datawhalechina--leedl-tutorial.json").read_bytes())
    assert d["commit"]=="42006a081f7bd9b977bd830cc6baa9c83b1dfa07"
    blobs = {}
    for row in d["files"]:
        name = row["path"]
        if name.startswith("Homework/HW12_RL/") or name=="LICENSE":
            raw = (UP.parents[1]/name).read_bytes()
            assert len(raw)==row["bytes"] and sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()==row["blob_sha"]
            blobs[name] = row["blob_sha"]
    assert len(blobs)==3
    course = (ROOT/".references/leedl-spm-fit-20261210/course.html").read_bytes()
    pdf = "https://speech.ee.ntu.edu.tw/~hylee/ml/ml2022-course-data/hw12_RL_slides_english_version.pdf"
    notebook = "https://colab.research.google.com/drive/11NS001dD653xCsxypBCohnvsI-CKs64o"
    assert sha(course)=="25fd1b5ef123366309dd71693aee48c3f3c3b7266b064360a6b86f2a3bd7cf7f"
    assert pdf in course.decode() and notebook in course.decode()
    left = slides(FIXED.with_suffix(".pdf"),"fixed")
    right = slides(WORK/"class12.pdf","class")
    assert right["sha256"]=="3bc5327605aa6e119489a6ba970790de6d94ea6acc44faf4599b283198c93414"
    assert left["pages"]==11 and right["pages"]==18
    assert left["embedded"][2:6]==right["embedded"][2:6] and sum(map(len,left["embedded"][2:6]))==6
    template = (WORK/"report-template.txt").read_bytes()
    assert sha(template)=="93acca1ff536b398590e3c34cae47d61b1b6642c450fafdbddba49a12402d439"
    assert b"HW1 Bonus Report" in template and "159CaM4G_" in right["web_links"]["15"][0]
    c,p = source()
    local,public = cell_index(c),cell_index(p)
    assert len(local)==45 and len(public)==53
    assert [e["i"] for e in local if e["plots"]]==[9,19,23,26,39,41]
    assert not any(e["plots"] for e in public)
    poppler = subprocess.run(["pdftoppm","-v"],capture_output=True,check=True).stderr.decode().splitlines()[0]
    report(commit=d["commit"],blobs=blobs,course_page=sha(course),course_pdf=pdf,course_notebook=notebook,
           poppler=poppler,fitz=fitz.VersionBind,local_pdf=left,campus_pdf=right,
           report_template_text_sha256=sha(template),fixed_cells=local,course_cells=public,stored=saved(c))


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    main()
