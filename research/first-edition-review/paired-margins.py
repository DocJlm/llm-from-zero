"""Recheck the published table location, the synthetic margins and the reader's unchanged Lab116 archive."""
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from part17_reader_zip import HERE, ROOT, digest, read, write

COURSE = ROOT / "docs/zh-cn/course/17-independent-research/reading-research-evidence.md"
LAB = "labs/116-evidence-reading"
ARCHIVE = ROOT / "docs/public/labs/116-evidence-reading/evidence-reading-v1.zip"


def expected_bounds(n, a, b):
    return set(range(abs(a-b), min(a+b, 2*n-a-b) + 1, 2))


def verify_small_cases():
    count = 0
    for size in range(8):
        observed = defaultdict(set)
        for a in range(1 << size):
            for b in range(1 << size):
                observed[a.bit_count(), b.bit_count()].add((a ^ b).bit_count())
                count += 1
        for pair, distances in observed.items():
            assert distances == expected_bounds(size, *pair)
        assert len(observed) == (size + 1)**2
    return count


def section_check():
    section = COURSE.read_text(encoding="utf8").split("{#paired-margins}", 1)[1].split("\n## 5 ", 1)[0]
    code, = re.findall(r"^~~~python\n(.*?)^~~~", section, re.S | re.M)
    with TemporaryDirectory() as tmp:
        example = Path(tmp) / "pair.py"
        example.write_bytes(code.encode())
        actual = subprocess.check_output([sys.executable, "-B", "-I", "-S", "-X", "utf8", example], cwd=tmp).decode().strip()
    assert actual == "84 4 170"
    targets = expected_bounds(1000, 913, 917)
    assert (len(targets), min(targets), max(targets)) == tuple(map(int, actual.split()))
    categories = ("两方都对", "仅甲答对", "仅乙答对", "两方都错", "对错不同")
    columns = []
    for label in categories:
        row, = [line for line in section.splitlines() if line.startswith("| " + label + " |")]
        columns.append([int(v.strip()) for v in row.strip("|").split("|")[1:]])
    tables = [list(column) for column in zip(*columns, strict=True)]
    for both, a, b, neither, diff in tables:
        assert (both+a, both+b, sum((both,a,b,neither)), a+b) == (913,917,1000,diff)
    assert [row[-1] for row in tables] == [min(targets), max(targets)]
    return dict(listing_output=actual, tables=tables, pairs_exhaustively_checked=verify_small_cases())


def verify(archive):
    page = ROOT / ".references/adaptation-primary/lora-v2/source.pdf"
    lock = read(ROOT / LAB / "reading-task-v1.json")["sources"][0]
    assert digest(page) == lock["pdf_sha256"]
    fixed = read(HERE / "part17-lab116-audit.json")["archive"]
    assert digest(archive) == fixed["archive_sha256"]
    with TemporaryDirectory() as tmp, ZipFile(archive) as z:
        assert set(z.namelist()) == set(fixed["members"]) and len(z.namelist()) == len(fixed["members"])
        for name, h in fixed["members"].items():
            assert sha256(z.read(name)).hexdigest() == h
        z.extractall(tmp)
        lab = Path(tmp) / LAB
        data = read(lab / "numeric-inputs-v1.json")["table5"]
        assert (data["first"]["scores"]["MultiNLI"], data["second"]["scores"]["MultiNLI"]) == ("91.3","91.7")
        def run(*args):
            return subprocess.run([sys.executable, "-B", "-S", "-X", "utf8", *map(str,args)], cwd=tmp,
                                  encoding="utf8", capture_output=True)
        tests = run("-m", "unittest", "discover", "-s", lab, "-p", "test_arithmetic_v1.py")
        assert tests.returncode == 0 and "Ran 6 tests" in tests.stderr and tests.stderr.strip().endswith("OK")
        dest = Path(tmp) / "result"
        cmd = [lab / "check_arithmetic_v1.py", "--input", lab / "numeric-inputs-v1.json", "--output", dest]
        first = run(*cmd)
        assert first.returncode == 0, first.stderr
        reference = read(lab / "results/reference-v1/arithmetic/report.json")
        assert read(dest / "report.json") == reference
        before = {f.name: digest(f) for f in dest.iterdir() if f.is_file()}
        repeated = run(*cmd)
        assert repeated.returncode != 0 and "FileExistsError" in repeated.stderr
        assert before == {f.name: digest(f) for f in dest.iterdir() if f.is_file()}
    return dict(chapter=digest(COURSE), source=dict(url=lock["pdf_url"], sha256=digest(page), page=10, table=5),
                exercise=section_check(), package=dict(sha256=digest(archive), members=len(fixed["members"]),
                self_tests=6, reference_report=before["report.json"], repeat_declined=True))


if __name__ == "__main__":
    result = verify(Path(sys.argv[1]) if len(sys.argv) > 1 else ARCHIVE)
    write(HERE / "paired-margins.json", result)
    print(result["exercise"])
