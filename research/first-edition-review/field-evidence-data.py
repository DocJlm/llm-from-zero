"""Recheck frozen Lab85 and replay six decimal spellings from the chapter."""
from decimal import Decimal
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from part17_reader_zip import ROOT,HERE,digest,read,write

DOC=ROOT/"docs/zh-cn/course/15-applications/structured-output.md"
VUE=ROOT/"docs/.vitepress/theme/components/FieldEvidence.vue"
DATA=ROOT/"docs/.vitepress/theme/data/field-evidence.json"
MANIFEST=HERE/"part15-retrieval-bundle.json"
PACK=read(MANIFEST)
LAB="labs/85-structured-output"
STEM="research/first-edition-review/part15-structured-"
TOKENS=["4","4.0","4e0","4.0000000000000001","4.000000000000001","3.9999999999999999"]


def listing():
    return DOC.read_text("utf8").split("{#decimal-replay}",1)[1].split("```python\n",1)[1].split("```",1)[0]


def probes():
    sys.path.insert(0,str(ROOT/LAB))
    from validate import inspect_answer,load_sources
    _,task,validator,fixtures=load_sources(ROOT/LAB)
    example,=[r for r in fixtures if r["case_id"]=="F01"]
    source=example["raw_text"]
    key='"gradient":4,'
    assert source.count(key)==1 and example["protocol_event"]=="stop"
    assert source.encode()==(ROOT/LAB/"results/reference-v1/raw/F01.txt").read_bytes()
    rows=[]
    for token in TOKENS:
        raw=source.replace(key,'"gradient":'+token+',')
        result=inspect_answer(raw.encode(),"stop",validator,task)
        layers=result["layers"]
        assert all(r["status"]=="passed" for name,r in layers.items() if name not in ("business","human_review"))
        assert layers["human_review"]["status"]=="not_checked" and result["deliverable"] is False
        checks=layers["business"]["checks"]
        g,=[r for r in checks if r["name"]=="gradient"]
        assert len(checks)==5 and all(r["passed"] for r in checks if r!=g)
        usual=g["observed"]
        exact=json.loads(raw,parse_float=Decimal)["gradient"]
        equal=Fraction(token)==4
        assert Fraction(exact)==Fraction(token)
        passed=usual==4
        assert g["expected"]==4 and g["passed"]==passed and passed==(layers["business"]["status"]=="passed")
        assert result["application_state"]==("needs_human_review" if passed else "content_rejected")
        rows.append(dict(token=token,usual=repr(usual),exact=str(exact),passed=passed,equal=equal))
    assert [r["passed"] for r in rows]==[True,True,True,True,False,True]
    assert [r["equal"] for r in rows]==[True,True,True,False,False,False]
    return rows


def examples(archive):
    assert digest(archive)==PACK["sha256"]=="d21ddaeb85f5dab7e335cc8e3f6233fd9ef094b95f9d7827bfeef163e2ae07b2"
    with TemporaryDirectory() as d, ZipFile(archive) as z:
        root=Path(d)
        prefix="application-retrieval/"
        assert sorted(z.namelist())==sorted(prefix+name for name in PACK["members"])
        for path,h in PACK["members"].items():
            content=z.read(prefix+path)
            assert sha256(content).hexdigest()==h
            if not (path.startswith(LAB+"/") or path.startswith(STEM)):
                continue
            dest=(root/path).resolve()
            assert dest.is_relative_to(root.resolve()) and content==(ROOT/path).read_bytes()
            dest.parent.mkdir(parents=True,exist_ok=True)
            dest.write_bytes(content)

        def run(*args,stdlib=False):
            cmd=[sys.executable,"-B","-X","utf8"]+(["-S"] if stdlib else [])+list(args)
            result=subprocess.run(cmd,cwd=root,check=True,capture_output=True,timeout=45)
            return result.stdout.decode("utf8").splitlines(),result.stderr.decode("utf8")

        _,err=run("-m","unittest","discover","-s",LAB,"-p","test_validate.py","-v")
        assert err.strip().endswith("OK") and err.count(" ... ok")==6
        run(LAB+"/validate.py","--out","fresh")
        old=root/LAB/"results/reference-v1"
        ref,now=read(old/"report.json"),read(root/"fresh/report.json")
        for r in (ref,now):
            del r["created_utc"]
            assert r["environment"].pop("python")
        assert now==ref and now["case_count"]==29
        for a in ref["artifacts"]:
            assert digest(root/"fresh"/a["file"])==digest(old/a["file"])==a["sha256"]
        answers=json.loads("\n".join(run(STEM+"check.py")[0]))
        assert answers==read(root/(STEM+"record/checks.json")) and len(answers)==4
        script=root/"read_gradient.py"
        script.write_bytes(listing().encode())
        out=run(script.name,stdlib=True)[0]
        assert out==[" ".join(map(str,[r["token"],r["usual"],r["passed"],r["equal"]])) for r in probes()]
        line='json.loads(raw, parse_float=Decimal)["gradient"]'
        assert listing().count(line)==1
        script.write_bytes(listing().replace(line,'Decimal(usual)').encode())
        lost=run(script.name,stdlib=True)[0]
        assert [i for i,(a,b) in enumerate(zip(out,lost,strict=True)) if a!=b]==[3,5]
        assert all(s.split()[-2]==s.split()[-1] for s in lost)
        return dict(tests=6,cases=now["application_counts"],artifacts=len(ref["artifacts"]),
                    responses={k:v["state"] for k,v in answers.items()},output=out,after_float=lost)


if __name__=="__main__":
    assert __debug__
    rows=probes()
    results=examples(ROOT/PACK["archive"])
    write(DATA,rows)
    write(Path(__file__).with_suffix(".json"),dict(runner=digest(Path(__file__)),document=digest(DOC),
        vue=digest(VUE),data=digest(DATA),manifest=digest(MANIFEST),archive=PACK["sha256"],
        members=len(PACK["members"]),python=sys.version.split()[0],examples=results,
        scope="仅替换既有 F01 的 gradient 原文。核固定包、原检查器、29 条手写样例和四份历史响应。无新推理，未执行人工签核。"))
    print(results)
