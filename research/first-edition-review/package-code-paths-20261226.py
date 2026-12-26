"""Compare outer ZIP members with source blobs from one private revision."""
from collections import Counter, defaultdict
from hashlib import file_digest, sha1, sha256
import json
from pathlib import Path, PurePosixPath
import subprocess
from zipfile import ZipFile

SELF = Path(__file__).resolve()
ROOT = SELF.parents[2]
SOURCE = "6969b673d724f9c05d8bb6c9b0dd387cb0b64316"
PUBLIC = ROOT / "docs/public"
INDEX = "docs/public/labs/archive-checksums.txt"
FLAT = {
    "label-channel-pruning/check-autograd.py": (
        "research/nemotron-minitron-v1/check-autograd.py",
        "LAB = HERE.parents[1]/'labs/178-label-channel-pruning'", "LAB = HERE", "labels.json"),
    "strip-block-search/check-matrices.py": (
        "research/nemotron-h-v1/check-matrices.py",
        "ROOT/'labs/179-strip-block-search/strips.json'", "HERE/'strips.json'", "strips.json"),
}
HISTORIC = {
    "labs/130-glmv-curriculum-sampling/run.py": "ee221b1a40ef9d8920cd273a01de953720c82b06",
    "labs/131-glm5-async-credit/run.py": "7ea925001861a9e5510659738dc307498ed40200",
    "labs/132-bebop-rejection/run.py": "8aaa0c596b5c5e919580f43a91ebf786addbd257",
}
FIRST = "research/first-edition-review/part16-first-check.py"


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def blob(data):
    return sha1(f"blob {len(data)}\0".encode() + data).hexdigest()


def substitute(raw, old, new):
    assert raw.count(old.encode()) == 1
    return raw.replace(old.encode(), new.encode())


def variants(archive, name, raw, z):
    if name in HISTORIC:
        assert archive.endswith("-v1.zip") and blob(raw) == HISTORIC[name]
        return name, "historic_v1"
    if name in FLAT:
        path, old, new, filename = FLAT[name]
        assert z.getinfo(str(PurePosixPath(name).with_name(filename))).file_size
        assert raw == substitute(git("show", SOURCE + ":" + path), old, new)
        return path, "local_data_path"
    assert name == "first-stage-reconstruction/" + FIRST
    start = z.read("first-stage-reconstruction/START.txt").decode()
    assert "种子 101" in start and FIRST + " --out my-recheck.json" in start
    ref = git("show", SOURCE + ":" + FIRST)
    ref = substitute(ref, '    p.add_argument("--seed",type=int,choices=(101,202,303),default=101)\n', '')
    ref = substitute(ref, 'setup(a.seed)', 'setup(101)')
    assert raw == substitute(ref, 'check(a.record,route,a.seed)', 'check(a.record,route,101)')
    return FIRST, "fixed_101"


def compare():
    index = git("show", SOURCE + ":" + INDEX)
    assert (ROOT / INDEX).read_bytes() == index
    source = {}
    paths = defaultdict(list)
    for item in git("ls-tree", "-rz", SOURCE).split(b"\0")[:-1]:
        if item.lower().endswith((b".py", b".ipynb")):
            header, name = item.decode().split("\t", 1)
            mode, kind, oid = header.split()
            assert kind == "blob" and mode.startswith("100")
            source[name] = oid
            paths[oid].append(name)
    counts, types = Counter(), Counter()
    rows, exceptions, empty = [], [], []
    seen, current = set(), set()
    for line in index.decode().splitlines():
        expected, archive = line.split("  ", 1)
        filename = PUBLIC / archive
        assert filename.resolve().is_relative_to(PUBLIC) and archive not in seen
        seen.add(archive)
        start = len(rows)
        with filename.open("rb") as handle:
            assert file_digest(handle, "sha256").hexdigest() == expected
        with ZipFile(filename) as z:
            names = set()
            for member in z.infolist():
                name = member.filename
                if not name.lower().endswith((".py", ".ipynb")):
                    continue
                assert name not in names
                names.add(name)
                raw = z.read(member)
                oid = blob(raw)
                candidates = paths.get(oid, [])
                exact = [p for p in candidates if name == p or name.endswith("/" + p)]
                if exact:
                    path, match = max(exact, key=len), "same_path"
                    current.add((archive, path))
                elif candidates:
                    path, match = min(candidates), "same_bytes"
                else:
                    path, match = variants(archive, name, raw, z)
                    exceptions.append(dict(archive=archive, member=name, reason=match, oid=oid,
                                           source=path, source_oid=source[path]))
                counts[match] += 1
                types[PurePosixPath(name).suffix.lower()] += 1
                rows.append([archive, name, oid, match, path, len(candidates)])
        if start == len(rows):
            empty.append(archive)
    for row in exceptions:
        if row["reason"] == "historic_v1":
            assert (row["archive"].replace("-v1.zip", "-v2.zip"), row["source"]) in current
    assert (len(seen), len(rows), len(exceptions)) == (200, 2043, 6)
    assert counts["historic_v1"] == 3 and counts["local_data_path"] == 2 and counts["fixed_101"] == 1
    return dict(private=SOURCE, program=sha256(SELF.read_bytes()).hexdigest(),
                checksums=sha256(index).hexdigest(), archives=len(seen), no_outer_code=empty,
                outer_files=types, matches=counts, exceptions=exceptions,
                rows_sha256=sha256(json.dumps(sorted(rows), separators=(",", ":")).encode()).hexdigest(),
                recursive=False, executed=False)


if __name__ == "__main__":
    if not __debug__:
        raise ValueError("Enable assertions")
    result = compare()
    SELF.with_suffix(".json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n",
                                         encoding="utf8", newline="\n")
    print(result["matches"])
