"""Check byte identity and exercise the room study in an empty directory."""
from pathlib import Path
from hashlib import sha256
from tempfile import TemporaryDirectory
import subprocess
import sys
from zipfile import ZipFile

from part17_reader_zip import HERE, ROOT, read, digest, write

ZIP = ROOT/"docs/public/labs/room-study/room-study.zip"
CODE = Path("labs/118-controlled-comparisons/room-study")
DATA = Path("research/reading/room-study-20261211")


def check(archive):
    expected = read(HERE/"room-study-bundle.json")
    assert digest(archive)==expected["sha256"]==digest(ZIP)
    with TemporaryDirectory() as tmp:
        dest = Path(tmp).resolve()
        with ZipFile(archive) as z:
            assert z.testzip() is None and len(z.namelist())==len(expected["members"])
            for key,h in expected["members"].items():
                assert dest in (dest/"room-study"/key).resolve().parents
                assert sha256(z.read("room-study/"+key)).hexdigest()==h
                if key!="START.txt":
                    assert h==digest(ROOT/key)
            z.extractall(dest)
        work = dest/"room-study"
        for line in (work/CODE/"SHA256SUMS.txt").read_text().splitlines():
            h,file=line.split("  ")
            assert digest(work/file)==h
        def run(*args, ok=True):
            response=subprocess.run([sys.executable,"-B","-X","utf8",*args],cwd=work,capture_output=True)
            assert (response.returncode==0)==ok,(args,response.stderr[-200:])
            if not ok:
                assert b"AssertionError" in response.stderr or b"RuntimeError: Enable assertions" in response.stderr, response.stderr[-320:]
            return response.stdout
        replay=CODE/"replay.py"
        snapshot=run(replay,"--json")
        assert b"Q01 P1 314" in run(replay)
        example=(work/CODE/"README.md").read_text("utf8").split("~~~python\n")[1].split("~~~")[0]
        assert b"'314' eos" in run("-c",example)
        run("research/first-edition-review/room-study-crosscheck.py")
        assert digest(work/DATA/"crosscheck.json")==digest(ROOT/DATA/"crosscheck.json")
        run("-O",replay,ok=False)
        tests=[]
        for path,src,dst in [(DATA/"confirmation.json",b"314",b"315"),
                            (DATA/"confirmation.json",b"Q02-01",b"Q02-10"),
                            (DATA/"freeze.json",b"Q01",b"Q13"),
                            (DATA/"development.json",b"613",b"614"),
                            (DATA/"preflight.json",b"limit",b"eos"),
                            (CODE/"cards.json",b"314",b"315"),
                            (CODE/"protocol.py",b"exercise.",b"exercise!")]:
            original=(work/path).read_bytes()
            assert src in original
            (work/path).write_bytes(original.replace(src,dst,1))
            run(replay,ok=False)
            tests.append([path.name,src.decode(),dst.decode()])
            (work/path).write_bytes(original)
        assert snapshot==run(replay,"--json")
        return dict(archive=expected["sha256"],members=len(expected["members"]),declined=tests,
                    declined_optimized=True,example="Q01-11",replay=sha256(snapshot).hexdigest(),
                    checker=digest(Path(__file__)))


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    result=check(ZIP)
    write(HERE/"room-study-guard.json",result)
    print(result)
