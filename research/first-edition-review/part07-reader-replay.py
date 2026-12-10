"""Replay the seventh-part reader download in a clean folder and reconcile the data and checkpoints."""
import argparse
from collections import Counter
from importlib import import_module
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import torch

from part17_reader_zip import HERE, ROOT, digest, read, write

runner = import_module("part08-replay")


def corpora(first, paired):
    def records(path):
        return [json.loads(line) for line in path.read_bytes().splitlines()]

    original = records(first / "data/notes.jsonl")
    derived = records(paired / "data/notes-development.jsonl")
    ids = {r["id"]: r for r in original}
    assert len(ids) == len(original) == len(derived) == 24
    assert {r["id"] for r in derived} == set(ids)
    assert len({r["text"] for r in original}) == 24
    for row in derived:
        source = ids[row["id"]]
        assert (source["text"], source["split"]) == (row["text"], row["source_split"])
        assert row["split"] == ("train" if source["split"] == "train" else "development")
    vocab = {c for row in original if row["split"] == "train" for c in row["text"]}
    formal = read(first / "outputs/formal-20260920/report.json")
    assert formal["vocabulary"][4:] == sorted(vocab)
    result = {}
    for split in ("train", "validation", "test"):
        docs = [r for r in original if r["split"] == split]
        count = sum(len(r["text"]) + 1 for r in docs)
        missing = sum(c not in vocab for r in docs for c in r["text"])
        metric = formal["data"][split]
        assert metric["documents"] == [r["id"] for r in docs]
        assert (count, missing) == (metric["targets"], metric["unknown_targets"])
        result[split] = dict(documents=len(docs), targets=count, unknown=missing)
    fixed = read(paired / "configs/predeclared.json")
    assert fixed["source_sha256"] == digest(first / "data/notes.jsonl")
    assert fixed["data_sha256"] == digest(paired / "data/notes-development.jsonl")
    assert fixed["no_unseen_test_set"] is True
    return dict(original=result, second_split=Counter(r["split"] for r in derived),
                matching_texts_by_id=len(derived), vocabulary=len(formal["vocabulary"]))


def replay(archive):
    bundle = read(HERE / "part07-bundle.json")
    runner.verify_files(bundle, archive)
    with TemporaryDirectory(prefix="part07-reader-") as temporary, ZipFile(archive) as z:
        top = Path(temporary)
        assert len(z.namelist()) == len(bundle["members"])
        assert all((top / name).resolve().is_relative_to(top) for name in z.namelist())
        z.extractall(top)
        folder = top / "first-training"
        first, paired = (folder / "labs" / name for name in ("30-first-lm-training", "32-training-upgrade"))
        splits = corpora(first, paired)
        tests = {}
        for lab, expected in ((first, 26), (paired, 21)):
            proc = runner.run(sys.executable, lab / "check_examples.py", folder)
            assert re.search(rf"Ran {expected} tests\b", proc.stderr) and proc.stderr.strip().endswith("OK")
            tests[lab.name] = expected
        print("corpus and self-checks passed", flush=True)

        def json_cli(path, *args):
            return json.loads(runner.run(sys.executable, path, folder, *args).stdout)

        probe = json_cli(first / "heldout_probe.py")
        assert (probe["steps"], probe["scheduled_evaluations"], probe["selected_step"]) == (200, 11, 60)
        assert (probe["original"]["unknown"], probe["changed"]["unknown"]) == (34, 194)
        official = read(first / "outputs/formal-20260920/report.json")
        assert abs(probe["original"]["selected_test_mean_nll"] - official["selected"]["test"]["mean_nll"]) < 1e-12
        print("both held-out interventions complete", flush=True)
        saved30 = json_cli(first / "verify_saved_run.py")
        assert saved30["status"] == "passed"
        saved30["run"] = str(Path(saved30["run"]).relative_to(folder).as_posix())
        print("lab30 saved-state reconstruction complete", flush=True)
        saved32 = json_cli(paired / "verify_saved.py")
        assert saved32["status"] == "passed" and saved32["cuda_executed"] is False
        print("lab32 saved-state reconstruction complete", flush=True)

        pair_run = folder / "my-context-comparison"
        runner.run(sys.executable, paired / "training_upgrade.py", folder, "--compare", "--output", pair_run)
        pair_record = read(pair_run / "comparison.json")
        assert all(pair_record["paired_checks"].values())
        for arm in ("context8", "context32"):
            new = read(pair_run / arm / "report.json")
            old = read(paired / "outputs/formal-20260920" / arm / "report.json")
            for field in ("history", "evaluations", "initial_parameter_hash", "best", "config"):
                assert new[field] == old[field], (arm, field)
        summary = [dict(history_limit=a["history_limit"], best=a["best"]) for a in pair_record["arms"]]
        listings = import_module("parts05-06-replay").verify_listings(folder, 7)
        for chapter in listings:
            for sample in chapter["runs"]:
                sample["stderr"] = sample["stderr"].replace(sys.prefix, "<reader-env>")
        assert [len(chapter["runs"]) for chapter in listings] == [3, 3, 2, 2]
        values = listings[1]["runs"][-1]["stdout"].splitlines()
        assert any("60" in v for v in values)
    return dict(python=sys.version.split()[0], torch=str(torch.__version__), archive=bundle["sha256"],
                members=len(bundle["members"]), bytes=bundle["bytes"], splits=splits, tests=tests,
                heldout_intervention=probe, saved_baseline=saved30, saved_context=saved32, context_retrain=summary,
                same_pair_controls=pair_record["paired_checks"], listings=listings, ordinary_python_listing=values)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("archive", type=Path, nargs="?", default=ROOT / "docs/public/labs/first-training/first-training.zip")
    args = parser.parse_args()
    result = replay(args.archive.resolve(strict=True))
    write(HERE / "part07-reader-replay.json", result)
    print(result["archive"], result["tests"], result["ordinary_python_listing"])
