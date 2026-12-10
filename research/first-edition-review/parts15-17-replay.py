"""Exercise the actual downloaded packages using only local teaching inputs."""
from importlib import import_module
from pathlib import Path
import json
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from part17_reader_zip import HERE, ROOT, digest, read, write


def run(command, cwd):
    result = subprocess.run(command, cwd=cwd, encoding="utf8", capture_output=True, timeout=150)
    if result.returncode:
        raise RuntimeError(result.stderr[-1500:])
    return result.stdout.strip()


def notes(archive, deps):
    bundle = read(HERE / "part15-control-bundle.json")
    assert digest(archive) == bundle["sha256"]
    page = ROOT / "docs/zh-cn/course/15-applications/delivering-a-debuggable-assistant.md"
    code, = [s for s in re.findall(r"^\x60{3}python\n(.*?)^\x60{3}",page.read_text("utf8"),re.M|re.S)
             if "for req in (a, a," in s]
    with TemporaryDirectory() as tmp, ZipFile(archive) as z:
        root = Path(tmp)
        member, = [n for n in z.namelist() if n.endswith(".whl")]
        wheel = root / Path(member).name
        wheel.write_bytes(z.read(member))
        assert digest(wheel) == bundle["members"][member.partition("/")[2]]
        target = root / "installed"
        run([sys.executable,"-m","pip","install","--disable-pip-version-check","--no-index","--no-deps",
             "--target", str(target), str(wheel)],root)
        prefix = ("import sys\nsys.path[:0] = " + repr([str(target),str(deps)]) + "\n"
                  "from importlib.metadata import version\nassert version('jsonschema') == '4.26.0'\n")
        calls = []
        default = "(a, a, dict(a, annotation=\"补记修订号\"), b)"
        assert code.count(default) == 1 and "(b, a, b, a)" in page.read_text("utf8")
        for block in (code, code.replace(default, "(b, a, b, a)")):
            script = root / "two_edits.py"
            script.write_bytes((prefix+block).encode())
            calls.append(run([sys.executable,"-B","-I","-S","-X","utf8",script],root).splitlines())
    assert calls == [
        ["save-a 2","save-a 2","save-a operation_conflict","save-b revision_conflict","2 先查原回执"],
        ["save-b 2","save-a revision_conflict","save-b 2","save-a revision_conflict","2 补记修订号"],
    ]
    return dict(archive=digest(archive),wheel=wheel.name,wheel_sha256=bundle["members"][member.partition("/")[2]],
                jsonschema="4.26.0",page=digest(page),orders=calls)


def transcripts(archive):
    bundle = read(HERE / "part16-lab114-bundle.json")
    assert digest(archive) == bundle["sha256"]
    with TemporaryDirectory() as tmp, ZipFile(archive) as z:
        assert set(z.namelist()) == {"evidence-transcripts/"+k for k in bundle["members"]}
        z.extractall(tmp)
        folder = Path(tmp) / "evidence-transcripts"
        for name,h in bundle["members"].items():
            assert digest(folder/name)==h
        command = [sys.executable,"-B","-I","-S","-X","utf8",folder/"labs/114-multimodal-evidence/check_transcript.py"]
        rows = [json.loads(line) for line in run(command,folder).splitlines()]
        cases = read(folder/"docs/.vitepress/theme/data/evidence-asr.json")
        for row in rows:
            case = cases[row["clip"]]
            assert row["word_timestamps"] is None and row["parent_sample_frames"] == case["frames"]
            assert all(case["transcript"][a:b]==row["quote"] for a,b in row["matches"])
            assert (row["matches"] == case["matching_characters"] if row["quote"]==case["quote"] else not row["matches"])
        assert len(rows)==4 and sum(bool(r["matches"]) for r in rows)==2
        prefix = json.loads(run([*command,"--clip","B5","--quote","6除以9"],folder))
        start = cases["B5"]["transcript"].index("6除以90億")
        assert prefix["matches"] == [[start,start+len("6除以9")]]
        assert "90億" in prefix["surrounding_text"][0] and prefix["word_timestamps"] is None
        changed = json.loads(run([*command,"--clip","B6","--quote","6改為七"],folder))
        assert changed == next(r for r in rows if r["clip"]=="B6" and r["quote"]=="6改為七")
    return dict(archive=digest(archive),rows=rows,shorter_quote=prefix)


def main(directory, deps):
    pack = lambda name: directory / name
    selection = import_module("joint-evidence-data").run()
    margins = import_module("paired-margins").verify(pack("evidence-reading-v1.zip"))
    assert margins == read(HERE/"paired-margins.json")
    reports = import_module("part17-lab124-bundle").run_archive(pack("claim-edits.zip"))
    assert reports == read(HERE/"part17-lab124-preflight.json")
    result = dict(python=sys.version.split()[0],evidence_interval=selection,notes=notes(pack("assistant-workbook.zip"),deps),
                  transcripts=transcripts(pack("evidence-transcripts.zip")),paired_margins=margins,claim_edits=reports)
    write(HERE/"parts15-17-replay.json",result)
    print(result["notes"]["orders"],len(result["transcripts"]["rows"]),reports["comparisons"])


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve())
