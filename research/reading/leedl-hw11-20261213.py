"""Check three independent homework links without executing notebook code or extracting datasets."""
import ast
from base64 import b64decode
from collections import Counter, defaultdict
from hashlib import sha1, sha256
from io import BytesIO
import json
from pathlib import Path
import platform
import re
from struct import unpack_from
from zipfile import ZipFile

import fitz
import numpy as np
from PIL import Image

root = Path(__file__).resolve().parents[2]
base = root/".references/datawhalechina/leedl-tutorial"
folder = "Homework/HW11_Adaptation/"
work = root/".references/leedl-adaptation-20261213"
manifests = root/"research/manifests"
course = root/".references/leedl-spm-fit-20261210/course.html"
slide_url = "https://speech.ee.ntu.edu.tw/~hylee/ml/ml2022-course-data/hw11_slides%20(ML2022).pdf"
colab = "https://colab.research.google.com/drive/"
links = {"syllabus":colab+"1N2MceW-Z8olOSQpF-TGvqBq83tRdMOzu",
         "slides":colab+"1gJEBIIa-HyIlrKf-QrhmUABAaPb4mrmf"}
dataset_url = "https://github.com/redxouls/ml2020spring-hw11-dataset/releases/download/v1.0.0/real_or_drawing.zip"


def h(b):
    return sha256(b).hexdigest()


def checked(path, expected):
    b = path.read_bytes()
    assert h(b) == expected, path
    return b


def src(x):
    return "".join(x["source"])


def compare_pages(a,b):
    left, right = fitz.open(stream=a,filetype="pdf"), fitz.open(stream=b,filetype="pdf")
    assert len(left) == len(right) == 27
    for doc in (left,right):
        assert links["slides"] in {x["uri"].split("?")[0] for x in doc[1].get_links()}
    changes = []
    pixel_hashes = []
    for i,(x,y) in enumerate(zip(left,right,strict=True),1):
        p,q = x.get_pixmap(),y.get_pixmap()
        assert (p.width,p.height) == (q.width,q.height)
        if p.samples != q.samples:
            changes.append(i)
        pixel_hashes.append([h(p.samples),h(q.samples)])
    assert changes == [25,26,27]
    return dict(pages_each=len(left),pymupdf=fitz.VersionBind,different_render=changes,
                rendered_rgb_list=h(json.dumps(pixel_hashes).encode()),fixed_sha256=h(a),
                course_sha256=h(b),course_url=slide_url)


def examine(cells, key):
    assert not src(cells[-1]).strip()
    train = ast.parse(src(cells[15]))
    assert ast.get_docstring(train.body[0])
    train.body[0].body.pop(0)
    def description(i):
        module = train if i==15 else ast.parse(src(cells[i]))
        return h(ast.dump(module).encode())
    outputs = {}
    images = {}
    for i,x in enumerate(cells):
        for entry in x.get("outputs",[]):
            if "image/png" in entry.get("data",{}):
                raw = b64decode("".join(entry["data"]["image/png"]))
                im = np.asarray(Image.open(BytesIO(raw)).convert("RGB"))
                outputs[i] = dict(png=h(raw),rgb=h(im.tobytes()),shape=list(im.shape))
                images[i] = im
    retained = "".join(cells[3]["outputs"][0]["text"])
    names = re.findall(r"real_or_drawing/(train|test)_data/\d/\d+\.bmp",retained)
    log = "".join(cells[15]["outputs"][0]["text"])
    epochs = re.findall(r"^epoch\s+(\d+): train D loss: ([-.\d]+), train F loss: ([-.\d]+), acc ([.\d]+)$",log,re.M)
    assert [int(x[0]) for x in epochs] == list(range(0 if key=="syllabus" else 200))
    stats = dict(rows=len(epochs),sha256=h(log.encode()))
    if epochs:
        stats.update(first=epochs[0],last=epochs[-1],columns=["epoch","D loss","F loss","source accuracy"])
        assert all(0<=float(e[3])<=1 and abs(float(e[3])*5000-round(float(e[3])*5000)) < 1e-8 for e in epochs)
    return dict(link=links.get(key),cells=len(cells),types=Counter(x["cell_type"] for x in cells),
                source_sha256=[h(src(x).encode()) for x in cells],empty_last=True,
                ast_without_train_docstring={i:description(i) for i in (11,13,15,17)},
                outputs=outputs,recorded_epochs=stats,retained_unzip_path_counts=dict(Counter(names))),images


def target_grid(im, fixed):
    # Read only the 28 x 28 sample centers in each plotted hand drawing, not axes or titles.
    def runs(mask):
        d = np.diff(np.r_[0,mask,0].astype(int))
        return list(zip(np.where(d==1)[0],np.where(d==-1)[0],strict=True))
    mask = (im!=255).any(axis=2)
    y,end = runs(mask.any(axis=1))[-1]
    bounds = runs(mask[y:end].any(axis=0))
    assert len(bounds)==10
    if fixed:
        assert (y,end)==(199,320) and all(b-a in (121,122) for a,b in bounds)
        offset,side = 1,118
    else:
        assert (y,end)==(7,93) and all(b-a in (86,87) for a,b in bounds)
        offset,side = 0,86
    pos = offset+np.floor((np.arange(28)+0.5)*side/28).astype(int)
    return np.stack([im[y+pos[:,None],x+pos[None,:],0] for x,_ in bounds])


def inspect_archive(images):
    file = work/"real_or_drawing.zip"
    digest = h(file.read_bytes())
    assert digest=="a684695a4c6cd587a202a5fb1e4c01dbf93545a7ff5ae29930c32540ecc9b4f4"
    grids = {k:target_grid(v[5],k=="fixed") for k,v in images.items()}
    lookup = defaultdict(list)
    for key,grid in grids.items():
        for j,im in enumerate(grid):
            lookup[im.tobytes()].append((key,j))
    hits = {k:[[] for _ in range(10)] for k in grids}
    counts = Counter()
    with ZipFile(file) as z:
        info = z.infolist()
        assert len({x.filename for x in info}) == len(info) == 105014
        assert sum(t.file_size for t in info) == 339750000
        for entry in info:
            if entry.is_dir():
                assert not z.read(entry)
                counts["directories"] += 1
                continue
            _,kind,label,filename = entry.filename.split("/")
            n = int(filename[:-4])
            if kind == "train_data":
                assert filename==f"{n}.bmp" and 0<=n<5000 and label==str(n//500)
                side=32
            else:
                assert kind=="test_data" and label=="0" and filename==f"{n:05d}.bmp" and 0<=n<100000
                side=28
            counts[kind]+=1
            raw=z.read(entry)  # verify each member's CRC
            assert raw[:2]==b"BM" and len(raw)==54+4*side**2 and unpack_from("<I",raw,10)[0]==54
            assert unpack_from("<iiHHI",raw,18)==(side,side,1,32,0)
            if side==28:
                assert raw[54::4]==raw[55::4]==raw[56::4]
                # Positive height denotes bottom-up rows. Compare the actual 784 bytes.
                pixels=np.frombuffer(raw,dtype=np.uint8,offset=54).reshape(28,28,4)[::-1,:,0].tobytes()
                for k,j in lookup.get(pixels,()):
                    hits[k][j].append(n)
    assert counts==dict(directories=14,train_data=5000,test_data=100000)
    assert hits["fixed"] == hits["syllabus"] and all(i in v for i,v in enumerate(hits["fixed"]))
    assert all(i not in v for i,v in enumerate(hits["slides"]))
    return dict(sha256=digest,bytes=file.stat().st_size,url=dataset_url,archive_counts=counts,
                bmp_bits=32,target_equal_color_channels=counts["test_data"],sample_center_matches=hits)


def main():
    s = json.loads((manifests/"datawhalechina--leedl-tutorial.json").read_bytes())
    assert s["commit"]=="42006a081f7bd9b977bd830cc6baa9c83b1dfa07"
    records = {}
    for x in s["files"]:
        path = x["path"]
        if path.startswith(folder) or path=="LICENSE":
            b = (base/path).read_bytes()
            assert len(b)==x["bytes"] and sha1(f"blob {len(b)}\0".encode()+b).hexdigest()==x["blob_sha"]
            records[path] = dict(bytes=len(b),sha256=h(b),git=x["blob_sha"])
    assert len(records)==8
    html=checked(course,"25fd1b5ef123366309dd71693aee48c3f3c3b7266b064360a6b86f2a3bd7cf7f").decode()
    assert links["syllabus"] in html and slide_url.replace("%20"," ") in html
    pdf=compare_pages((base/folder/"HW11-Adaptation.pdf").read_bytes(),
                      checked(work/"hw11.pdf","c9f14d1fd0fc874ff67fddf30eac38bbf9200d3e61e47412f2efb63aedf95886"))
    files={"fixed":(base/folder/"HW11-Adaptation.ipynb").read_bytes(),
           "syllabus":checked(work/"hw11.ipynb","8c0c701075800430a12adbed51a3d051e63fb4359d87236b7e56889968c5fe3c"),
           "slides":checked(work/"slides.ipynb","7cbb69413620b5ab3264b196fb91a1844f775917c00e230f96c75f08fd8438ac")}
    books,images={},{}
    for key,b in files.items():
        book,images[key] = examine(json.loads(b)["cells"],key)
        books[key] = dict(**book,sha256=h(b),bytes=len(b))
    assert [v["cells"] for v in books.values()]==[32,30,22]
    for i in (13,15,17):
        assert len({q["ast_without_train_docstring"][i] for q in books.values()})==1
    assert [i for i in (4,5,7) if np.array_equal(images["syllabus"][i],images["slides"][i])]==[4,7]
    archive=inspect_archive(images)
    output=dict(commit=s["commit"],driver=h(Path(__file__).read_bytes()),fixed_files=records,
                python=platform.python_version(),pdf=pdf,notebooks=books,archive=archive,
                scope="Local sources, output images, selected log fields and ZIP. No notebook execution or submission.")
    (manifests/(Path(__file__).stem+".json")).write_text(json.dumps(output,ensure_ascii=False,indent=2)+"\n",
                                                        encoding="utf8",newline="\n")
    print(archive)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    main()
