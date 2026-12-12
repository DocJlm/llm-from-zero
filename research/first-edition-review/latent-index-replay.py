"""Validate Lab199 with an independent eigensolver and fresh copies of the actual reader downloads."""
import argparse
from importlib import import_module
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import numpy as np

from part17_reader_zip import HERE, ROOT, digest, read, write

LAB = Path("labs/199-latent-index")
ARCHIVE = ROOT / "docs/public/labs/latent-index/latent-index.zip"
READER = HERE / "latent-index-reader.js"


def alternate_solution(record):
    # Independent, row-wise reading of the count matrix on p. 405.
    rows = ["100100000", "101000000", "110000000", "011010000",
            "011200000", "010010000", "010010000", "001100000",
            "010000001", "000001110", "000000111", "000000011"]
    table = np.array([list(row) for row in rows], dtype=float)
    np.testing.assert_array_equal(table, record["counts"])
    values, axes = np.linalg.eigh(table @ table.T)
    axes = axes[:, ::-1][:, :9]
    np.testing.assert_allclose(np.sqrt(values[::-1][:9]), record["singular_values"], atol=1e-12)
    query = np.zeros(12)
    query[[0, 2]] = 1
    differences = []
    split_checks = 0
    for k, trial in enumerate(record["runs"], 1):
        projection = axes[:, :k] @ axes[:, :k].T
        compressed = projection @ table
        projected_query = projection @ query
        query_unit = projected_query / np.linalg.norm(projected_query)
        docs_unit = compressed / np.linalg.norm(compressed, axis=0)
        scores = docs_unit.T @ query_unit
        np.testing.assert_allclose(scores, trial["scores"], atol=1e-12, rtol=0)
        differences.append(float(np.max(abs(scores - trial["scores"]))))
        for size in (2, 4):
            partition = np.array_split(np.arange(9), size)
            joined = {}
            for part in reversed(partition):
                local = docs_unit[:, part].T @ query_unit
                for doc, score in zip(part, local, strict=True):
                    assert doc not in joined
                    joined[doc] = score
            assert set(joined) == set(range(9))
            np.testing.assert_allclose([joined[i] for i in range(9)], scores, atol=1e-12, rtol=0)
            split_checks += 1
    return dict(solver="eigh(X X^T), projected 12-D vectors", numpy=np.__version__,
                scores=9*len(differences), max_difference=max(differences),
                partitions="CPU, sequential, [5,4] and [3,2,2,2]", split_checks=split_checks)


def process(executable, working, *args, ok=True):
    cmd = [str(executable), "-I", "-B", "-X", "utf8", *map(str, args)]
    proc = subprocess.run(cmd, cwd=working, capture_output=True, timeout=90)
    if (proc.returncode == 0) != ok:
        raise RuntimeError(proc.stderr.decode("utf-8", "replace")[-800:])
    return proc.stdout.decode("utf-8") if ok else proc.stderr.decode("utf-8")


def replay(file, plain, workspace):
    assert file.read_bytes() == ARCHIVE.read_bytes()
    with TemporaryDirectory(dir=workspace) as temp:
        with ZipFile(file) as archive:
            assert len(archive.namelist()) == 7 and archive.testzip() is None
            archive.extractall(temp)
        folder = Path(temp) / "latent-index"
        observed = read(folder / LAB / "observed.json")
        results = []
        for rank, threshold in [(2, 0.90), (3, 0.90), (2, 0.95), (9, 0.0)]:
            out = process(plain, folder, LAB / "replay.py", "--rank", rank, "--threshold", threshold)
            chosen = [s.split()[0] for s in out.splitlines() if s.endswith("yes")]
            expected = [name for name, score in zip(observed["documents"], observed["runs"][rank-1]["scores"],
                                                   strict=True) if score >= threshold]
            assert len(out.splitlines()) == 9 and chosen == expected
            results.append(dict(rank=rank, threshold=threshold, selected=chosen))
        process(sys.executable, folder, LAB / "latent_index.py", "--out", "new.json")
        before = digest(folder / "new.json")
        assert "FileExistsError" in process(sys.executable, folder, LAB / "latent_index.py",
                                           "--out", "new.json", ok=False)
        assert before == digest(folder / "new.json")
        process(plain, folder, LAB / "replay.py", "--input", "new.json")
        recalculated = read(folder / "new.json")
        for old, new in zip(observed["runs"], recalculated["runs"], strict=True):
            np.testing.assert_allclose(old["scores"], new["scores"], rtol=0, atol=1e-12)
        recalculated["runs"][1]["scores"][2] += 0.1
        write(folder / "changed.json", recalculated)
        assert "Value changed" in process(plain, folder, LAB / "replay.py", "--input", "changed.json", ok=False)
        return dict(file=file.name, archive_sha256=digest(file), trials=results, fresh_hash=before,
                    same_factor_file=before == digest(folder / LAB / "observed.json"),
                    changed_score_rejected=True, output_protected=True)


def check(workspace, ports, plain, cli):
    environment = json.loads(process(plain, workspace, "-c",
        "import sys,json,importlib.metadata as m; print(json.dumps([sys.version.split()[0],[p.name for p in m.distributions()]]))"))
    assert not environment[1], environment
    observed = read(ROOT / LAB / "observed.json")
    independent = alternate_solution(observed)
    with TemporaryDirectory(dir=workspace) as temp:
        folder = Path(temp)
        sites = [f"http://127.0.0.1:{port}/llm-from-zero/" for port in ports]
        settings = dict(sites=sites, path=folder.as_posix(), observed=observed)
        script = folder / "read.js"
        script.write_text(READER.read_text("utf-8").replace("__SETTINGS__", json.dumps(settings)), encoding="utf-8")
        trace = import_module("kimi-sparse").exercise(str(cli), script)
        assert len(trace["visits"]) == 3 * len(sites) and not trace["errors"]
        downloads = []
        for row in trace["visits"]:
            file = folder / row["file"]
            assert file.read_bytes() == ARCHIVE.read_bytes()
            if row["width"] == 320:
                downloads.append(replay(file, plain, workspace))
        assert len(downloads) == len(ports)
    return dict(reader_sha256=digest(READER), stdlib=environment, independent=independent,
                trace=trace, archives=downloads)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("cli", type=Path)
    parser.add_argument("plain", type=Path)
    parser.add_argument("ports", nargs="+", type=int)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    result = check(args.work.resolve(strict=True), args.ports, args.plain.resolve(strict=True), args.cli)
    write(args.out, result)
    print(result["independent"], len(result["trace"]["visits"]), [x["same_factor_file"] for x in result["archives"]])
