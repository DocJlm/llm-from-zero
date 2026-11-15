"""Create deterministic reader ZIPs and verify every member against the source bytes."""
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[2]


def pack(bundle_name, destination, paths, instructions, manifest):
    members={p.relative_to(ROOT).as_posix():p.read_bytes() for p in paths}
    members["START.txt"]=instructions.encode()
    destination.parent.mkdir(parents=True,exist_ok=True)
    with ZipFile(destination,"w") as out:
        for name,data in sorted(members.items()):
            entry=ZipInfo(bundle_name+"/"+name,(2026,11,15,0,0,0))
            entry.create_system=3
            entry.external_attr=0o100644<<16
            out.writestr(entry,data,compress_type=ZIP_DEFLATED)
    with ZipFile(destination) as archive:
        assert archive.testzip() is None and len(archive.namelist())==len(members)
        for k,v in members.items():
            assert archive.read(bundle_name+"/"+k)==v
    report=dict(archive=destination.relative_to(ROOT).as_posix(),bytes=destination.stat().st_size,sha256=hashlib.sha256(destination.read_bytes()).hexdigest(),
                members={k:hashlib.sha256(v).hexdigest() for k,v in sorted(members.items())})
    manifest.write_bytes((json.dumps(report,indent=2)+"\n").encode())
    print(len(members),report["bytes"],report["sha256"])
