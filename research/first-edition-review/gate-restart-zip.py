"""Create an independent CPU restart exercise without changing the frozen IndexPool v1 download."""
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from part17_reader_zip import HERE, ROOT, digest, read, write

LAB = ROOT / "labs/133-index-pool"
OUT = ROOT / "docs/public/labs/gate-restart/gate-restart.zip"
PREFIX = "gate-restart/"


def pack():
    proof = read(HERE / "gate-restart-cpu.json")
    assert proof["trainer"] == digest(LAB/"train.py")
    assert proof["program"] == digest(LAB/"restart.py")
    snapshot = {k:proof[k] for k in ("torch","cpu_threads","trainer","program")}
    snapshot["runs"] = [{k:r[k] for k in ("seed","validation","history_kept","history_forgotten","one_step_controls")}
                        for r in proof["runs"]]
    files = {"README.md":(LAB/"RESTART.md").read_bytes(),"train.py":(LAB/"train.py").read_bytes(),
             "restart.py":(LAB/"restart.py").read_bytes(),"LICENSE.md":(ROOT/"LICENSE.md").read_bytes(),
             "THIRD_PARTY_NOTICES.md":(ROOT/"THIRD_PARTY_NOTICES.md").read_bytes(),
             "observed.json":(json.dumps(snapshot,indent=2)+"\n").encode()}
    OUT.parent.mkdir(parents=True,exist_ok=True)
    import io
    buf=io.BytesIO()
    with ZipFile(buf,"w") as bundle:
        for name,raw in files.items():
            info=ZipInfo(PREFIX+name,(2026,12,13,0,0,0))
            info.create_system=3
            info.external_attr=0o100644<<16
            bundle.writestr(info,raw,compress_type=ZIP_DEFLATED,compresslevel=9)
    if OUT.exists():
        assert OUT.read_bytes()==buf.getvalue(), "Change the archive version first"
    else:
        with OUT.open("xb") as f:
            f.write(buf.getvalue())
    with ZipFile(OUT) as bundle:
        assert bundle.testzip() is None and bundle.namelist()==[PREFIX+k for k in files]
        for name,raw in files.items():
            assert bundle.read(PREFIX+name)==raw
    result=dict(archive=OUT.relative_to(ROOT/"docs/public").as_posix(),bytes=OUT.stat().st_size,sha256=digest(OUT),
                members={PREFIX+k:sha256(v).hexdigest() for k,v in files.items()},checker=digest(Path(__file__)))
    write(HERE/"gate-restart-zip.json",result)
    print(result["sha256"],result["bytes"])


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    pack()
