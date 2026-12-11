"""Compare the chapter listing, Lab04 and the archive using exact integer cutoffs."""
from hashlib import sha256
from io import BytesIO
from itertools import product
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from part17_reader_zip import HERE, ROOT, digest, read, write

OLD = "57d7b1014d00936c8e7fb2645d5a296f1058b401"
NEW = "3c2e2c0c2421d4e7825b1bfd13bf6358caccc71e"
LESSON = "docs/zh-cn/course/02-computer-python/functions-and-dictionaries.md"
INSTRUCTIONS = "docs/zh-cn/labs/practice-audit.md"
LIB = "labs/04-practice-audit/practice_tools.py"
ARCHIVE = "docs/public/labs/first-four-labs/first-four-labs.zip"
REPLAY = HERE.parent / "starter-downloads-v1/replay.json"


def blob(rev, path):
    return subprocess.check_output(["git", "show", rev + ":" + path], cwd=ROOT)


def normalize(raw):
    return raw.decode().replace("\r\n", "\n")


def inputs(rev):
    files = {path: blob(rev, path) for path in (LESSON, LIB, ARCHIVE)}
    if rev == NEW:
        for path, raw in files.items():
            assert raw == (ROOT / path).read_bytes(), path
    text = normalize(files[LESSON])
    listing, = [s for s in re.findall(r"^\x60{3}python\n(.*?)^\x60{3}", text, re.M | re.S)
                if s.startswith("def validate_record(") and "def summarize(" in s]
    with ZipFile(BytesIO(files[ARCHIVE])) as archive:
        entry = archive.read("first-four-labs/" + LIB)
        assert normalize(entry) == normalize(files[LIB])
        members = {f: sha256(archive.read(f)).hexdigest() for f in archive.namelist()}
    return files, members, [listing, normalize(files[LIB]), normalize(entry)]


def check(source, old):
    module = {}
    exec(compile(source, "<checked-listing>", "exec"), module)
    summarize = module["summarize"]
    result = {}
    checks = 0
    for target, num, den in [(0, 0, 1), (0.5, 1, 2), (0.8, 4, 5), (1, 1, 1),
                             (0.625, 5, 8), (0.07, 7, 100), (1e-7, 1, 10**7)]:
        for total in range(1, 102):
            for correct in range(total + 1):
                row = dict(id="r", learner="甲", question_count=total, correct=correct)
                got = summarize([row], target)
                assert got["met_count"] == int(correct * den >= total * num)
                assert got["accuracy"] == correct / total
                checks += 1
    result["small_pairs_and_thresholds"] = checks
    margins = []
    for t, count in [(0.5, 5 * 10**16), (0.8, 8 * 10**16), (1, 10**17)]:
        for delta in (-1, 0):
            row = dict(id="r", learner="甲", question_count=10**17, correct=count+delta)
            out = summarize([row], t)
            assert out["met_count"] == int(old or not delta) and out["accuracy"] == t
            margins.append([t, delta, out["met_count"], out["accuracy"]])
    result["target_delta_pass_accuracy"] = margins
    if not old:
        for t, a, b in [(0.07, 7, 100), (1e-7, 1, 10**7), (0.8, 4, 5)]:
            for power, delta in product([17, 40, 300], [-1, 0, 1]):
                row = dict(id="x", learner="甲", question_count=b*10**power, correct=a*10**power+delta)
                assert summarize([row], t)["met_count"] == int(delta >= 0)
        result["additional_large_comparisons"] = 27
    return result


def compare():
    entries, results = [], {}
    for rev in (OLD, NEW):
        files, members, scripts = inputs(rev)
        entries.append(members)
        outcomes = [check(s, rev == OLD) for s in scripts]
        assert outcomes[0] == outcomes[1] == outcomes[2]
        results[rev] = dict(files={k:sha256(v).hexdigest() for k, v in files.items()},
                            three_runs_identical=True, per_implementation=outcomes[0])
    before, after = entries
    assert before.keys() == after.keys() and len(after) == 21
    changed = sorted(k for k in before if before[k] != after[k])
    assert changed == ["first-four-labs/labs/04-practice-audit/" + name
                       for name in ("README.md", "practice_tools.py", "test_audit.py")]
    return dict(checker=digest(Path(__file__)), versions=results, changed_members=changed)


def replay(path):
    assert digest(path) == read(REPLAY)["sha256"] == digest(ROOT / ARCHIVE)
    guide = normalize(blob(NEW, INSTRUCTIONS))
    excerpt = guide.split("{#one-short}", 1)[1].split("\n## ", 1)[0]
    data, = re.findall(r"\x60{3}jsonl\n([^\n]+)\n", excerpt)
    command, = re.findall(r"\x60{3}shell\npython ([^\n]+)\n", excerpt)
    count = json.loads(data)["correct"]
    assert count == 8 * 10**16 - 1 and str(count+1) in excerpt
    reports = []
    with TemporaryDirectory() as temp, ZipFile(path) as archive:
        folder = Path(temp).resolve()
        names = archive.namelist()
        assert len(names) == len(set(names)) == 21 and archive.testzip() is None
        assert all(folder in (folder/n).resolve().parents for n in names)
        archive.extractall(folder)
        project = folder / "first-four-labs"
        for n in read(REPLAY)["members"]:
            assert digest(project/n) == digest(ROOT/n)
        for passed in (0, 1):
            value = data.replace(str(count), str(count+passed))
            (project/"edge.jsonl").write_bytes((value+"\n").encode())
            proc = subprocess.run([sys.executable, *command.split()], cwd=project, capture_output=True,
                                  timeout=30, check=True)
            report = json.loads(proc.stdout)
            assert not proc.stderr and report["input_file"] == "edge.jsonl"
            assert report["summary"] == dict(record_count=1, total_correct=count+passed,
                                              total_questions=10**17, met_count=passed, accuracy=0.8)
            reports.append(report)
        tests = subprocess.run([sys.executable, "-B", "-X", "utf8", "-m", "unittest", "discover",
                                "-s", "labs/04-practice-audit"], cwd=project, capture_output=True,
                               check=True, timeout=90)
        assert b"Ran 12 tests" in tests.stderr and tests.stderr.rstrip().endswith(b"OK")
    return dict(bundle=digest(path), lab_04_passed=12, reports=reports, members_verified=len(names))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Use normal Python mode")
    result = compare()
    result["current_archive"] = replay(ROOT / ARCHIVE)
    out = HERE / "one-short-cases.json"
    if sys.argv[1:] == ["--write"]:
        write(out, result)
    else:
        assert not sys.argv[1:] and result == read(out)
    print(result["versions"][NEW]["per_implementation"])
