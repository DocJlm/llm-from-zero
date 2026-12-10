"""Run the existing Lab56 reader commands from the actual Chapter 10 download."""
from argparse import ArgumentParser
from io import BytesIO
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from zipfile import ZipFile

from part17_reader_zip import HERE, ROOT, digest, read, write

PACKAGE = "labs/finetuning-experiments/finetuning-experiments.zip"
MEMBERS = "finetuning-experiments/labs/56-distillation/"


def verify(cpu, origin):
    with urlopen(origin+"/llm-from-zero/"+PACKAGE,timeout=60) as response:
        raw=response.read()
        assert response.status==200 and raw==(ROOT/"docs/public"/PACKAGE).read_bytes()
    with TemporaryDirectory() as directory, ZipFile(BytesIO(raw)) as archive:
        lab = Path(directory)/"lab56"
        files = {}
        assert archive.testzip() is None
        for name in archive.namelist():
            if name.startswith(MEMBERS):
                rel = name.removeprefix(MEMBERS)
                path = (lab/rel).resolve()
                assert path.is_relative_to(lab) and not path.exists()
                path.parent.mkdir(parents=True,exist_ok=True)
                content=archive.read(name)
                assert content==(ROOT/"labs/56-distillation"/rel).read_bytes()
                path.write_bytes(content)
                files[rel]=digest(path)
        assert len(files)==9
        def run(*args):
            task=subprocess.run([str(cpu),"-B","-X","utf8",*args],cwd=lab,capture_output=True,timeout=1200)
            if task.returncode:
                raise RuntimeError(task.stderr.decode("utf8","replace")[-2500:])
            return json.loads(task.stdout)
        fresh = lab/"trial/report.json"
        measured = run("run_lab.py","--output","trial")
        checks = run("checks.py")
        repeat = run("verify_saved.py","trial/report.json")
        assert repeat["report_sha256"]==digest(fresh)
        assert measured["updates"]==6 and measured["FD_coordinates"]==448
        old = read(lab/"outputs/cpu-formal-v1/report.json")
        new = read(fresh)
        # Count every scalar comparison, keeping runtime strings separate from model values.
        differences = []
        numeric_count = 0
        largest = 0.0
        def compare(a,b,path):
            nonlocal numeric_count,largest
            assert type(a) is type(b),path
            if isinstance(a,dict):
                assert a.keys()==b.keys(),path
                for key in a: compare(a[key],b[key],path+"."+key)
            elif isinstance(a,list):
                assert len(a)==len(b),path
                for i,(x,y) in enumerate(zip(a,b,strict=True)): compare(x,y,f"{path}[{i}]")
            elif type(a) in (int,float):
                numeric_count+=1
                largest=max(largest,abs(a-b))
            elif a!=b:
                differences.append(dict(path=path,archived=a,local=b))
        compare(old,new,"report")
        assert all(x["path"] in ("report.identity.python","report.identity.torch") for x in differences)
        assert largest<1e-10
        return dict(archive=PACKAGE,archive_sha256=digest(ROOT/"docs/public"/PACKAGE),members=files,
                    run={k:v for k,v in measured.items() if k!="output"},checks=checks,replay=repeat,
                    runtime_fields_changed=differences,numeric_leaves=numeric_count,
                    maximum_numeric_difference_from_archive=largest,counts=new["counts"])


if __name__=="__main__":
    assert __debug__
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("cpu",type=Path)
    parser.add_argument("--origin",default="http://127.0.0.1:4270")
    args=parser.parse_args()
    result=verify(args.cpu.resolve(strict=True),args.origin)
    write(HERE/"r1-distillation-replay.json",result)
    print(result["run"],result["checks"],result["runtime_fields_changed"],result["maximum_numeric_difference_from_archive"])
