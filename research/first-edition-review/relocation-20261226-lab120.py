"""Lab120: verify a fresh packet after leaving its archive and builder behind."""
from io import BytesIO
from pathlib import Path, PurePosixPath
from shutil import copytree
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import json
import platform
import subprocess
import sys
import relocation_inputs as src

SITE="pages/labs/120-research-records/research-records-v1.zip"
LAB="labs/120-research-records/"
CLI="record_packet_v1.py"
OUT=LAB+"results/my-packet"


def invoke(root,script,*args,error=None):
    result=subprocess.run([sys.executable,"-I","-B","-X","utf8",script,*args],
                          cwd=root,encoding="utf8",capture_output=True,timeout=30)
    if error is not None:
        assert result.returncode==1 and not result.stdout and result.stderr.strip()=="ValueError: "+error,result
        return dict(status=result.returncode,error=error)
    assert not result.returncode and not result.stderr,result
    return json.loads(result.stdout)


def files(root):
    return {p.relative_to(root).as_posix():src.checksum(p) for p in root.rglob('*') if p.is_file()}


def check(base):
    old=LAB+"results/reference-v2/report.json"
    archive=src.read_blob(SITE)
    with TemporaryDirectory(prefix="移动 120 ",dir=base) as other:
        new=Path(other)/"独立 副本"
        with TemporaryDirectory(prefix="构建 120 ",dir=base) as working:
            root=Path(working)
            with ZipFile(BytesIO(archive)) as z:
                names=z.namelist()
                assert len(names)==len(set(names))==26
                assert [name for name in names if src.match(z.read(name))]==[old]
                scripts=[k for k in names if k.endswith(".py")]
                assert len(scripts)==5
                for name in names:
                    path=PurePosixPath(name)
                    assert name.startswith(LAB) or name in ("LICENSE.md","THIRD_PARTY_NOTICES.md","START.txt","SOURCES.txt")
                    assert path.as_posix()==name and '..' not in path.parts
                    assert '\\' not in name and ':' not in name
                    if name in scripts:
                        assert z.read(name)==(src.ROOT/name).read_bytes()
                    if name!=old:
                        z.extract(name,root)
            before=files(root)
            assert len(before)==25 and old not in before
            built=invoke(root,LAB+CLI,"build","--spec",LAB+"record-spec-v1.json",
                         "--resources",LAB+"author-resources-v1.json","--output",OUT)
            folder=root/OUT
            inventory=files(folder)
            assert files(root)==before|{OUT+"/"+n:h for n,h in inventory.items()}
            anchor=inventory["manifest.json"]
            assert len(inventory)==9 and built["files_checked"]==8 and built["manifest_sha256"]==anchor
            assert built["integrity_matches_manifest"] and not built["external_anchor_supplied"]
            assert inventory[CLI]==before[LAB+CLI]
            for name in ["interpret_v1.py","normal-scenarios-v1.json","report.json"]:
                k="archived-evidence/"+name
                assert inventory[k]==before[LAB+k]
            inspection=json.loads((folder/"inspection.json").read_bytes())
            assert not inspection["model_executed"] and not inspection["recovery_executed"]
            assert not inspection["lineage"]["archived_program_rerun"]
            opts=("--expected-manifest-sha256",anchor)
            baseline=invoke(root,LAB+CLI,"verify","--packet",OUT,*opts)
            assert baseline==built|{"external_anchor_supplied":True}
            copytree(folder,new)
        assert not root.exists() and files(new)==inventory
        query=("verify","--packet",".",*opts)
        after=invoke(new,CLI,*query)
        assert after==baseline and files(new)==inventory
        bad_anchor=invoke(new,CLI,*query[:-1],"0"*64,error="external manifest anchor mismatch")
        source="archived-evidence/report.json"
        sample=new/source
        data=sample.read_bytes()
        # One byte only, same length; never run or modify the archived Python script.
        assert data.startswith(b"{")
        sample.write_bytes(b"["+data[1:])
        assert sample.stat().st_size==len(data)
        refused=invoke(new,CLI,*query,error="packet bytes mismatch: "+source)
        assert files(new)==inventory|{source:src.checksum(sample)}
    assert not new.exists() and src.read_blob(SITE)==archive
    return dict(python=platform.python_version(),path=SITE,hash=src.sha256(archive).hexdigest(),
                original=len(names),scripts=len(scripts),excluded=old,packet=inventory,
                build=built,anchored=baseline,after_move=after,bad_anchor=bad_anchor,
                byte_changed=refused,archived_program_rerun=False,model_executed=False)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    result=check(Path(sys.argv[1]).resolve(strict=True))
    print(result["after_move"],result["byte_changed"])
    src.save(Path(__file__).with_suffix(".json"),result)
