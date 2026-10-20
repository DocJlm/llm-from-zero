"""Zero-training integration check of confirmation scoring using retained random-model checkpoints."""
from pathlib import Path
import argparse
import copy
import json
import shutil
import torch
from public_io_v1 import digest_file, identity, write_json, COMMON_SOURCES
from public_engine_v1 import read_checkpoint, load_weights
from public_confirm_v1 import score_candidates
from run_public_fixture_v1 import build, fixtures, TinyBytes
from task_v1 import require

HERE = Path(__file__).resolve().parent


def run(output):
    output = Path(output).resolve()
    require(not output.exists(), "confirmation fixture output already exists")
    output.mkdir(parents=True)
    sources = output/"source-before-execution"; sources.mkdir()
    for name in COMMON_SOURCES+["test_public_confirmation_v1.py", "run_public_fixture_v1.py"]:
        shutil.copyfile(HERE/name, sources/name)
    write_json(output/"before-execution.json", {"purpose": "confirmation CPU mechanism fixture",
        "sources": {p.name: digest_file(p) for p in sources.iterdir()}, "optimizer_updates": 0,
        "uses_prior_fixture_checkpoints": True, "does_not_migrate_or_resume_the_prior_training_identity": True})
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    previous = HERE/"results/public-pipeline-checks-v1"
    candidates = {}
    for key, method, step in [("base", "full", 0), ("full", "full", 3), ("lora", "lora", 3)]:
        path = previous/f"{method}-continuous"/f"step-{step:03}.pt"
        state, marker = read_checkpoint(path, digest_file(path))
        candidates[key] = {"identity": state["identity"], "checkpoint": marker}
    aliases = {"baseline": "base", "full-fixture": "full", "lora-fixture": "lora", "step0-fixture": "base"}
    write_json(output/"bound-before-fixture-evaluation.json", {"candidates": candidates, "aliases": aliases,
        "scope": "three actual random-model states and one base alias; not the public twelve-trial selection"})
    _, original = fixtures()
    datasets = {role.replace("validation", "confirmation"): copy.deepcopy(rows) for role, rows in original.items()}
    for rows in datasets.values():
        for row in rows:
            row["split"] = "confirmation"
    def load(entry):
        state, _ = read_checkpoint(entry["checkpoint"]["path"], entry["checkpoint"]["sha256"])
        model = build(entry["identity"]["method"])
        load_weights(model, state["weights"], entry["identity"]["method"], state["step"])
        return model
    result = score_candidates(candidates, aliases, datasets, TinyBytes(), "cpu", output,
                              "fixture-no-public-selection", load, maximum=4, eos_id=2, pad_id=127, context=64)
    require(result["scored_unique_models"] == 3 and len(result["reports"]) == 3, "base alias deduplicated")
    counts = {}
    for key, report in result["reports"].items():
        require(report["attempts"] == 7 and report["greedy_steps"] == 28, "all fixture rows/steps")
        path = Path(report["report"]["path"]).parent/"old-confirmation.jsonl"
        counts[key] = {r["task"]: r["score"]["correct"] for r in
                       [json.loads(line) for line in path.read_bytes().splitlines()]}
    for label, table in result["old_task_retention"].items():
        for task, cell in table.items():
            a, b = counts["base"][task], counts[aliases[label]][task]
            expected = {"kept": int(a and b), "lost": int(a and not b),
                        "gained": int(not a and b), "neither": int(not a and not b)}
            require(all(cell[k] == value for k, value in expected.items()), "independent four-cell recomputation")
            require(cell["retained_among_base_correct"] == (int(b) if a else None), "retention denominator")
    # One intentional loader error must create a retained failure, with no fictitious completed model.
    failed = output/"injected-failure"; failed.mkdir()
    def reject(_):
        raise ValueError("intentional fixture loader failure")
    try:
        score_candidates({"base": candidates["base"]}, {"baseline": "base"}, datasets, TinyBytes(),
            "cpu", failed, "fixture-no-public-selection", reject, maximum=4, eos_id=2, pad_id=127)
    except ValueError as error:
        require(str(error) == "intentional fixture loader failure", "expected injected failure")
    else:
        raise AssertionError("injected failure accepted")
    failure = json.loads((failed/"failure.json").read_bytes())
    require(failure["completed_models"] == [] and failure["optimizer_updates"] == 0, "failure accounting")
    require(all(digest_file(HERE/p.name) == digest_file(p) for p in sources.iterdir()), "sources changed")
    audit = {"passed": True, "scope": "CPU confirmation inner-loop fixture only; public GPU gate not bypassed",
        "unique_random_models": 3, "aliases": 4, "evaluation_rows": 21, "greedy_forward_calls": 84,
        "teacher_forced_rows": 21, "independent_retention_cells_checked": 6,
        "intentional_loader_failure_retained": True, "public_study": False,
        "actual_optimizer_updates": 0, "CUDA_or_collective": False, "report": identity(output/"report.json")}
    write_json(output/"audit.json", audit)
    print(json.dumps(audit))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True)
    run(parser.parse_args().output)
