"""Verify lecture versions, four frozen ZIP ranges and the split used in HW2."""
from collections import Counter
from hashlib import sha1, sha256
from io import BytesIO
import json
from pathlib import Path
import random
import re
import struct
import sys
from urllib.request import Request, urlopen
from zipfile import ZipFile
import zlib

import fitz

ROOT = Path(__file__).resolve().parents[2]
HERE = ROOT/"research/manifests"
LOCAL = ROOT/".references/datawhalechina/leedl-tutorial"
WORK = ROOT/".references/leedl-classification-20261213"
COURSE = ROOT/".references/leedl-spm-fit-20261210/course.html"
sys.path.insert(0,str(ROOT/"labs/10-evaluation"))
import speaker_split as lab

PARTS = {
    "head": (0,597215,"0cfbbae7abfbdb838a38112ace04ae97dcb7f5611895bdae006453f1eb6f36d2"),
    "tail": (477688794,478737370,"1a8af1a2ea9a7f197339f8c1f40f54ac27c9e75a84131af4b322639f0ba29d5e"),
    "test-sample": (598059,838466,"c0f0ec7cfae358d54818aeda0af1956f0365db7c54184008138982228c137116"),
    "train-sample": (94399126,94790033,"d106a6c1b64cc99974d7e5efc4ef3faaee794ba017669ad9563dcfddd870c271"),
}


def sha(data):
    return sha256(data).hexdigest()


def source():
    manifest = json.loads((HERE/"datawhalechina--leedl-tutorial.json").read_bytes())
    assert manifest["commit"]=="42006a081f7bd9b977bd830cc6baa9c83b1dfa07"
    docs = {}
    for row in manifest["files"]:
        name = row["path"]
        if not name.startswith("Homework/HW2_Classification/"):
            continue
        raw = (LOCAL/name).read_bytes()
        assert sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()==row["blob_sha"]
        docs[name] = dict(bytes=len(raw),sha256=sha(raw),git_blob=row["blob_sha"])
        if name.endswith(".ipynb"):
            cells = json.loads(raw)["cells"]
        if name.endswith(".pdf"):
            fixed = raw
    assert len(docs)==5 and len(cells)==35
    course = COURSE.read_bytes()
    assert sha(course)=="25fd1b5ef123366309dd71693aee48c3f3c3b7266b064360a6b86f2a3bd7cf7f"
    link = "https://speech.ee.ntu.edu.tw/~hylee/ml/ml2022-course-data/hw2_slides 2022.pdf"
    assert link in course.decode()
    campus = (WORK/"class-2.pdf").read_bytes()
    assert sha(campus)=="539c48bae589c2b7f9e8704f528e6679b9e475a1b3859097a6f0cba57f483302"
    assert len(campus)==len(fixed)==828016
    with fitz.open(stream=fixed,filetype="pdf") as a, fitz.open(stream=campus,filetype="pdf") as b:
        assert len(a)==len(b)==25
        changed_text,changed_render = [],[]
        for n,(p,q) in enumerate(zip(a,b,strict=True),1):
            if p.get_text()!=q.get_text():
                changed_text.append(n)
            if p.get_pixmap().samples!=q.get_pixmap().samples:
                changed_render.append(n)
            get = lambda page:[(t.get("uri"),tuple(t["from"])) for t in page.get_links()]
            assert get(p)==get(q)
        assert changed_text==changed_render==[19,25]
        assert "4268" in a[9].get_text() and "4268" in b[9].get_text()
    assert "train_val_seed=1337" in "".join(cells[8]["source"])
    assert lab.SOURCE in "".join(cells[4]["source"])
    output = lambda n:"".join("".join(o.get("text",[])) for o in cells[n]["outputs"])
    assert all(k in output(20) for k in ["3428","858","2116368, 39","527790, 39"])
    assert "646268, 39" in output(28) and "1078" in output(28)
    return dict(commit=manifest["commit"],files=docs,cells=len(cells),course_sha256=sha(course),
                campus_pdf=link.replace(" ","%20"),campus_pdf_sha256=sha(campus),pymupdf=fitz.VersionBind,
                different_render=changed_render,different_text=changed_text,slide_10_train=4268)


def part(name):
    a,b,h = PARTS[name]
    path = WORK/("libriphone."+name)
    if not path.is_file() and "--fetch" in sys.argv:
        request = Request(lab.SOURCE,headers={"Range":f"bytes={a}-{b-1}","Accept-Encoding":"identity"})
        with urlopen(request,timeout=45) as res:
            assert res.status==206 and res.headers["Content-Range"]==f"bytes {a}-{b-1}/{lab.SIZE}"
            raw = res.read(b-a+1)
        assert len(raw)==b-a and sha(raw)==h
        with path.open("xb") as out:
            out.write(raw)
    data = path.read_bytes()
    assert len(data)==b-a and sha(data)==h
    return data


def entry(item,data,begin):
    offset = item.header_offset+PARTS["tail"][0]-begin
    assert offset>=0 and data[offset:offset+4]==b"PK\x03\x04" and item.compress_type==8
    n,e = struct.unpack_from("<HH",data,offset+26)
    assert data[offset+30:offset+30+n].decode()==item.filename
    start = offset+30+n+e
    raw = zlib.decompress(data[start:start+item.compress_size],-15)
    assert len(raw)==item.file_size and zlib.crc32(raw)==item.CRC
    return raw


def inventory():
    head,tail = part("head"),part("tail")
    for name,(start,stop,h) in lab.RANGES.items():
        piece = head[start:stop] if name=="text" else tail[start-lab.SIZE:]
        assert len(piece)==stop-start and sha(piece)==h
    with ZipFile(BytesIO(tail)) as z:
        assert z.namelist()==list(dict.fromkeys(z.namelist()))
        def lines(name):
            return entry(z.getinfo(f"libriphone/{name}.txt"),head,0).decode().splitlines()
        train,test = lines("train_split"),lines("test_split")
        labels = {}
        classes = Counter()
        for line in lines("train_labels"):
            name,*ids = line.split()
            assert name not in labels
            labels[name] = len(ids)
            classes.update(map(int,ids))
        assert set(classes)==set(range(41)) and len(labels)==len(train)==4286
        assert set(train)==labels.keys() and len(test)==len(set(test))==1078 and set(train).isdisjoint(test)
        assert sum(labels.values())==2644158
        info = {}
        for split,names in (("train",train),("test",test)):
            members = [q for q in z.infolist() if q.filename.startswith(f"libriphone/feat/{split}/")
                       and q.filename.endswith(".pt")]
            assert len(members)==len(names) and {Path(q.filename).stem for q in members}==set(names)
            assert all(re.fullmatch(r"\d+-\d+-\d+",n) for n in names)
            # Cross-check a size pattern, not the full tensor contents or the individual test labels.
            overheads = [q.file_size-156*labels[Path(q.filename).stem] for q in members] if split=="train" else []
            if overheads:
                assert set(overheads)==set(range(687,748,4))
            inferred = [(q.file_size-687)//156 for q in members]
            assert {q.file_size-n*156 for q,n in zip(members,inferred,strict=True)}==set(range(687,748,4))
            key = split+"-sample"
            raw = part(key)
            lengths = []
            for item,frames in zip(members[:3],inferred[:3],strict=True):
                packet = entry(item,raw,PARTS[key][0])
                with ZipFile(BytesIO(packet)) as inner:
                    assert inner.getinfo("archive/data/0").file_size==156*frames
                    lengths.append(frames)
            assert sum(inferred)==(2644158 if split=="train" else 646268)
            info[split] = dict(count=len(names),estimated_frames_from_zip_sizes=sum(inferred),
                               inspected_three_data_sizes_in_frames=lengths,
                               unique_speaker_ids=len(set(map(lab.speaker,names))))
    result = lab.compare([(n,labels[n]) for n in train])
    order = train.copy()
    random.Random(1337).shuffle(order)
    ta,va = order[:3428],order[3428:]
    def overlap(left,right):
        def groups(items,level):
            return {tuple(t.split("-")[:level]) for t in items}
        return [len(groups(left,n)&groups(right,n)) for n in (1,2,3)]
    assert overlap(ta,va)==[227,373,0]
    assert sum(labels[q] for q in ta)==2116368 and sum(labels[q] for q in va)==527790
    pairs = set(map(lab.chapter,ta))
    matched = [n for n in va if lab.chapter(n) in pairs]
    assert len(matched)==846 and sum(labels[q] for q in matched)==519149
    assert result["by_speaker"]["validation"]==dict(utterances=797,speakers=50,frames=504607)
    assert result["by_utterance"]["known_speaker_utterances"]==858
    return dict(source=lab.SOURCE,size=lab.SIZE,parts=PARTS,received=sum(b-a for a,b,_ in PARTS.values()),
                feature_members=info,labels=dict(classes=len(classes),min_length=min(labels.values()),max_length=max(labels.values())),
                counts=result,overlap_order=["speaker","speaker and chapter","utterance"],
                train_validation=overlap(ta,va),train_test=overlap(ta,test),matched_chapter_frames=519149,
                shuffled_ids_sha256=sha("\n".join(order).encode()))


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    report = dict(source=source(),data=inventory(),driver=sha(Path(__file__).read_bytes()),
                  lesson_program=sha(Path(lab.__file__).read_bytes()),python=sys.version.split()[0])
    path = HERE/"leedl-hw2-20261213.json"
    raw = (json.dumps(report,indent=2)+"\n").encode()
    if path.exists():
        assert path.read_bytes()==raw
    else:
        with path.open("xb") as out:
            out.write(raw)
    print(report["data"]["counts"])
