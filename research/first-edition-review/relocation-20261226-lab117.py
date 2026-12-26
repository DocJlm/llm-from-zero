"""Use the pinned local LoRA snapshot, a fresh reader tree and no old execution report."""
from pathlib import Path,PurePosixPath
from io import BytesIO
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from collections import Counter
import json
import os
import subprocess
import sys
import sysconfig
import relocation_inputs as src

SITE="pages/labs/117-replication-target/replication-target-v1.zip"
LAB="labs/117-replication-target/"
SNAPSHOT=src.ROOT/".references/adaptation-primary/microsoft/LoRA"
SHA="ea9fa6bd0930dfbf5af08440f6c71aeab3408cf07d3cca7620c86c45ea730797"
OLD=LAB+"results/reference-v1/execution/report.json"
LAYERS=".references/lab117-reader-v1/layers.py"
OUT=LAB+"results/my-first-run"


def run(base):
    archive=src.read_blob(SITE)
    upstream=SNAPSHOT/"loralib/layers.py"
    license_file=SNAPSHOT/"LICENSE.md"
    assert src.checksum(upstream)==SHA and "Microsoft Corporation" in license_file.read_text("utf8")
    with TemporaryDirectory(dir=base,prefix="异地 117 ") as tmp:
        root=Path(tmp)
        with ZipFile(BytesIO(archive)) as z:
            names=z.namelist()
            assert len(names)==len(set(names))==12
            assert [name for name in names if src.match(z.read(name))]==[OLD]
            reference=json.loads(z.read(OLD))
            scripts=[k for k in names if k.endswith(".py")]
            assert len(scripts)==4
            for name in names:
                p=PurePosixPath(name)
                assert not p.is_absolute() and p.as_posix()==name and '..' not in p.parts
                assert '\\' not in name and ':' not in name
                if name in scripts:
                    assert z.read(name)==(src.ROOT/name).read_bytes()
                if name!=OLD:
                    z.extract(name,root)
        protocol=json.loads((root/LAB/"protocol-v1.json").read_bytes())
        assert protocol["source"]["sha256"]==SHA
        supplied=root/LAYERS
        supplied.parent.mkdir(parents=True)
        supplied.write_bytes(upstream.read_bytes())
        (supplied.parent/"LICENSE.md").write_bytes(license_file.read_bytes())
        assert not (root/OLD).exists() and src.checksum(supplied)==SHA
        before={p:src.checksum(p) for p in root.rglob("*") if p.is_file()}
        env={k:v for k,v in os.environ.items() if k not in ("PYTHONPATH","PYTHONHOME")}
        result=subprocess.run([sys.executable,"-B","-X","utf8",LAB+"replicate_v1.py",
                               "--layers",LAYERS,"--output",OUT],env=env,cwd=root,
                              encoding="utf8",capture_output=True,timeout=120,check=True)
        summary=json.loads(result.stdout)
        assert summary==dict(passed=True,cases=9,states=45,upstream_linear_executed=True,
                             paper_training_reproduced=False)
        output=root/OUT
        report=json.loads((output/"report.json").read_bytes())
        # Installed Torch may itself live under the original project root.
        runtime={}
        lib=Path(sysconfig.get_path("purelib"))/"torch"
        for role,relative in (("installed_module","nn/modules/module.py"),("installed_comparison","testing/_comparison.py")):
            source=report["sources"][role]
            assert Path(source["path"])==lib/relative,(role,Path(source["path"]).name)
            assert source["sha256"]==src.checksum(lib/relative)
            runtime[role]=dict(file=relative,sha256=source["sha256"],under_old_root=bool(list(src.fields(source))))
        other={**report,"sources":{k:v for k,v in report["sources"].items() if k not in runtime}}
        assert not list(src.fields(other))
        assert all(src.checksum(p)==h for p,h in before.items())
        assert {p for p in root.rglob("*") if p.is_file()}-set(before)=={
            output/k for k in ("fixture-v1.json","protocol-v1.json","replicate_v1.py","oracle_v1.py","report.json")}
        assert report["runtime"]["matches_declared_torch_version"] and not report["runtime"]["explicit_runtime_variation"]
        assert report["runtime"]["device"]=="cpu" and report["runtime"]["threads"]==1
        assert report["execution_status"]=="completed" and report["passed"]
        assert report["sensitivity_control_contract_passed"] and report["benchmark_results"] is None
        assert report["paper_training_reproduced"] is False
        sources={}
        for key,name in dict(upstream=LAYERS,fixture=LAB+"fixture-v1.json",protocol=LAB+"protocol-v1.json",
                             harness=LAB+"replicate_v1.py",oracle=LAB+"oracle_v1.py").items():
            entry=report["sources"][key]
            assert Path(entry["path"])==root/name
            assert entry["sha256"]==before[root/name]==reference["sources"][key]["sha256"]
            sources[key]=entry["sha256"]
        # Compare all state, control and reference fields. Timings and source paths are outside cases.
        encode=lambda xs:json.dumps(xs,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
        assert encode(report["cases"])==encode(reference["cases"])
        controls=Counter()
        for c in report["cases"]:
            assert len(c["states"])==5 and all(s["passed"] for s in c["states"])
            for v in c["sensitivity_controls"]:
                assert v["sensitive_for_this_fixture"]==(not c["zero_b_control"])
                controls["indistinguishable" if c["zero_b_control"] else "detected"]+=1
        assert controls=={"indistinguishable":2,"detected":16}
    assert not root.exists() and src.read_blob(SITE)==archive
    return dict(path=SITE,hash=src.sha256(archive).hexdigest(),original=len(names),scripts=len(scripts),
                excluded=OLD,upstream=protocol["source"]["commit"],license_sha256=src.checksum(license_file),
                python=report["runtime"]["python"].split()[0],torch=report["runtime"]["torch"],
                device="cpu",threads=1,installed=runtime,sources=sources,summary=summary,controls=controls,
                matching_cases_sha256=src.sha256(encode(report["cases"])).hexdigest())


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    result=run(Path(sys.argv[1]).resolve(strict=True))
    print(result["summary"],result["controls"])
    src.save(Path(__file__).with_suffix(".json"),result)
