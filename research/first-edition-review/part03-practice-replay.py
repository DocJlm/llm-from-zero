"""Re-run every documented command in the frozen six-lab reader ZIP."""
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import numpy as np

from part17_reader_zip import HERE, ROOT, digest, read, write


def check():
    baseline = read(HERE/"math-reader-bundle.json")
    archive = ROOT/baseline["file"]
    assert digest(archive)==baseline["sha256"] and np.__version__==baseline["numpy"]
    commands=[]
    with TemporaryDirectory(prefix="第三编基础 实跑 ") as tmp,ZipFile(archive) as bundle:
        assert bundle.testzip() is None
        bundle.extractall(tmp)
        folder=Path(tmp)/"math-ml-v1"
        for name, expected in baseline["members"].items():
            assert digest(folder/name)==expected,name
        for previous in baseline["commands"]:
            args=previous["args"]
            result=subprocess.run([sys.executable,"-B","-X","utf8",*args],cwd=folder,encoding="utf8",
                                  capture_output=True,check=True,timeout=90)
            assert result.stdout==previous["stdout"],args
            checked=0
            if "tests" in previous:
                checked=int(re.search(r"Ran (\d+) tests?",result.stderr)[1])
                assert checked==previous["tests"] and result.stderr.strip().endswith("OK")
            commands.append(dict(args=args,tests=checked,stdout_matched=True))
        cmd=[sys.executable,"-B","-X","utf8","labs/10-evaluation/split_grid.py"]
        rows=json.loads(subprocess.check_output([*cmd,"--json"],cwd=folder))
        assert rows==baseline["cases"]
        for invalid in baseline["invalid_cli"]:
            proc=subprocess.run([*cmd,"--case",invalid],cwd=folder,capture_output=True)
            assert proc.returncode==2 and not proc.stdout
    return dict(python=sys.version.split()[0],numpy=np.__version__,archive=digest(archive),
                reference=digest(HERE/"math-reader-bundle.json"),commands=commands,splits=len(rows),
                rejected_case_numbers=baseline["invalid_cli"],unit_tests=sum(c["tests"] for c in commands))


if __name__=="__main__":
    assert __debug__
    result=check()
    write(HERE/"part03-practice-replay.json",result)
    print(len(result["commands"]),result["unit_tests"],result["splits"])
