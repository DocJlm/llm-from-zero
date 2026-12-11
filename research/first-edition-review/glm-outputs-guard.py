"""Check unoptimized results and error paths in three revised GLM reader programs."""
from pathlib import Path
import json
from tempfile import TemporaryDirectory
import subprocess
import os
import sys
from part17_reader_zip import HERE, ROOT, digest, read, write

PY=ROOT/".venv-dense/Scripts/python.exe"
LABS=["labs/130-glmv-curriculum-sampling","labs/131-glm5-async-credit","labs/132-bebop-rejection"]


def run(folder, lab, code):
    number=int(Path(lab).name[:3])
    output=folder/("report.json" if number==130 else "report")
    source=ROOT/lab
    program=code/lab/"run.py"
    version=2 if number==131 else 1
    base=ROOT/"docs/public"/lab/f"cpu-reference-v{version}.json"
    def call(flags=(),changed=None,success=False,reason=None,target=output,environment=None):
        args=[str(PY),"-B","-X","utf8",*flags,str(program),"--out",str(target)]
        if changed is not None:
            f=folder/"changed.json"
            write(f,changed)
            args.extend(["--case",str(f)])
        env=dict(os.environ)
        env.pop("PYTHONOPTIMIZE",None)
        if environment:
            env.update(environment)
        r=subprocess.run(args,cwd=folder,capture_output=True,timeout=180,env=env)
        assert success==(r.returncode==0),r.stderr[-400:]
        if reason is not None:
            assert reason in r.stderr,r.stderr[-360:]
        return r.returncode
    for flag in ("-O","-OO"):
        call(flags=[flag],reason=b"without -O")
        assert not output.exists()
    call(environment={"PYTHONOPTIMIZE":"1"},reason=b"without -O")
    assert not output.exists()
    checks=[]
    if number==130:
        original=read(source/"case-v1.json")
        for k,v in (("observed_valid_fractions",["3/2"]),("observed_valid_fractions",["-1/4"]),
                    ("initial_expansion","0"),("target_valid_groups",True),("example_valid_probability","0"),
                    ("group_sizes",[True]),("ema_alpha","2")):
            call(changed=dict(original,**{k:v}),reason=b"error:")
            assert not output.exists()
            checks.append([k,v])
        for flags in (["-O"],["-OO"]):
            call(flags=flags,changed=dict(original,observed_valid_fractions=["3/2"]),reason=b"without -O")
            assert not output.exists()
        fixture=folder/"input.json"
        write(fixture,original)
        old=digest(fixture)
        call(target=fixture,reason=b"already exists")
        assert old==digest(fixture)
    call(success=True)
    path=output if number==130 else output/"results.json"
    assert digest(path)==digest(base),(lab,digest(path),digest(base))
    if number!=130:
        provenance=read(output/"provenance.json")
        assert provenance["script_sha256"]==digest(program) and provenance["results_sha256"]==digest(path)
    old=digest(path)
    call(reason=b"already exist")
    assert old==digest(path)
    return dict(script=digest(program),preserved_report=digest(path),optimized_rejections=3,
                prior_result_preserved=True,invalid_cases=checks)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    code=Path(sys.argv[1]).resolve() if len(sys.argv)==2 else ROOT
    rows={}
    for lab in LABS:
        with TemporaryDirectory() as tmp:
            rows[lab]=run(Path(tmp).resolve(),lab,code)
            print(lab,rows[lab]["preserved_report"],flush=True)
    if code==ROOT:
        write(Path(__file__).with_suffix(".json"),dict(checker=digest(Path(__file__)),checks=rows))
