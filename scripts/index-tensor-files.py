"""Inventory four suffixes in the book's pinned archives. Never deserialize a model."""
import argparse
from collections import Counter
from hashlib import sha1, sha256
from io import BytesIO
import json
from math import prod
from pathlib import Path
import subprocess
import tarfile
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
LIST = ROOT / "docs/public/labs/archive-checksums.txt"
OUT = ROOT / "docs/.vitepress/tensor-files.json"
FORMATS = (".pt", ".qpack", ".bin", ".safetensors")


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(data):
    return sha256(data).hexdigest()


def members(items, counts, prefix="", level=0):
    require(level <= 4, "unexpected archive nesting")
    seen = set()
    for path, read in items:
        require(path not in seen and "!" not in path, path)
        seen.add(path)
        name = prefix + path
        lower = path.lower()
        ext = Path(lower).suffix
        counts["files"][level] += 1
        if ext in FORMATS:
            yield name, ext, read()
        elif ext in (".whl", ".zip"):
            counts["containers"][ext] += 1
            with ZipFile(BytesIO(read())) as inner:
                yield from members(zip_items(inner), counts, name + "!", level + 1)
        elif lower.endswith((".tgz", ".tar.gz", ".tar")):
            counts["containers"]["tar"] += 1
            with tarfile.open(fileobj=BytesIO(read()), mode="r:*") as tar:
                items_in_tar = ((m.name, lambda: tar.extractfile(m).read()) for m in tar if m.isfile())
                yield from members(items_in_tar, counts, name + "!", level + 1)
        elif ext in (".ckpt", ".onnx", ".h5", ".pth", ".gguf", ".npz", ".npy"):
            counts["outside"][ext] += 1


def zip_items(z):
    return ((entry.filename, lambda: z.read(entry)) for entry in z.infolist() if not entry.is_dir())


def inspect_format(ext, data):
    if ext in (".pt", ".qpack"):
        with ZipFile(BytesIO(data)) as inner:
            names = inner.namelist()
            require(len(names) == len(set(names)), "duplicate internal name")
            if ext == ".pt":
                root, = [p.removesuffix("data.pkl") for p in names if p.endswith("/data.pkl")]
                require(root + "version" in names and root + "data/0" in names, "PT layout")
            else:
                require(isinstance(json.loads(inner.read("manifest.json")), dict)
                        and any(s.endswith(".codes") for s in names), "qpack layout")
    if ext == ".safetensors":
        end = int.from_bytes(data[:8], "little") + 8
        header = json.loads(data[8:end])
        header.pop("__metadata__", None)
        at = 0
        for entry in sorted(header.values(), key=lambda e: e["data_offsets"]):
            stop = at + prod(entry["shape"]) * 4
            require(entry["dtype"] == "F32" and entry["data_offsets"] == [at, stop], "tensor span")
            at = stop
        require(at == len(data) - end and at == 22720 * 4, "tiny local fixture")


def check_selection(z, files):
    base = "checkpoint-selection/observed/"
    linked = set()
    for step in range(200, 2001, 200):
        ckpt = f"{base}train/step-{step:06d}.pt"
        linked.add(ckpt)
        folder = f"{base}val-{step:04d}/"
        sample = json.loads(z.read(folder + "sample.json"))
        predictions = z.read(folder + "predictions.jsonl")
        require(files[ckpt] == z.read(ckpt + ".sha256").decode().strip() == sample["checkpoint_sha256"]
                and sample["next_step"] == step and digest(predictions) == sample["predictions_sha256"], ckpt)
        rows = [json.loads(line) for line in predictions.splitlines()]
        require(len(rows) == len({row["request_id"] for row in rows}) == 672, folder)
        counts = Counter()
        for row in rows:
            kind = row["request_id"].split("/")[1].split("-")[0]
            counts[kind] += 1
            if kind == "q":
                require("raw_file" not in row and "raw_sha256" not in row, row["request_id"])
                continue
            raw = folder + row["raw_file"]
            require(raw.startswith(folder + "raw/") and raw not in linked
                    and files[raw] == row["raw_sha256"], raw)
            linked.add(raw)
        require(counts == Counter(q=384, g=96, r=96, e=96), counts)
    require(set(files) == linked, "unreferenced selection files")


def check_windows(z, files):
    for mode in ("center", "rotate"):
        for seed in (11, 29, 47):
            folder = f"answer-windows/observed/{mode}-{seed}/"
            run = json.loads(z.read(folder + "run.json"))
            require(run["seed"] == seed and run["layout"] == mode and
                    files[folder + "final.pt"] == run["files"]["final.pt"], folder)
    require(len(files) == 6, "extra answer window file")


def check_fixture(z, files):
    root = "labs/122-capability-project/results/"
    folder = root + "public-pipeline-checks-v1/"
    copy = folder + "unmarked.pt"
    original = folder + "full-continuous/step-003.pt"
    require(z.read(original) == z.read(copy) and folder + "unmarked.identity.json" not in z.namelist(), copy)
    pts = [p for p in files if p.endswith(".pt") and p.startswith(folder) and p != copy]
    require(len(pts) == 16 and sum(p.startswith(root + "cpu-stage-v1/") for p in files) == 13, root)
    for pt in pts:
        marker = json.loads(z.read(pt[:-3] + ".identity.json"))
        require(marker["file"] == pt.split("/")[-1] and marker["sha256"] == files[pt]
                and marker["bytes"] == z.getinfo(pt).file_size, pt)


CHECKS = {"checkpoint-selection.zip": check_selection, "answer-windows.zip": check_windows,
          "capability-project-v2.zip": check_fixture}


def git(*args, data=None):
    return subprocess.check_output(["git", *args], cwd=ROOT, input=data)


def index_git(pin):
    tree = git("ls-tree", "-rz", pin, "--", "labs", "research").split(b"\0")
    return {s.split(b"\t", 1)[0].split()[-1].decode() for s in tree if s}


def check_blobs(hits):
    # Stream the unique blob contents back through Git even for paths outside the sparse checkout.
    with subprocess.Popen(["git", "cat-file", "--batch"], cwd=ROOT, stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE) as proc:
        for oid, (size, expected) in hits.items():
            proc.stdin.write((oid + "\n").encode())
            proc.stdin.flush()
            require(proc.stdout.readline().split() == [oid.encode(), b"blob", str(size).encode()], oid)
            require(digest(proc.stdout.read(size)) == expected and proc.stdout.read(1) == b"\n", oid)
        proc.stdin.close()
        require(proc.wait() == 0, "git cat-file")


TRACE_ROOT = "training-systems/labs/67-training-profiling/"
TRACE_FILES = {TRACE_ROOT + "results/trace-recovery-v1/" + tag + "/recovered-S5.pt" for tag in ("T4", "T8")}


def check_reader_trace(z, pin, name, data):
    # Only the two Lab67 S5 checkpoints rebind their recovery source identity.
    # Compare every storage member without loading or unpickling the model.
    root = TRACE_ROOT
    require(name in TRACE_FILES, name)
    src = name.removeprefix("training-systems/")
    driver = root + "recover_trace.py"
    previous = git("show", pin + ":" + src)
    old_script = git("show", pin + ":" + driver.removeprefix("training-systems/"))
    script = z.read(driver)
    original = digest(git("show", pin + ":labs/67-training-profiling/results/reference-v1/report.json")).encode()
    revised = digest(z.read(root + "results/reference-v1/report.json")).encode()
    # Match the named files in the same tree, even if a different path has an identical blob.
    require(script.count(revised) == 1, driver)
    if original == revised:
        require(old_script == script and previous == data, name)
        return "identical"
    require(old_script.count(original) == 1 and
            old_script.replace(original, revised) == script, driver)
    old_hash, new_hash = digest(old_script).encode(), digest(script).encode()
    with ZipFile(BytesIO(previous)) as author, ZipFile(BytesIO(data)) as reader:
        files = author.namelist()
        require(files == reader.namelist() and len(files) == len(set(files)) and "archive/data.pkl" in files, name)
        for member in files:
            a, b = author.read(member), reader.read(member)
            if member == "archive/data.pkl":
                require(a.count(old_hash) == 1 and a.replace(old_hash, new_hash) == b, name)
            elif member == "archive/.data/serialization_id":
                require(len(a) == len(b) == 40 and a.isdigit() and b.isdigit(), name)
            else:
                require(a == b, name + "!" + member)
    return "rebound"


def check_trace_pair(traces):
    require(set(traces) == TRACE_FILES, "expected both Lab67 S5 copies")
    require(set(traces.values()) in ({"identical"}, {"rebound"}), "mixed Lab67 S5 identities")
    return sorted(k.removeprefix("training-systems/") for k, mode in traces.items() if mode == "rebound")


def scan(pin=None):
    counts = {k: Counter() for k in ("files", "containers", "outside", "formats", "archive_only")}
    table = LIST.read_text("utf8").removeprefix("\ufeff")
    rows = [line.split("  ", 1) for line in table.splitlines()]
    require(len({p for _, p in rows}) == len({h for h, _ in rows}) == len(rows), "duplicate package")
    catalog = {"listSHA256": digest(table.encode()), "packages": {}}
    tree = index_git(pin) if pin else set()
    hits, unique, evidence = {}, set(), sha256()
    traces = {}
    for expected, path in rows:
        f = ROOT / "docs/public" / path
        raw = f.read_bytes() if f.is_file() else git("show", "HEAD:docs/public/" + path)
        require(digest(raw) == expected, path)
        entries, formats = {}, Counter()
        with ZipFile(BytesIO(raw)) as z:
            for name, ext, data in members(zip_items(z), counts):
                inspect_format(ext, data)
                h = digest(data)
                entries[name] = h
                unique.add(h)
                formats[ext] += 1
                counts["formats"][ext] += 1
                evidence.update(json.dumps([path, name, len(data), h], ensure_ascii=False).encode() + b"\n")
                if pin:
                    oid = sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()
                    if path == "labs/training-systems/training-systems.zip" and name in TRACE_FILES:
                        traces[name] = check_reader_trace(z, pin, name, data)
                        if traces[name] == "identical":
                            require(oid in tree, name)
                            hits[oid] = (len(data), h)
                    elif oid in tree:
                        hits[oid] = (len(data), h)
                    else:
                        require(path != "labs/training-systems/training-systems.zip", name)
                        counts["archive_only"][f.name] += 1
            if f.name in CHECKS:
                CHECKS[f.name](z, entries)
        if entries:
            catalog["packages"][path] = dict(hash=expected, formats=dict(sorted(formats.items())),
                distinct=len(set(entries.values())), nested=sum("!" in p for p in entries))
    if pin:
        check_blobs(hits)
        rebound = check_trace_pair(traces)
        require(counts["archive_only"] == {"checkpoint-selection.zip": 2890, "answer-windows.zip": 6},
                counts["archive_only"])
    report = dict(tree=pin, archives=len(rows), matched=len(catalog["packages"]), counts=counts,
                  distinct=len(unique), gitBlobs=len(hits), sequenceSHA256=evidence.hexdigest())
    if pin:
        report["rebound"] = sorted(rebound)
    return catalog, report


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--write", action="store_true")
    cli.add_argument("--compare-tree", help="also verify identical standalone Git blobs in labs and research")
    args = cli.parse_args()
    index, report = scan(args.compare_tree)
    result = (json.dumps(index, ensure_ascii=False, indent=2) + "\n").encode()
    if args.write:
        OUT.write_bytes(result)
    else:
        require(OUT.read_bytes().replace(b"\r\n", b"\n") == result, "regenerate tensor-files.json")
    print(json.dumps(report, ensure_ascii=False, indent=2))
