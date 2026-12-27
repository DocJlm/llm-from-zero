"""Read NPY headers inside 200 verified archives, without interpreting object payloads."""
import ast
from collections import Counter
from hashlib import sha1, sha256
from importlib import import_module
from io import BytesIO
import json
from math import prod
from pathlib import Path
from unittest.mock import patch
import re
import sys
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[2]
PIN = "7ea56f6fd49b26f72dc74efd662902406af691a1"
sys.path.insert(0, str(ROOT / "scripts"))
audit = import_module("index-tensor-files")
OUT = Path(__file__).with_suffix(".json")
CONTROL = "153-beat-preservation/results/recovery-v1/generation-state-check-v1/"
BROKEN = CONTROL + "changed-completed-raw/r003648/raw.npy"


def header(raw):
    assert raw[:6] == b"\x93NUMPY" and raw[6:8] in (b"\x01\x00", b"\x02\x00", b"\x03\x00")
    start = 10 if raw[6] == 1 else 12
    size = int.from_bytes(raw[8:start], "little")
    assert size <= 65536 and raw[start + size - 1:start + size] == b"\n"
    note = ast.literal_eval(raw[start:start + size].decode("utf8"))
    assert set(note) == {"descr", "fortran_order", "shape"} and type(note["fortran_order"]) is bool
    assert isinstance(note["shape"], tuple) and all(type(x) is int and x >= 0 for x in note["shape"])
    match = re.fullmatch(r"[<>|=]([buficUS])([0-9]+)", note["descr"])
    assert match, note["descr"]
    width = int(match[2]) * (4 if match[1] == "U" else 1)
    assert start + size + width * prod(note["shape"]) == len(raw)
    return note


def arrays(path, raw):
    if path.lower().endswith(".npy"):
        yield path, raw
        return
    with ZipFile(BytesIO(raw)) as z:
        assert len(z.namelist()) == len(set(z.namelist())) > 0
        for name in z.namelist():
            assert name.endswith(".npy")
            yield path + "!" + name, z.read(name)


def run():
    table = audit.LIST.read_bytes()
    assert table == audit.git("show", PIN + ":docs/public/labs/archive-checksums.txt")
    rows = table.decode("utf8").splitlines()
    tree = audit.index_git(PIN)
    counts = {k: Counter() for k in ("files", "containers", "outside")}
    totals, types = Counter(), Counter()
    packs = {}
    aggregate = sha256()
    unique = set()
    for line in rows:
        expected, rel = line.split("  ", 1)
        source = ROOT / "docs/public" / rel
        assert audit.digest(source.read_bytes()) == expected
        tally = Counter()
        with ZipFile(source) as z:
            for name, read in audit.zip_items(z):
                if not name.lower().endswith((".npz", ".npy", ".whl", ".zip", ".tar.gz")):
                    continue
                for p, ext, body in audit.members([(name, read)], counts):
                    if ext not in (".npz", ".npy"):
                        continue
                    tally[ext] += 1
                    if "!" in p:
                        tally["nested"] += 1
                    oid = sha1(b"blob " + str(len(body)).encode() + b"\0" + body).hexdigest()
                    if oid in tree:
                        tally["git"] += 1
                    if p == BROKEN:
                        assert source.name == "beat-preservation-workflow-v2.zip"
                        assert body == b"changed actual artifact"
                        cases = json.loads(z.read(CONTROL + "results.json"))["cases"]
                        case, = [c for c in cases if c["name"] == "changed-completed-raw"]
                        assert case["rejected_before_output"] and case["error"] == "ProtocolError: committed file digest"
                        tally["negativeControl"] += 1
                        continue
                    for location, content in arrays(p, body):
                        note = header(content)
                        types[note["descr"]] += 1
                        tally["arrays"] += 1
                        h = audit.digest(content)
                        unique.add(h)
                        item = [rel, location, note, h]
                        aggregate.update(json.dumps(item, sort_keys=True).encode() + b"\n")
        if tally:
            totals.update(tally)
            packs[rel] = tally
    assert len(rows) == 200 and len(packs) == 26
    assert totals[".npz"] == 1714 and totals[".npy"] == 7410
    assert totals["negativeControl"] == 1
    return dict(pin=PIN, table=audit.digest(table), tested=len(rows), distinctNPY=len(unique), control=BROKEN,
                arraySequence=aggregate.hexdigest(), formats=types, totals=totals, packages=packs)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    with patch.object(audit, "FORMATS", (".npz", ".npy")):
        result = run()
    if OUT.exists():
        assert json.loads(OUT.read_bytes()) == result
    else:
        with OUT.open("xb") as stream:
            stream.write((json.dumps(result, indent=2) + "\n").encode())
    print(result["totals"], result["formats"], result["distinctNPY"])
    print([(Path(p).name, r[".npz"] + r[".npy"] - r["git"]) for p, r in result["packages"].items()
           if r[".npz"] + r[".npy"] != r["git"]])
