"""Run only the pinned BMES assignment block and two pure decoders on synthetic spans."""
import ast
from collections import Counter
from hashlib import sha1, sha256
from itertools import combinations
import json
from pathlib import Path
import sys
from textwrap import dedent

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT/".references/datawhalechina/base-llm"
MANIFEST = ROOT/"research/manifests/datawhalechina--base-llm.json"
INPUTS = {
    "docs/chapter8/02_data_processing.md": "52178534cbca51a0715ea939b030c30808584a66ca3c71abb220029140577284",
    "docs/chapter8/04_evaluation_and_prediction.md": "78e05ce7bd688c77488b64b6b18923f7e3cd64439e882360743a609283c5e8d9"}
TEXT = "青石桥北广场"


def load():
    manifest = json.loads(MANIFEST.read_bytes())
    paths = {s["path"]:s["blob_sha"] for s in manifest["files"]}
    details = {}
    for path,digest in INPUTS.items():
        data = (BASE/path).read_bytes()
        assert sha256(data).hexdigest()==digest
        oid = sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()
        assert oid==paths[path]
        details[path]=dict(blob=oid,sha256=digest,sha256_by_lines={})
    def block(path,first,last):
        raw=(BASE/path).read_text(encoding="utf8").splitlines()
        src=dedent("\n".join(raw[first-1:last]))+"\n"
        details[path]["sha256_by_lines"][f"{first}-{last}"]=sha256(src.encode()).hexdigest()
        return ast.parse(src,filename=path)
    train,predict = INPUTS
    build=compile(block(train,445,463),train,"exec")
    left,right=block(predict,69,104),block(predict,240,265)
    assert ast.dump(left)==ast.dump(right)
    decoders=[]
    allowed={"__builtins__":{"range":range,"len":len,"enumerate":enumerate}}
    for module in [left,right]:
        env={}
        exec(compile(module,predict,"exec"),allowed,env)
        decoders.append(env["_extract_entities"])
    def roundtrip(spans):
        items=[{"start_idx":start,"end_idx":end,"type":label} for start,end,label in spans]
        ctx={"record":{"entities":items},"tokens":list(TEXT)}
        exec(build,allowed,ctx)
        tags=ctx["tags"]
        one,two=[f(None,ctx["tokens"],tags) for f in decoders]
        assert one==two and all(e["text"]==TEXT[e["start"]:e["end"]] for e in one)
        decoded=sorted((e["start"],e["end"]-1,e["type"]) for e in one)
        return dict(tags=tags,closed_intervals=decoded)
    return details,roundtrip


def test():
    sources,replay=load()
    all_spans=[(i,j,t) for i in range(len(TEXT)) for j in range(i,len(TEXT)) for t in ("X","Y")]
    assert replay([])["closed_intervals"]==[]
    for span in all_spans:
        assert replay([span])["closed_intervals"]==[span]
    groups=Counter()
    witnesses={}
    for a,b in combinations(all_spans,2):
        if a[1]<b[0]:
            kind="adjacent" if a[1]+1==b[0] else "separated"
        elif a[:2]==b[:2]:
            kind="same_extent"
        elif a[0]==b[0] or a[1]>=b[1]:
            kind="contains"
        else:
            kind="crosses"
        groups[kind]+=1
        ab,ba=replay([a,b]),replay([b,a])
        if kind in ("adjacent","separated"):
            assert ab==ba and ab["closed_intervals"]==[a,b]
        else:
            assert ab["closed_intervals"]==[b] and ba["closed_intervals"]==[a]
        if (a,b) in [((0,2,"X"),(2,3,"Y")), ((0,2,"X"),(3,3,"Y")),
                     ((0,5,"X"),(1,2,"Y")), ((0,2,"X"),(0,2,"Y"))]:
            witnesses[kind]=dict(first=a,second=b,forward=ab,reverse=ba)
    disjoint=groups["adjacent"]+groups["separated"]
    assert len(all_spans)==42 and sum(groups.values())==861 and disjoint==280
    assert set(witnesses)=={"adjacent","contains","same_extent","crosses"}
    return dict(program=sha256(Path(__file__).read_bytes()).hexdigest(),source=sources,
                decoders_same_ast=True,synthetic_text=TEXT,singles=len(all_spans),pairs=sum(groups.values()),
                by_geometry=dict(sorted(groups.items())),order_invariant=disjoint,
                order_sensitive=sum(groups.values())-disjoint,examples=witnesses)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    result=test()
    contents=(json.dumps(result,ensure_ascii=False,indent=2)+"\n").encode()
    receipt=Path(__file__).with_suffix(".json")
    if sys.argv[1:]==["--write"]:
        receipt.write_bytes(contents)
    else:
        assert not sys.argv[1:] and contents==receipt.read_bytes()
    print(result["by_geometry"],result["examples"]["crosses"],sha256(contents).hexdigest())
