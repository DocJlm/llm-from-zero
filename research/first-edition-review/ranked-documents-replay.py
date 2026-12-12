"""Inspect the client view and exercise actual browser-saved reader packages in fresh directories."""
from argparse import ArgumentParser
from importlib import import_module
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from part17_reader_zip import HERE, ROOT, read, write, digest

LAB = Path("labs/199-latent-index")
COMMAND = LAB / "compare_rankings.py"
REPORT = Path("research/reading/lsi-collections-20261212.json")
SCRIPT = HERE / "ranked-documents-reader.js"
ZIP = ROOT / "docs/public/labs/latent-index/ranked-documents.zip"


def reference():
    view = {}
    for name, data in read(ROOT / REPORT)["collections"].items():
        methods = {}
        for k, method in data["results"].items():
            methods[k] = [dict(ids=row["first_ten"], positives=row["positives"],
                               positions=[p for p in row["positive_ranks"] if p<=10])
                          for row in method["records"]]
        view[name] = methods
    return view


def invoke(python, work, *args, reject=None):
    cmd = [str(python), "-I", "-B", "-X", "utf8", *map(str, args)]
    env = dict(os.environ, OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1")
    proc = subprocess.run(cmd, cwd=work, env=env, capture_output=True, timeout=300)
    if reject:
        assert proc.returncode != 0 and reject in proc.stderr.decode("utf8", "replace"), proc.stderr[-400:]
    elif proc.returncode:
        raise RuntimeError(proc.stderr.decode("utf8", "replace")[-1200:])
    return proc.stdout.decode("utf8")


def exercise(path, work, plain, fetch):
    with ZipFile(path) as archive:
        expected = {str(p.as_posix()) for p in
                    (COMMAND, LAB / "RANKINGS.md", REPORT, REPORT.with_suffix(".py"),
                     Path("LICENSE.md"), Path("THIRD_PARTY_NOTICES.md"), Path("START.txt"))}
        assert sorted(archive.namelist()) == sorted("ranked-documents/" + n for n in expected)
        assert archive.testzip() is None
        archive.extractall(work)
    root = work / "ranked-documents"
    for name in expected - {"START.txt"}:
        assert (root / name).read_bytes() == (ROOT / name).read_bytes(), name
    rows = []
    for collection, query, depth, kept, gained, lost in [
        ("MED",1,10,[15,169,212,513,511],[13,184,170,185,142],[72,500,171,166,181]),
        ("MED",1,5,[15,513],[169,212,13],[72,500,171]),
        ("MED",12,10,[],[],[19,367,20,193]),
        ("CISI",11,10,[560,899],[1095,1098,372,1099],[1089])
    ]:
        result = json.loads(invoke(plain, root, COMMAND, "--collection", collection, "--query", query, "--depth", depth))
        row = result["row"]
        assert (row["kept"],row["gained"],row["lost"]) == (kept,gained,lost)
        rows.append(result)
    invoke(plain, root, COMMAND, "--collection", "MED", "--query", 31, reject="Use a query")
    bad = read(root / REPORT)
    target = bad["collections"]["MED"]["results"]["term"]["records"][0]
    target["first_ten"][1] = target["first_ten"][0]
    write(root / "duplicate.json", bad)
    invoke(plain, root, COMMAND, "--report", "duplicate.json", reject="different document IDs")
    result = dict(download_sha256=digest(path), trials=rows, duplicate_and_range_rejected=True)
    if fetch:
        cache = root / ".references/lsa-20261212"
        assert not cache.exists()
        for i, flags in enumerate([["--fetch"], []]):
            output = f"recomputed-{i}.json"
            invoke(sys.executable, root, REPORT.with_suffix(".py"), *flags, "--out", output)
            assert (root / output).read_bytes() == (root / REPORT).read_bytes()
            check = json.loads(invoke(plain, root, COMMAND, "--cache", cache, "--report", output, "--query", 12))
            assert check == rows[2]
        # An ID can change without affecting the saved rank counts. Look for that in the source.
        changed = read(root / REPORT)
        original = changed["collections"]["MED"]["results"]
        used = {doc for m in original.values() for doc in m["records"][0]["first_ten"]}
        replacement = next(doc for doc in range(1,1034) if doc not in used)
        original["term"]["records"][0]["first_ten"][0] = replacement
        write(root / "mislabelled.json", changed)
        invoke(plain, root, COMMAND, "--report", "mislabelled.json")
        invoke(plain, root, COMMAND, "--report", "mislabelled.json", "--cache", cache, reject="source disagrees")
        result["source_check"] = dict(files=sorted(p.name for p in cache.iterdir()),
                                      fresh_download_and_offline=digest(root / REPORT),
                                      positions=3250, changed_id_rejected=replacement)
    return result


def verify(args):
    site = f"http://127.0.0.1:{args.port}/llm-from-zero/"
    plain = args.plain.resolve(strict=True)
    env = json.loads(invoke(plain, args.work, "-c",
        "import sys,json,importlib.metadata as m; print(json.dumps([sys.version.split()[0],[p.name for p in m.distributions()]]))"))
    assert not env[1]
    with TemporaryDirectory(dir=args.work) as temp:
        folder = Path(temp)
        config = dict(base=site, reference=reference(), destination=folder.as_posix(),
                      screenshot=(args.work / f"ranking-{args.port}.png").as_posix())
        script = folder / "inspect.js"
        script.write_text(SCRIPT.read_text("utf-8").replace("__INPUT__", json.dumps(config)), encoding="utf-8")
        ui = import_module("kimi-sparse").exercise(str(args.cli), script)
        assert len(ui["visits"]) == 3 and not ui["errors"]
        for row in ui["visits"]:
            assert (folder / f"{row['width']}.zip").read_bytes() == ZIP.read_bytes()
        replay = exercise(folder / "320.zip", folder, plain, args.fetch)
        return dict(site=site, stdlib=env, reader_sha256=digest(SCRIPT), ui=ui, replay=replay)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("cli", type=Path)
    parser.add_argument("plain", type=Path)
    parser.add_argument("port", type=int)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--fetch", action="store_true")
    args = parser.parse_args()
    report = verify(args)
    write(args.out, report)
    print(report["ui"], report["replay"].get("source_check"))
