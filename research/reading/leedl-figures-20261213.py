"""Reconcile the printed errata, homework picture paths and retained image outputs for one fixed source."""
from base64 import b64decode
from collections import Counter
from hashlib import sha1,sha256
from io import BytesIO
from itertools import product
import json
from math import isclose,sqrt
from pathlib import Path,PurePosixPath
import re
from PIL import Image


root=Path(__file__).resolve().parents[2]
manifest=root/"research/manifests"
spec=json.loads((manifest/"datawhalechina--leedl-tutorial.json").read_bytes())
upstream=root/".references/datawhalechina/leedl-tutorial"
files={x["path"]:x for x in spec["files"]}


def h(b):
    return sha256(b).hexdigest()


def blob(name):
    b=(upstream/name).read_bytes()
    assert len(b)==files[name]["bytes"] and sha1(f"blob {len(b)}\0".encode()+b).hexdigest()==files[name]["blob_sha"]
    return b


def image(name):
    b=blob(name)
    with Image.open(BytesIO(b)) as im:
        w,hgt=im.size
        im.verify()
    return dict(path=name,git=files[name]["blob_sha"],sha256=h(b),pixels=[w,hgt])


def errata():
    md=blob("docs/errata.md")
    rows=[]
    for i,line in enumerate(md.decode().splitlines(),1):
        match=re.search(r"!\[.*?\]\((res/[^ ]+\.png) ",line)
        if match:
            rows.append(dict(line=i,**image("docs/"+match[1])))
    unique={r["path"] for r in rows}
    assert unique=={k for k in files if k.startswith("docs/res/")} and len(unique)==len(rows)==11
    return dict(sha256=h(md),images=rows)


def homework():
    md=blob("Homework/readme.md")
    refs=re.findall(r"\[\[(Code|Slide)\]\]\(([^)]+)\)",md.decode())
    paths=[url.split("/master/")[1] for _,url in refs]
    assert len(set(paths))==len(paths)==30 and set(paths)<=files.keys()
    out=[url for _,url in refs if not url.startswith("https://github.com/datawhalechina/leedl-tutorial/")]
    assert len(out)==1 and "/HW5_seq2seq/" in out[0]
    media={k for k in files if k.startswith("Homework/") and k.endswith((".jpg",".png"))}
    actual=[]
    links=[]
    outputs=[]
    books=[]
    for key in sorted(files):
        if not key.endswith(".ipynb"):
            continue
        raw=blob(key)
        cells=json.loads(raw.decode("utf-8-sig"))["cells"]
        p=PurePosixPath(key).parent
        books.append(dict(path=key,sha256=h(raw),cells=len(cells)))
        for i,c in enumerate(cells):
            assert not c.get("attachments")
            if c["cell_type"]=="markdown":
                for a,b in re.findall(r'!\[.*?\]\((.*?)\)|<img [^>]*src="([^"]+)"',"".join(c["source"])):
                    shown=a or b
                    ref=dict(book=key,cell=i,shown=shown)
                    if not shown.startswith("./"):
                        links.append(ref)
                        continue
                    dest=(p/shown).as_posix()
                    if dest in media:
                        found=dest
                    else:
                        found,=[s for s in media if s.startswith(str(p)+"/") and
                                PurePosixPath(s).name.casefold()==PurePosixPath(dest).name.casefold()]
                    actual.append(dict(**ref,exact=dest==found,**image(found)))
            for j,o in enumerate(c.get("outputs",[])):
                for mime,parts in o.get("data",{}).items():
                    if not mime.startswith("image/"):
                        continue
                    assert mime in {"image/png","image/svg+xml"}
                    payload="".join(parts)
                    data=b64decode(payload) if mime=="image/png" else payload.encode()
                    if mime=="image/png":
                        Image.open(BytesIO(data)).verify()
                    else:
                        assert b"<svg" in data
                    outputs.append(dict(book=key,cell=i,output=j,mime=mime,sha256=h(data)))
    assert {a["path"] for a in actual}==media and len(actual)==14 and sum(not x["exact"] for x in actual)==3
    assert len(books)==17 and Counter(x["mime"] for x in outputs)=={"image/png":46,"image/svg+xml":1}
    return dict(index=h(md),indexed_paths=paths,external_repo=out,books=books,local=actual,other_refs=links,
                retained_images=outputs,scope="References and output bytes only. For actual visual notes see the companion record.")


def diagrams():
    # Numbers transcribed from the two 3 x 3 filters and the two response panels on figure 4.27.
    filters=[[-1,1,-1]*3,[-1,1,-1]*3]
    def response(kernel,x):
        return sum(a*b for a,b in zip(kernel,x,strict=True))
    totals=Counter()
    for x in product((0,1),repeat=9):
        left,right=[response(k,x) for k in filters]
        assert left==right
        totals[left]+=1
    orange=[3,-1,-3,-1, -3,-1,0,-3, -3,-3,0,1, 3,-2,-2,-1]
    blue=[-1,-1,-1,-1, -1,-1,-2,1, -1,-1,-2,1, -1,0,-4,3]
    diffs=[a-b for a,b in zip(orange,blue)]
    def pool(x):
        return [max(x[i+j] for j in (0,1,4,5)) for i in (0,2,8,10)]
    assert pool(orange)==[3,0,3,1] and pool(blue)==[-1,1,0,3]
    assert len(diffs)-diffs.count(0)==12 and len(set(diffs))>1
    # Figure 3.27 uses RMS of all gradients so far, not the square root of their sum of squares.
    rms=[]
    for n in (1,2,4,16):
        g=2
        s=n*g*g
        by_mean=g/sqrt(s/n)
        by_sum=g/sqrt(s)
        assert isclose(by_mean/by_sum,sqrt(n))
        rms.append(dict(count=n,mean_scale_step=by_mean,sum_scale_step=by_sum))
    decoded=["机","气","学","习"]
    provided=["BOS","器","气","学"]
    shifted=["BOS"]+decoded[:-1]
    assert [i for i,(x,y) in enumerate(zip(provided,shifted)) if x!=y]==[1]
    return dict(same_filters=dict(binary_inputs=sum(totals.values()),response_histogram=dict(sorted(totals.items())),
                mismatched_cells=12,distinct_differences=sorted(set(diffs)),max_pooled=[pool(orange),pool(blue)]),
                fixed_gradient_steps=rms,feedback=dict(outputs=decoded,displayed_inputs=provided,shifted_inputs=shifted))


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    assert spec["commit"]=="42006a081f7bd9b977bd830cc6baa9c83b1dfa07"
    result=dict(commit=spec["commit"],driver=h(Path(__file__).read_bytes()),errata=errata(),
                homework=homework(),checks=diagrams())
    (manifest/(Path(__file__).stem+".json")).write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",
                                                        encoding="utf8",newline="\n")
    hw=result["homework"]
    print(len(result["errata"]["images"]),len(hw["local"]),len(hw["other_refs"]),len(hw["retained_images"]))
    print(result["checks"])
