"""Derive reader tables and paired original outputs from immutable Lab122 results; no model calls."""
from pathlib import Path
import hashlib
import json
import math
import subprocess

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT/"labs/122-capability-project"
OUT = LAB/"results/project-report-v1"


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def entry(path):
    raw = path.read_bytes()
    return {"path": path.relative_to(ROOT).as_posix(), "bytes": len(raw), "sha256": sha(raw)}


def read(path):
    return json.loads(path.read_bytes())


def write(path, value):
    with path.open("xb") as stream:
        stream.write((json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+"\n").encode())


assert not OUT.exists()
OUT.mkdir(parents=True)
scored = LAB/"results/generation-stage-v1/scored"
report = read(scored/"report.json")
sources = [entry(scored/"report.json"), entry(LAB/"contract-v1.json"),
           entry(LAB/"results/data-stage-v1/prepared/manifest.json")]
models, old_records, table, pairs = {}, {}, [], {}
for model, roles in report["results"].items():
    models[model] = {}
    old_records[model] = {}
    for role, result in roles.items():
        # Recompute the displayed NLL from the saved per-example contributions.
        teacher = result["teacher_forced"]
        examples = teacher["examples"]
        content_sum = math.fsum(r["content_nll_sum"] for r in examples)
        count = sum(r["content_targets"] for r in examples)
        assert count == teacher["content_targets"]
        assert math.isclose(content_sum, teacher["content_nll_sum"], abs_tol=1e-9)
        assert math.isclose(content_sum/count, teacher["content_mean_nll"], abs_tol=1e-12)
        models[model][role] = {"generation": result["generation"],
            "teacher_forced": {k: v for k, v in teacher.items() if k != "examples"}}
        if role.startswith("cpu-old-"):
            path = scored/model/(role+".jsonl")
            rows = [json.loads(line) for line in path.read_bytes().splitlines()]
            assert len(rows) == result["generation"]["attempts"]
            assert sum(r["score"]["correct"] for r in rows) == result["generation"]["counts"]["correct"]
            fields = ["id", "parent_id", "task", "case", "split", "normal_end", "stop_reason",
                      "sampled_ids", "text", "raw_hex", "decode_error", "illegal_protocol_ids", "score"]
            old_records[model][role] = [{k: row[k] for k in fields} for row in rows]
            sources.append(entry(path))
    table.append({"model": model,
        "new_validation_content_nll": roles["cpu-new-validation"]["teacher_forced"]["content_mean_nll"],
        "old_validation_content_nll": roles["cpu-old-validation"]["teacher_forced"]["content_mean_nll"],
        "new_confirmation_correct": roles["cpu-new-confirmation"]["generation"]["counts"]["correct"],
        "old_confirmation_correct": roles["cpu-old-confirmation"]["generation"]["counts"]["correct"],
        "old_train_correct": roles["cpu-old-train"]["generation"]["counts"]["correct"]})
for model in report["old_task_retention"]:
    pairs[model] = {}
    for role, tables in report["old_task_retention"][model].items():
        pairs[model][role] = {}
        before = {r["id"]: r for r in old_records["base"][role]}
        after = {r["id"]: r for r in old_records[model][role]}
        assert before.keys() == after.keys()
        for task, original in tables.items():
            cells = {k: [] for k in ["kept", "lost", "gained", "neither"]}
            for id_, old in before.items():
                if old["task"] != task:
                    continue
                a, b = old["score"]["correct"], after[id_]["score"]["correct"]
                cell = "kept" if a and b else "lost" if a else "gained" if b else "neither"
                cells[cell].append(id_)
            assert all(len(ids) == original[key] for key, ids in cells.items())
            denom = len(cells["kept"])+len(cells["lost"])
            assert original["retained_among_base_correct"] == (len(cells["kept"])/denom if denom else None)
            pairs[model][role][task] = {"summary": original, "ids": cells}
assert len(table) == 7 and report["attempts"] == 1120
assert sum(len(rows) for roles in old_records.values() for rows in roles.values()) == 560
evidence = {"schema": "lab122-project-reader-evidence-v1",
    "scope": "saved original CPU experiment only; neither public pretrained Qwen nor random-Qwen mechanism scores",
    "model_order": list(models), "models": models, "table_content_nll_excludes_eos": table,
    "old_records": old_records, "paired_old_records": pairs, "sources": sources,
    "selection": "all seven predetermined final models and all old-task rows; no score-based filtering",
    "omitted_from_compact_rows": ["prompt IDs and full step traces, preserved in source files"],
    "new_model_inference": 0, "new_optimizer_updates": 0}
write(OUT/"reader-evidence.json", evidence)
lines = ["| 模型 | 新开发正文NLL | 旧开发正文NLL | 新确认正确 | 旧确认正确 | 旧训练正确 |",
         "|---|---:|---:|---:|---:|---:|"]
for r in table:
    lines.append(f"| {r['model']} | {r['new_validation_content_nll']:.6f} | {r['old_validation_content_nll']:.6f} | "
                 f"{r['new_confirmation_correct']}/40 | {r['old_confirmation_correct']}/16 | {r['old_train_correct']}/48 |")
with (OUT/"cpu-table.md").open("xb") as stream:
    stream.write(("\n".join(lines)+"\n").encode())
markdown = (LAB/"PROJECT-REPORT-v1.md").read_text(encoding="utf-8")
assert "\n".join(lines[2:]) in markdown
write(OUT/"derivation.json", {
    "passed": True, "source": entry(Path(__file__)), "parent": subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=ROOT).decode().strip(), "sources": sources,
    "reader_evidence": entry(OUT/"reader-evidence.json"), "report_table": entry(OUT/"cpu-table.md"),
    "models": 7, "displayed_role_summaries": 35, "old_original_rows": 560,
    "paired_task_tables_recomputed": 36, "model_calls": 0, "optimizer_updates": 0,
    "note": "Derived presentation data, not a rerun of the saved generation or full independent model audit"})
print(json.dumps({"passed": True, "models": 7, "old_rows": 560, "pair_tables": 36,
                  "evidence_bytes": (OUT/"reader-evidence.json").stat().st_size}))
