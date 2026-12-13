"""Bind the 36-cell fixed notebook to its figures, the 49 slides and the saved run."""
from base64 import b64decode
from io import BytesIO

import fitz
from PIL import Image

from hashlib import sha1, sha256
import json
from pathlib import Path
import re
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT/"research/manifests"
SOURCE = ROOT/".references/datawhalechina/leedl-tutorial/Homework/HW3_CNN"
NB = SOURCE/"HW3_CNN.ipynb"


def sha(data):
    return sha256(data).hexdigest()


def cells():
    raw = NB.read_bytes()
    assert sha(raw)=="d44d17006f8a0470c70d544982d5ce52bc34ae9722415835f1280a14c71555d0"
    c = json.loads(raw)["cells"]
    assert len(c)==36
    return c


def report(**data):
    target = OUT/(Path(__file__).stem+".json")
    data.update(driver=sha(Path(__file__).read_bytes()),notebook=sha(NB.read_bytes()))
    raw = (json.dumps(data,ensure_ascii=False,allow_nan=False,indent=2)+"\n").encode()
    if target.exists():
        assert target.read_bytes()==raw
    else:
        target.write_bytes(raw)
    print(target.name,sha(raw))


def main():
    src = json.loads((OUT/"datawhalechina--leedl-tutorial.json").read_bytes())
    assert src["commit"]=="42006a081f7bd9b977bd830cc6baa9c83b1dfa07"
    fixed = {}
    for row in src["files"]:
        name = row["path"]
        if name.startswith("Homework/HW3_CNN/"):
            raw = (SOURCE.parents[1]/name).read_bytes()
            assert len(raw)==row["bytes"] and sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()==row["blob_sha"]
            fixed[name] = dict(bytes=len(raw),sha256=sha(raw),git_blob=row["blob_sha"])
    assert len(fixed)==3
    course = (ROOT/".references/leedl-spm-fit-20261210/course.html").read_bytes()
    assert sha(course)=="25fd1b5ef123366309dd71693aee48c3f3c3b7266b064360a6b86f2a3bd7cf7f"
    lecture = "https://speech.ee.ntu.edu.tw/~hylee/ml/ml2022-course-data/Machine Learning HW3 - Image Classification.pdf"
    colab = "https://colab.research.google.com/drive/15hMu9YiYjE_6HY99UXon2vKGk2KwugWu"
    assert lecture in course.decode() and colab in course.decode()
    pdf = (SOURCE/"HW3_CNN.pdf").read_bytes()
    assert pdf==(ROOT/".references/leedl-classification-20261213/class-3.pdf").read_bytes()
    assert sha(pdf)=="a332f420d491293af80c6c90b98f64b65efdd847dd7003d626e7e17e3edebe62"
    with fitz.open(stream=pdf,filetype="pdf") as deck:
        assert len(deck)==49 and any(link.get("uri")==colab for link in deck[47].get_links())
        assert all(str(n) in deck[2].get_text() for n in (9866,3430,3347))
        renders = []
        for p in deck:
            pix = p.get_pixmap(matrix=fitz.Matrix(620/p.rect.width,620/p.rect.width))
            renders.append(sha(pix.samples))
    c = cells()
    def output(i):
        return "".join("".join(o.get("text",[])) for o in c[i].get("outputs",[]))
    grid = b64decode("".join(c[8]["outputs"][0]["data"]["image/png"]))
    graph = "".join(c[15]["outputs"][0]["data"]["image/svg+xml"]).encode()
    root = ET.fromstring(graph)
    nodes = [n for n in root.iter() if n.get("class")=="node"]
    edges = [n for n in root.iter() if n.get("class")=="edge"]
    assert len(nodes)==84 and len(edges)==83
    titles = [n.text.strip() for n in root.iter() if n.tag.endswith("}text")]
    assert titles.count("ConvolutionBackward0")==titles.count("MaxPool2DWithIndicesBackward0")==5
    assert titles.count("AddmmBackward0")==3 and "(1, 11)" in titles
    assert "(1.11.0)" in output(3) and "155/155" in output(25) and output(29).count("53/53")==4
    history = re.findall(r"Epoch \[(\d+)/10\]: Train loss: .*?Valid loss: ([\d.]+),acc: ([\d.]+)",output(25))
    assert [int(e) for e,*_ in history]==list(range(1,11))
    assert min(history,key=lambda a:float(a[1]))==max(history,key=lambda a:float(a[2]))==("9","1.1828","0.5944")
    assert [c[i]["execution_count"] for i in (25,27,29,30,32,33,34)]==[18,1,21,22,None,None,None]
    def png(data):
        with Image.open(BytesIO(data)) as im:
            im.load()
            return dict(sha256=sha(data),size=im.size)
    report(repository=src["commit"],files=fixed,course_sha256=sha(course),pdf=lecture.replace(" ","%20"),
           colab_link_only=colab,pages=49,fitz=fitz.VersionBind,rgb_width_620=renders,
           cells=len(c),source=[sha("".join(o["source"]).encode()) for o in c],
           execution={str(i):s["execution_count"] for i,s in enumerate(c) if s["cell_type"]=="code"},
           grid=png(grid),test_aug=png((SOURCE/"pic/testAug.png").read_bytes()),
           graph=dict(sha256=sha(graph),nodes=len(nodes),edges=len(edges)),
           stored_validation_by_epoch=history,stored_predictions_batches_per_view=[53]*4)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    main()
