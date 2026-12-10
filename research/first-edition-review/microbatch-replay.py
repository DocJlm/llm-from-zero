"""Reproduce the measured reader package and the older abstract timeline from clean archives."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from part17_reader_zip import HERE, ROOT, digest, read, write


def unpack(archive,root,expected):
    assert digest(archive)==expected
    with ZipFile(archive) as package:
        names=package.namelist()
        assert len(set(names))==len(names) and package.testzip() is None
        assert all((root/n).resolve().is_relative_to(root) for n in names)
        package.extractall(root)
        return len(names)


def verify(archive,training,cpu):
    bundle=read(HERE/"microbatch-bundle.json")
    actual=read(ROOT/"research/reader-archive-audit-v1/production-downloads.json")
    prior,=(f for f in actual["files"] if f["path"]=="labs/training-systems/training-systems.zip")
    with TemporaryDirectory() as temp:
        root=Path(temp).resolve()
        sizes={archive.name:unpack(archive,root,bundle["sha256"]),training.name:unpack(training,root,prior["sha256"])}
        lab=root/"microbatch-reduction/labs/193-microbatch-reduction"
        lab75=root/"training-systems/labs/75-pipeline-schedules"
        for member,signature in bundle["members"].items():
            assert digest(root/"microbatch-reduction"/member)==signature
        def run(exe,directory,*args,ok=True):
            completed=subprocess.run([str(exe),"-B","-X","utf8",*map(str,args)],cwd=directory,capture_output=True,timeout=600)
            if ok and completed.returncode:
                raise RuntimeError((completed.stdout+completed.stderr).decode("utf8","replace")[-2300:])
            if not ok: assert completed.returncode!=0
            return completed.stdout
        scalar=json.loads(run(sys.executable,lab,"-I","-S","inspect_run.py"))
        repeat=json.loads(run(cpu,lab,"run_pipeline.py","--save","mine.json"))
        assert scalar==repeat==json.loads(run(sys.executable,lab,"-I","-S","inspect_run.py","mine.json"))
        assert (lab/"mine.json").read_bytes()==(lab/"results.json").read_bytes()
        run(cpu,lab,"run_pipeline.py","--save","mine.json",ok=False)
        observed=read(lab/"mine.json")
        # Compare the same all-valid inputs with the previous pinned Picotron runs.
        study=read(ROOT/"research/reading/ultrascale-picotron-20261210.json")
        matches=[]
        for r in observed["runs"]:
            if r["mask"]=="all" and r["objective"]=="sum_micro_means":
                for rank,actual_stage in enumerate(r["stages"]):
                    source,=(s for s in study["runs"] if s["microbatches"]==4 and s["rank"]==rank and
                             s["schedule"]=="train_step_pipeline_"+r["schedule"])
                    assert actual_stage["gradient"]==source["gradient"]
                    assert "".join(e[0] for e in actual_stage["events"])==source["actions"]
                    matches.append([r["schedule"],rank])
        assert len(matches)==4
        run(cpu,lab,HERE/"microbatch-wire.py",lab,root)
        wire=read(root/"verified-wires.json")
        assert wire["frames"]==96 and wire["empty_backward"]==6
        # The separate Lab75 entry takes its own archived sources and values as input.
        run(sys.executable,lab75,"-S","run_lab.py","run","--output",root/"fresh-timeline")
        run(sys.executable,lab75,"-S","run_lab.py","verify","--result",root/"fresh-timeline")
        generated=read(root/"fresh-timeline/report.json")
        base=read(lab75/"results/reference-v1/report.json")
        times={}
        for s,t in zip(generated["cases"],base["cases"],strict=True):
            assert s["id"]==t["id"] and s["timeline"]==t["timeline"]
            stats=s["timeline"]["stats"]
            times[s["id"]]=dict(time=stats["makespan"],peaks=stats["inflight_peaks"],events=len(s["timeline"]["events"]))
        assert [v["time"] for v in times.values()]==[33,33,57,53]
        return dict(archives={archive.name:digest(archive),training.name:digest(training)},members=sizes,scalar=scalar,
                    native_result=digest(lab/"mine.json"),source_matches=matches,timeline=times,
                    wires=wire,wire_observer=digest(HERE/"microbatch-wire.py"))


if __name__=="__main__":
    assert __debug__
    archive,training,cpu=(Path(arg).resolve(strict=True) for arg in sys.argv[1:])
    result=verify(archive,training,cpu)
    write(HERE/"microbatch-replay.json",result)
    print(result["scalar"],result["source_matches"],result["wires"]["frames"],result["wires"]["empty_backward"])
