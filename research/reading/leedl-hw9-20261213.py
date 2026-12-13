"""Inventory the fixed PDF and plots, and re-count the rounded cells of the last heatmap."""
import ast
from base64 import b64decode
from io import BytesIO
from statistics import mean

import fitz
from PIL import Image

from hashlib import sha1, sha256
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT/"research/manifests"
SOURCE = ROOT/".references/datawhalechina/leedl-tutorial/Homework/HW9_ExplainableAI"
NB = SOURCE/"HW09-ExplainableAI.ipynb"


def sha(data):
    return sha256(data).hexdigest()


def cells():
    raw = NB.read_bytes()
    assert sha(raw)=="701db96a06d6641debc440106cee92703b6d801ead5c5af210ec5e26ed6ff950"
    c = json.loads(raw)["cells"]
    assert len(c)==62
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


def matrix():
    # Manual reading of the upper triangle of the fixed PNG, in its original row order.
    rows = [[85,69,86,86,31,57,79,68,57],
            [62,86,89,34,60,76,71,61],
            [66,73,72,82,55,75,74],
            [85,36,60,77,69,62],
            [39,65,69,70,63],
            [84,33,65,72],
            [59,85,89],
            [74,67],
            [90]]
    grid = [[100]*10 for _ in range(10)]
    groups = [[],[],[]]
    for i,rest in enumerate(rows):
        assert len(rest)==9-i
        for j,value in enumerate(rest,i+1):
            grid[i][j] = grid[j][i] = value
            groups[i//5+j//5].append(value)
    nearest = []
    for i,row in enumerate(grid):
        m = max(v for j,v in enumerate(row) if j!=i)
        ids = [j for j,v in enumerate(row) if j!=i and v==m]
        nearest.append(dict(row=i,other=ids,similarity=m/100))
    return dict(upper_triangle_hundredths=rows,order=["fruit","between","company"],
                n=[len(g) for g in groups],means=[mean(g)/100 for g in groups],nearest=nearest)


def main():
    src = json.loads((OUT/"datawhalechina--leedl-tutorial.json").read_bytes())
    assert src["commit"]=="42006a081f7bd9b977bd830cc6baa9c83b1dfa07"
    fixed = {}
    for row in src["files"]:
        name = row["path"]
        if name.startswith("Homework/HW9_ExplainableAI/"):
            raw = (SOURCE.parents[1]/name).read_bytes()
            assert len(raw)==row["bytes"] and sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()==row["blob_sha"]
            fixed[name] = dict(bytes=len(raw),sha256=sha(raw),git_blob=row["blob_sha"])
    assert len(fixed)==2
    course = (ROOT/".references/leedl-spm-fit-20261210/course.html").read_bytes()
    assert sha(course)=="25fd1b5ef123366309dd71693aee48c3f3c3b7266b064360a6b86f2a3bd7cf7f"
    lecture = "https://speech.ee.ntu.edu.tw/~hylee/ml/ml2022-course-data/Machine Learning HW9.pdf"
    colab = "https://colab.research.google.com/drive/1DvQX9apokZHZNfZeG7brJS6XbsGpPFYU?usp=sharing"
    assert lecture in course.decode() and colab in course.decode()
    pdf = (SOURCE/"HW09.pdf").read_bytes()
    assert pdf==(ROOT/".references/leedl-classification-20261213/class-9.pdf").read_bytes()
    with fitz.open(stream=pdf,filetype="pdf") as deck:
        assert len(deck)==20 and any(link.get("uri")==colab for link in deck[18].get_links())
        renders = [sha(p.get_pixmap(matrix=fitz.Matrix(620/p.rect.width,620/p.rect.width)).samples) for p in deck]
    c = cells()
    images = []
    for i,cell in enumerate(c):
        for n,o in enumerate(cell.get("outputs",[])):
            if "image/png" in o.get("data",{}):
                raw = b64decode("".join(o["data"]["image/png"]))
                with Image.open(BytesIO(raw)) as im:
                    im.load()
                    images.append(dict(cell=i,output=n,sha256=sha(raw),size=im.size))
                    if i==59:
                        assert im.size==(1140,808)
                        # Sample inside the colored squares, away from text. Check the symmetry
                        # and agreement between ordering by labels and ordering by the color bar.
                        grid = matrix()["upper_triangle_hundredths"]
                        def rgb(i,j):
                            return im.getpixel((int(277+74.4*j),int(38+74.4*i)))[:3]
                        shades = [im.getpixel((1070,y))[:3] for y in range(19,786)]
                        orders = []
                        for a,row in enumerate(grid):
                            for b,value in enumerate(row,a+1):
                                color = rgb(a,b)
                                assert color==rgb(b,a)
                                rank = min(range(len(shades)),key=lambda k:sum((x-y)**2 for x,y in zip(color,shades[k])))
                                orders.append((value,rank))
                        assert all(r>=s for v,r in orders for w,s in orders if v+1<w)
    assert [o["cell"] for o in images]==[16,18,22,24,28,29,32]+[50]*12+[59]
    assert all(not c[i]["source"] for i in (60,61))
    assert ast.literal_eval(ast.parse("".join(c[47]["source"])).body[0].value)==1
    report(repository=src["commit"],files=fixed,course_sha256=sha(course),pdf=lecture.replace(" ","%20"),
           colab_link_only=colab,pages=20,fitz=fitz.VersionBind,rgb_width_620=renders,
           cells=len(c),source=[sha("".join(o["source"]).encode()) for o in c],
           images=images,rounded_similarity_observation=matrix())


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    main()
