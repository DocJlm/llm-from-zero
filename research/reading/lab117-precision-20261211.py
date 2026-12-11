"""Carry out the Lab117 assignment and one near-null input change without loosening either tolerance."""
from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from urllib.request import urlopen
from zipfile import ZipFile

ROOT=Path(__file__).resolve().parents[2]
LAB=Path("labs/117-replication-target")
CACHE=ROOT/".references/lab117-precision-20261211"


def h(p):
    return sha256(p.read_bytes()).hexdigest()


def read(p):
    return json.loads(p.read_bytes())


def call(cwd,*args,rc=0):
    command=[sys.executable,"-B","-X","utf8",*args]
    r=subprocess.run(command,cwd=cwd,capture_output=True,timeout=280)
    if r.returncode!=rc:
        raise RuntimeError(r.stdout[-250:]+r.stderr[-750:])
    return r


def patterns(case,inputs,tolerance):
    def dot(matrix,vec):
        return [sum(F(k)*v for k,v in zip(row,vec,strict=True)) for row in matrix]
    directions=[]
    for x in inputs["X"]:
        vec=list(map(F,x))
        inc=dot(inputs["B"],dot(inputs["A"],vec))
        directions.append([str(u) for u in inc])
    result={}
    for op in case["states"]:
        assert op["passed"]
        masks={}
        for test in case["sensitivity_controls"]:
            masks[test["reference_variant"]]="".join(str(int(any(
                abs(a-b)>tolerance["atol"]+tolerance["rtol"]*abs(b) for a,b in zip(actual,target,strict=True))))
                for actual,target in zip(op["output"],test["rounded_wrong_reference"],strict=True))
        result[op["operation"]]=masks
    return directions,result


def check(tmp):
    origins={}
    for slug,relative in [("main","117-replication-target/replication-target-v1.zip"),
                          ("challenge","linear-directions/linear-directions.zip")]:
        folder=tmp/slug
        file=tmp/(slug+".zip")
        with urlopen("http://127.0.0.1:4270/llm-from-zero/labs/"+relative,timeout=30) as response:
            file.write_bytes(response.read())
        assert h(file)==h(ROOT/"docs/public/labs"/relative)
        origins[slug]=h(file)
        with ZipFile(file) as z:
            assert z.testzip() is None
            assert all(folder in (folder/k).resolve().parents for k in z.namelist())
            z.extractall(folder)
        for name in ["replicate_v1.py","oracle_v1.py","protocol-v1.json","fetch_source_v1.py"]:
            assert h(next(folder.rglob(name)))==h(ROOT/LAB/name)
    folder=tmp/"main"
    challenge=next((tmp/"challenge").rglob("probe-null-direction.json"))
    assert h(challenge)==h(ROOT/LAB/challenge.name)
    test=call(folder,"-m","unittest","discover","-s",LAB,"-p","test_contract_v1.py","-v")
    assert b"Ran 6 tests" in test.stderr
    src=CACHE/"source"
    if not src.exists():
        call(folder,LAB/"fetch_source_v1.py","--output-dir",src)
    protocol=read(folder/LAB/"protocol-v1.json")
    assert h(src/"layers.py")==protocol["source"]["sha256"]==h(ROOT/".references/lab116-recheck/loralib-fixed.py")
    assert h(src/"LICENSE.md")=="c2cfccb812fe482101a8f04597dfc5a9991a6b2748266c47ac91b6a5aae15383"
    original=read(challenge)
    changed=read(challenge)
    changed["X"][2][2]="2.000001"
    extra=tmp/"near.json"
    extra.write_bytes((json.dumps(changed,indent=2)+"\n").encode())
    runs={}
    for name,fixture,code in [("default",folder/LAB/"fixture-v1.json",0),("challenge",challenge,0),("near",extra,2)]:
        dest=Path(tempfile.mkdtemp(dir=CACHE,prefix=name+"-"))/"run"
        cmd=[LAB/"replicate_v1.py","--layers",src/"layers.py","--fixture",fixture,"--output",dest]
        p=call(folder,*cmd,rc=code)
        report=read(dest/"report.json")
        assert report["execution_status"]=="completed" and report["passed"]==(code==0)
        assert report["runtime"]["matches_declared_torch_version"] and report["runtime"]["device"]=="cpu"
        assert len(report["cases"])==9
        assert all(c["passed"] and len(c["states"])==5 for c in report["cases"])
        overview=[]
        for case in report["cases"]:
            key=case["dtype"]
            signals,states=patterns(case,read(fixture),protocol["comparison"][key])
            overview.append(dict(dtype=key,zero=case["zero_b_control"],masks=states))
        if name=="default":
            saved=read(folder/LAB/"results/reference-v1/execution/report.json")
            assert report["cases"]==saved["cases"]
        if name=="challenge":
            assert report["cases"]==read(ROOT/"research/first-edition-review/part17-lab117/challenge.json")["cases"]
        if name!="default":
            for c in overview:
                expected="000" if c["zero"] or (name=="near" and c["dtype"]=="float32") else "001"
                assert all(all(mask==expected for mask in pair.values()) for pair in c["masks"].values()),c
        after=h(dest/"report.json")
        assert b"output_directory_already_exists" in call(folder,*cmd,rc=1).stderr and h(dest/"report.json")==after
        runs[name]=dict(summary=json.loads(p.stdout),exit=code,inputs=read(fixture)["X"],sha256=h(fixture),
                        location=dest.relative_to(ROOT).as_posix(),report=after,torch=report["runtime"]["torch"],
                        BAx_nonzero_B=signals,comparison=protocol["comparison"],states=overview,
                        sensitivity=report["sensitivity_control_contract_passed"])
        print(name,code,signals,flush=True)
    return dict(source=h(src/"layers.py"),license=h(src/"LICENSE.md"),checker=h(Path(__file__)),archives=origins,
                unit_tests=6,results=runs,scope="Pinned linear module only. The near-null input is an intended failed sensitivity control.")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    CACHE.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        outcome=check(Path(tmp).resolve())
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(outcome,indent=2)+"\n").encode())
