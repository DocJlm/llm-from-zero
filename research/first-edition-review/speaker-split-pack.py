"""Bind the offline exercise to the browser example and verify all reader commands."""
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

from part17_reader_zip import HERE, ROOT, digest, read, write

HOME = ROOT/"labs/10-evaluation"
SITE = ROOT/"docs/public/labs/speaker-split"
CHART = ROOT/"docs/.vitepress/theme/data/speaker-splits.json"
ZIP = SITE/"speaker-split.zip"
sys.path.insert(0,str(HOME))
import speaker_split as lab


def build():
    files = {"speaker-split/README.md":(HOME/"speaker-split.md").read_bytes(),
             "speaker-split/LICENSE.md":(ROOT/"LICENSE.md").read_bytes(),
             "speaker-split/THIRD_PARTY_NOTICES.md":(ROOT/"THIRD_PARTY_NOTICES.md").read_bytes()}
    for file in ("speaker_split.py","test_speaker_split.py"):
        files["speaker-split/"+file] = (HOME/file).read_bytes()
    content = BytesIO()
    with ZipFile(content,"w") as z:
        for name,raw in sorted(files.items()):
            entry = ZipInfo(name,(2026,12,13,0,0,0))
            entry.create_system = 3
            entry.external_attr = 0o100644<<16
            z.writestr(entry,raw,compress_type=ZIP_DEFLATED,compresslevel=9)
    runs = {str(seed):lab.compare(lab.EXAMPLE,seed,True) for seed in (1337,0)}
    clips = []
    for name,count in lab.EXAMPLE:
        speaker,chapter,line = map(int,name.split("-"))
        clips.append(dict(id=name,person=speaker,chapter=chapter,line=line,frames=count))
    chart = (json.dumps(dict(clips=clips,runs=runs),ensure_ascii=False,indent=2)+"\n").encode()
    return files,content.getvalue(),chart


def verify(create=False):
    files,raw,chart = build()
    assert build()==(files,raw,chart)
    sums = (sha256(raw).hexdigest()+"  "+ZIP.name+"\n").encode()
    if create:
        SITE.mkdir(parents=True,exist_ok=True)
        for path,content in ((CHART,chart),(ZIP,raw),(SITE/"SHA256SUMS.txt",sums)):
            if path.exists():
                assert path.read_bytes()==content,path
            else:
                with path.open("xb") as f:
                    f.write(content)
    assert CHART.read_bytes()==chart and ZIP.read_bytes()==raw
    assert (SITE/"SHA256SUMS.txt").read_bytes()==sums
    with ZipFile(ZIP) as z:
        assert z.namelist()==sorted(files) and z.testzip() is None
        for name,v in files.items():
            assert z.read(name)==v
    return dict(driver=digest(Path(__file__)),archive=digest(ZIP),bytes=len(raw),chart=digest(CHART),
                members={k:sha256(v).hexdigest() for k,v in files.items()})


def run(py,network):
    receipt = verify()
    info = read(ROOT/"research/manifests/leedl-hw2-20261213.json")
    assert info["lesson_program"]==digest(HOME/"speaker_split.py")
    with TemporaryDirectory(dir=ROOT/"tmp") as temp:
        base = Path(temp)/"分组 练习"
        with ZipFile(ZIP) as z:
            z.extractall(base)
        cwd = base/"speaker-split"
        def call(*args):
            return subprocess.run([str(py),"-B","-X","utf8",*args],cwd=cwd,env={**os.environ,"PYTHONNOUSERSITE":"1","PYTHONPATH":""},
                                  capture_output=True,timeout=160,check=True)
        receipt["python"] = call("-c","import platform;print(platform.python_version())").stdout.decode().strip()
        for seed,extra in ((1337,[]),(0,["--seed","0"])):
            observed = json.loads(call("speaker_split.py",*extra).stdout)
            assert observed.pop("source")=="example" and observed==read(CHART)["runs"][str(seed)]
        checks = call("test_speaker_split.py").stderr.decode("utf8")
        assert "Ran 6 tests" in checks and checks.strip().endswith("OK")
        receipt.update(default_seeds=[1337,0],offline_checks=6)
        if network:
            result = json.loads(call("speaker_split.py","--fetch").stdout)
            assert result.pop("source")=="libriphone-v1.0" and result==info["data"]["counts"]
            receipt.update(network=result,verified_bytes=sum(b-a for a,b,_ in lab.RANGES.values()))
    return receipt


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    if "--create" in sys.argv:
        print(verify(True))
    else:
        report = run(Path(sys.executable), "--fetch" in sys.argv)
        if "--fetch" in sys.argv:
            target = HERE/("speaker-split-python"+report["python"]+".json")
            if target.is_file():
                assert read(target)==report
            else:
                write(target,report)
        print(report["python"],report["archive"],report.get("verified_bytes","offline"))
