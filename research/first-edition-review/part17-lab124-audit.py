"""Verify V2's nine source records and compare declared values with independently recomputed counts."""
from collections import Counter
from hashlib import sha256
from fractions import Fraction
import json
import math
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from part17_reader_zip import ROOT, digest, read, write

LAB=Path("labs/124-research-reporting")
ARCHIVE=ROOT/"docs/public"/LAB/"research-reporting-v2.zip"
EXPECTED="482a000c5fb09bb3cfd3219f06c22003ed891dd77dde407bdaf0aa15bcf04d71"
PY=[sys.executable,"-I","-S","-B","-X","utf8"]


def stage(root):
    assert digest(ARCHIVE)==EXPECTED
    changed=[]
    with ZipFile(ARCHIVE) as z:
        assert z.testzip() is None and len(z.namelist())==len(set(z.namelist()))==37
        inventory=json.loads(z.read("MANIFEST.json"))["files"]
        assert len(inventory)==36 and {r["path"] for r in inventory}|{"MANIFEST.json"}==set(z.namelist())
        for row in inventory:
            name=row["path"]
            target=(root/name).resolve()
            assert target.is_relative_to(root)
            target.parent.mkdir(parents=True,exist_ok=True)
            target.write_bytes(z.read(name))
            assert digest(target)==row["sha256"] and target.stat().st_size==row["bytes"]
            if row["source"] is None:
                assert name in ("START.txt","PACKAGE-SCOPE.txt","SOURCES.txt")
            elif digest(ROOT/name)!=row["sha256"]:
                changed.append(name)
        assert all(n.startswith("docs/") and n.endswith(".md") for n in changed)
    lab=root/LAB
    lock=read(lab/"source-lock-v1.json")
    assert len(lock["files"])==9
    for row in lock["files"]:
        assert (lab/row["path"]).read_bytes()==(ROOT/row["original"]).read_bytes()
        assert digest(lab/row["path"])==row["sha256"] and (lab/row["path"]).stat().st_size==row["bytes"]
    return lab,dict(members=37,changed=changed,archive=EXPECTED,sources=len(lock["files"]),
                    source_bytes=sum(f["bytes"] for f in lock["files"]),lock=digest(lab/"source-lock-v1.json"))


def check(lab):
    def cli(cases,out):
        return subprocess.run(PY+[lab/"reporting_v1.py","--out",out,"--cases",cases],capture_output=True,timeout=30)
    claims=lab/"claims-v1.json"
    out=lab/"first"
    assert cli(claims,out).returncode==0
    report=read(out/"report.json")
    assert report==read(lab/"results/mechanical-v1/report.json")
    status=Counter(row["numeric_status"] for row in report["claims"])
    assert status==dict(matched=10,mismatch=2,not_checked=1)
    assert all(row["semantic_status"]=="not_evaluated" for row in report["claims"])
    assert [c["id"] for c in report["claims"] if c["numeric_status"]=="mismatch"]==["C07","C10"]
    original={f.name:digest(f) for f in out.iterdir()}
    proc=cli(claims,out)
    assert proc.returncode and b"output exists" in proc.stderr
    assert {f.name:digest(f) for f in out.iterdir()}==original
    raw=list(map(json.loads,(lab/"evidence-v1/questions.jsonl").read_bytes().splitlines()))
    assert len(raw)==len({(r["question_id"],r["policy"]) for r in raw})==48
    evidence=read(lab/"evidence-v1/evidence.json")
    counts={}
    for split in ("all","confirmation"):
        values=[]
        for policy in ("atomic","adjacent"):
            rows=[r for r in raw if r["policy"]==policy and (split=="all" or r["split"]==split)]
            good=[r for r in rows if r["answerable"]]
            assert all(r["all_required"] is None and r["coverage"] is None for r in rows if not r["answerable"])
            values.extend([sum(set(r["required_ids"])<=set(r["retained_ids"]) for r in good),len(good)])
        x,n,y,m=values
        pp=100*(Fraction(y,m)-Fraction(x,n))
        fact=report["facts"][split+"_evidence_pp"]
        assert math.isclose(float(pp),fact["value"],rel_tol=0,abs_tol=1e-9)
        for i,(ref,expected) in enumerate(zip(fact["references"],values,strict=True)):
            prefix,name,index,key=ref["pointer"].split("/")
            row=evidence[name][int(index)]
            assert prefix=="" and name=="metrics" and ref["source"]=="evidence"
            assert row["split"]==split and row["policy"]==["atomic","adjacent"][i//2]
            assert key==["all_required_count","answerable"][i%2] and ref["value"]==row[key]==expected
        counts[split]=dict(values=values,exact_pp=str(pp))
    malformed={}
    def inspect(name,body,expected):
        path=lab/(name+".json")
        path.write_bytes(body)
        dest=lab/("check-"+name)
        proc=cli(path,dest)
        malformed[name]=dict(exit=proc.returncode,report_exists=(dest/"report.json").is_file(),
                             input_sha256=digest(path),stderr_sha256=sha256(proc.stderr).hexdigest())
        if expected is not None:
            assert (proc.returncode==0)==expected,name
    raw=claims.read_bytes()
    for name,extra,expected in [("duplicate",b'"schema":0,',False),("nan",b'"ignored":NaN,',False),
                                ("infinite",b'"ignored":Infinity,',False),("overflow_extra",b'"ignored":1e9999,',None)]:
        inspect(name,raw.replace(b"{",b"{"+extra,1),expected)
    body=read(claims)
    body["claims"][0]["probes"][0]["expected"]="EXPONENT"
    inspect("overflow_probe",json.dumps(body).replace('"EXPONENT"','1e9999').encode(),False)
    body=read(claims)
    body["claims"][0].pop("probes")
    inspect("no_field",json.dumps(body).encode(),False)
    source=lab/"evidence-v1/questions.jsonl"
    old=source.read_bytes()
    source.write_bytes(old+b" ")
    try:
        inspect("changed_record",raw,False)
    finally:
        source.write_bytes(old)
    return dict(original_files=original,counts=counts,numeric=dict(status),cases=malformed,
                semantics="not_evaluated",original_result_equal=True,existing_refused=True)


def changes(lab):
    tool="compare_claims.py"
    (lab/tool).write_bytes((ROOT/LAB/tool).read_bytes())
    target=lab/"variants"
    subprocess.run(PY+[lab/tool,"--out",target],capture_output=True,check=True,timeout=60)
    cases=read(target/"comparison.json")
    expected=["matched","matched","matched","matched","mismatch","matched","not_checked",
              "mismatch","matched","mismatch","matched","mismatch","mismatch"]
    assert [r["numeric_status"] for r in cases]==expected
    assert all(r["semantic_status"]=="not_evaluated" for r in cases)
    assert len(cases[0]["checks"])==4 and cases[1]["checks"]==cases[0]["checks"][-1:]
    assert cases[2]["checks"]==cases[3]["checks"]==cases[0]["checks"]
    assert cases[5]["text"]==cases[0]["text"] and cases[5]["checks"][-1]["fact"]=="confirmation_evidence_pp"
    assert type(cases[-1]["checks"][1]["expected"]) is int and cases[-1]["checks"][1]["actual"] is True
    for item in cases:
        folder=target/item["example"]
        assert digest(folder/"input.json")==item["cases_sha256"]==digest(folder/"result/claims-input.json")
        assert digest(folder/"result/reporting_v1.py")==digest(lab/"reporting_v1.py")
    before={f:digest(f) for f in target.rglob("*") if f.is_file()}
    refused=subprocess.run(PY+[lab/tool,"--out",target],capture_output=True,timeout=30)
    assert refused.returncode and b"FileExistsError" in refused.stderr
    assert before=={f:digest(f) for f in target.rglob("*") if f.is_file()}
    return dict(exercise=digest(lab/tool),comparison=digest(target/"comparison.json"),
                protected_files=len(before),examples=cases)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    with TemporaryDirectory() as temp:
        lab,receipt=stage(Path(temp).resolve())
        result=dict(receipt=receipt,audit=digest(Path(__file__)),baseline=check(lab),variations=changes(lab))
        print(result["baseline"]["numeric"],result["baseline"]["counts"])
        print({k:v["exit"] for k,v in result["baseline"]["cases"].items()})
        write(Path(__file__).with_suffix(".json"),result)
