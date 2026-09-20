"""One bounded standard-library check for 1112; never imports a Lab module.

Six fixed hypothetical arithmetic groups; adopted saved-report relationships;
read-only SHA identities and Markdown structure. No training, model inference,
sampling, autograd, finite differences, checkpoint deserialization or subprocess.
The explicit new output is created exclusively and cannot overwrite an old run.
"""
from __future__ import annotations

import argparse
from fractions import Fraction as F
import hashlib
import json
import math
from pathlib import Path
import re
import sys


def require(condition, message):
    if not condition:
        raise ValueError(message)


def identity(root, relative):
    raw = (root / relative).read_bytes()
    return {"path": relative, "bytes": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    output = Path(args.output).resolve()
    require(output.parent == root / "research" / "reading", "Output must stay in assigned reading directory")
    require(output.name.startswith("reasoning-evaluation-course-"), "Assigned prefix required")
    require(not output.exists(), "Refusing existing output before checks")
    groups = []

    # 1. Two separately labelled hypothetical settings: components and mix.
    reward_before = (8 + F(1, 10) * 10) / 20
    reward_after = (8 + F(1, 10) * 18) / 20
    mix_before = F(1, 2) * F(9, 10) + F(1, 2) * F(3, 10)
    mix_after = F(3, 4) * F(9, 10) + F(1, 4) * F(3, 10)
    require((reward_before, reward_after, mix_before, mix_after) ==
            (F(45, 100), F(49, 100), F(6, 10), F(75, 100)), "Reward arithmetic")
    groups.append({"name": "1-reward-components-and-separate-sampling-mix",
                   "hypothetical": True, "rewards": [str(reward_before), str(reward_after)],
                   "mix": [str(mix_before), str(mix_after)]})

    # 2. Exactly the nested status contract given in the text.
    n, terminated, valid, correct = 20, 18, 15, 9
    buckets = [n-terminated, terminated-valid, valid-correct, correct]
    require(buckets == [2, 3, 6, 9] and sum(buckets) == n, "Status partition")
    require(F(correct, n) == F(valid, n) * F(correct, valid) == F(45, 100), "Status denominators")
    groups.append({"name": "2-status-denominators", "hypothetical": True,
                   "buckets": buckets, "all_accuracy": str(F(correct, n)),
                   "valid_accuracy": str(F(correct, valid)), "valid_rate": str(F(valid, n))})

    # 3. Fixed supplied KL values, not calculated from any model distribution.
    lengths = [2, 8]
    per_token = [F(1, 10), F(1, 100)]
    sums = [a*b for a, b in zip(lengths, per_token)]
    reductions = [sum(sums)/sum(lengths), sum(sums)/len(lengths), sum(per_token)/len(lengths)]
    require(reductions == [F(28, 1000), F(14, 100), F(55, 1000)], "KL reductions")
    groups.append({"name": "3-fixed-KL-reductions", "hypothetical": True,
                   "lengths": lengths, "sums": list(map(str, sums)),
                   "token_sumperanswer_meanperanswer": list(map(str, reductions))})

    # 4. Four prespecified equiprobable outcomes; not a stochastic simulation.
    pairs = [(F(55, 100), F(55, 100)), (F(55, 100), F(65, 100)),
             (F(65, 100), F(55, 100)), (F(65, 100), F(65, 100))]
    require(sum(a for a, _ in pairs)/4 == sum(b for _, b in pairs)/4 == F(6, 10), "Unselected means")
    selected = sum(max(a, b) for a, b in pairs)/4
    require(selected == F(625, 1000), "Selection maximum mean")
    groups.append({"name": "4-fixed-four-outcome-selection", "hypothetical": True,
                   "individual_mean": "3/5", "maximum_mean": str(selected),
                   "assumptions": "Independent two-point errors, four equiprobable outcomes; no real seed evidence"})

    # 5. Paired count identity; no confidence interval or significance claim.
    both, lost, gained, neither = 9, 3, 5, 3
    count = both + lost + gained + neither
    before, after = F(both+lost, count), F(both+gained, count)
    require((count, before, after, after-before) == (20, F(6, 10), F(7, 10), F(1, 10)), "Paired table")
    require(after-before == F(gained-lost, count), "Paired difference")
    groups.append({"name": "5-paired-counts", "hypothetical": True,
                   "before_after_difference": list(map(str, [before, after, after-before])),
                   "lost": lost, "gained": gained})

    # 6. Hypothetical evaluation budget, separate from actual saved Lab counters.
    require(2*20*4 == 160 and 20+20*4 == 100, "Evaluation attempts")
    groups.append({"name": "6-evaluation-budget", "hypothetical": True,
                   "two_models_four_each_generated": 160, "one_and_four_generated": 100,
                   "per_candidate_scoring_jobs_for_four_each": 160})

    handoff_path = "research/reading/rl-training-course-numerical-handoff.json"
    handoff = json.loads((root/handoff_path).read_text(encoding="utf-8"))
    require(identity(root, handoff_path)["sha256"] ==
            "af0b9295852039a8d6a6631217fcda87db016dec195caa2b5f9c10f4bd1881fa", "Known numerical handoff")
    adopted_paths = ["labs/65-small-reward-training/README.md",
                     "labs/65-small-reward-training/results/reference-v1/main/report.json",
                     "labs/65-small-reward-training/results/reference-v1/checks/final-report.json",
                     "labs/65-small-reward-training/results/reference-v1/checks/selection-before-test.json"]
    expected = {row["path"]: row for row in handoff["artifacts"]}
    adopted_identities = [identity(root, p) for p in adopted_paths]
    for row in adopted_identities:
        require(row == expected[row["path"]], f"Adopted identity: {row['path']}")
    report = json.loads((root/adopted_paths[1]).read_text(encoding="utf-8"))
    final = json.loads((root/adopted_paths[2]).read_text(encoding="utf-8"))
    selection = json.loads((root/adopted_paths[3]).read_text(encoding="utf-8"))
    evaluation_rows = []
    for row in report["evaluations"]:
        nll = row["validation_nll"]["summary"]["equation"]
        require(nll["targets"] == 32 and nll["examples"] == 16, "NLL target units")
        require(math.isclose((nll["content_sum"]+nll["eos_sum"])/32, nll["mean_nll"],
                             rel_tol=0, abs_tol=1e-15), "Saved NLL aggregate")
        evaluation_rows.append({"outer": row["outer"], "rl_update": row["rl_update"],
                                "equation_NTFC": [row["validation_equation"][k] for k in ("N", "T", "F", "C")],
                                "equation_nll": nll["mean_nll"],
                                "retained_copy_C": row["retained_train_copy"]["C"],
                                "new_copy_C": row["validation_copy"]["C"]})
    require([r["outer"] for r in evaluation_rows] == [0, 4, 8, 12], "Four planned evaluations")
    require(all(r["equation_NTFC"] == [16, 16, 16, 6] and r["retained_copy_C"] == 2
                and r["new_copy_C"] == 0 for r in evaluation_rows), "Adopted evaluation table")
    require(selection["selected_outer"] == 0 and selection["baseline_hash"] == selection["selected_hash"], "Selected baseline")
    require(len(final["test"]) == 1, "Single deduplicated test model")
    test = final["test"][0]
    require([test["equation"][k] for k in ("N", "T", "F", "C")] == [16,16,16,6], "Test equation")
    require([test["copy"][k] for k in ("N", "T", "F", "C")] == [2,2,2,0], "Test copy")
    examples = {row["prompt"]: row for task in ("equation", "copy") for row in test[task]["records"]}
    require(examples["0+6=7?"]["symbols"] == ["Y", "<eos>"] and
            examples["C:8"]["symbols"] == ["1", "<eos>"], "Quoted actual bad outputs")
    require(len(final["checks"]) == 12 and all(r["passed"] for r in final["checks"]), "Stored check results only")
    history = report["history"]
    require(len(history) == 24 and all(r["parameter_changed"] for r in history), "Recorded changes")
    first = history[0]
    last = history[-1]
    require(first["reference_kl_token_mean"] == 0 and first["gradient_norm_before_clip"] > 0, "First recorded signal")
    require(math.isclose(last["reference_kl_token_mean"] * last["valid_actions"] / last["fixed_denominator"] * 0.02,
                         last["weighted_reference_kl"], rel_tol=0, abs_tol=1e-15), "Recorded KL two reductions")
    first_updates = history[::2]
    require([r["correct_responses"] for r in first_updates] == [12,7,8,11,9,5,13,5,10,4,8,10], "Reported batch rewards")
    require(sum(r["mixed_reward_groups"] for r in first_updates) == 29, "Recorded mixed groups")
    require(all(length == 2 for row in report["rollouts"] for length in row["lengths"]), "Saved response lengths")
    require(all(stop == "eos" for row in report["rollouts"] for stop in row["stop_reasons"]), "Saved stop reasons")
    require(sum(a != 0 for row in report["rollouts"] for a in row["advantages"]) == 116, "Saved nonzero A count")
    require(final["total_counts"]["backward_completed"] == 129 and final["total_counts"]["rollout_responses"] == 304
            and final["total_counts"]["rollout_tokens"] == 608 and final["total_counts"]["greedy_responses"] == 162
            and final["total_counts"]["greedy_tokens"] == 324, "Adopted total counters")
    saved = {"reading_scope": "Selected saved fields and supplied relationships only; not replaying author checks",
             "validation": evaluation_rows, "selection": selection, "stored_checks": [{"name": r["name"], "passed": r["passed"]} for r in final["checks"]],
             "main_status_historical": report["status"], "completed_status": final["status"],
             "first_update": first, "last_update": last,
             "quoted_bad_examples": [examples["0+6=7?"], examples["C:8"]],
             "total_counts": final["total_counts"],
             "main_counts": final["main_execution"]["counts"],
             "resumed_counts": final["resume_execution"]["counts"],
             "checker_counts": final["checker_execution"]["counts"]}

    chapter_path = "research/reading/reasoning-evaluation-course-1112.md"
    chapter = (root/chapter_path).read_text(encoding="utf-8")
    require(chapter.count("<details>") == chapter.count("</details>") == 6, "Six answer folds")
    require(len(re.findall(r"^## [1-8]\.", chapter, flags=re.M)) == 8, "Eight numbered sections")
    require("<!--" not in chapter and "待真实交接" not in chapter, "No draft placeholder")
    display_delimiters = len(re.findall(r"^\$\$$", chapter, flags=re.M))
    require(display_delimiters % 2 == 0, "Display delimiter pairs")
    inline = re.sub(r"\$\$.*?\$\$", "", chapter, flags=re.S)
    inline_dollars = len(re.findall(r"(?<!\\)\$", inline))
    require(inline_dollars % 2 == 0, "Inline delimiter pairs")
    links = sorted(set(re.findall(r"\]\((/zh-cn/[^)#]+)(?:#[^)]*)?\)", chapter)))
    pending_root_integration = {"/zh-cn/course/11-reinforcement/small-reward-training", "/zh-cn/course/11-reinforcement/rl-resource-costs"}
    require(all((root/"docs"/(link.lstrip("/")+".md")).exists() or link in pending_root_integration for link in links), "Known body link destinations")
    source_paths = ["research/curriculum-reinforcement.md",
                    "docs/zh-cn/course/11-reinforcement/answer-verifiers.md",
                    "docs/zh-cn/course/11-reinforcement/test-time-compute.md",
                    "docs/zh-cn/course/10-finetuning/checking-retained-abilities.md",
                    "research/reading/r1-primary-teaching-notes.md",
                    "research/reading/process-verifier-primary-notes.md",
                    "research/reading/testtime-primary-self-consistency-notes.md",
                    "research/reading/testtime-course-chapter-source-scope.json",
                    "research/reading/retention-review-statistical-check.md",
                    "research/reading/retention-review-design.md",
                    "research/reading/math-foundations-evaluation-notes.md",
                    ".references/r1-primary/arxiv-v2/page-036.txt",
                    ".references/r1-primary/arxiv-v2/page-036.png",
                    ".references/r1-primary/arxiv-v2/page-040.txt"]
    result = {"schema": "reasoning-evaluation-course-check-v1", "status": "passed",
              "python": sys.version, "script": identity(root, "research/reasoning-evaluation-course-check.py"),
              "chapter": identity(root, chapter_path), "fixed_arithmetic_groups": groups,
              "saved_evidence": saved, "adopted_lab_identities": adopted_identities,
              "lab_handoff": identity(root, handoff_path),
              "read_source_identities": [identity(root, p) for p in source_paths],
              "markdown": {"sections": 8, "answers": 6, "display_math": display_delimiters//2,
                           "inline_math": inline_dollars//2, "body_links": links,
                           "root_assigned_integration_paths": sorted(pending_root_integration)},
              "execution_limits": {"model_calls": 0, "author_module_imports": 0, "training": 0,
                                   "sampling": 0, "FD_or_autograd": 0, "checkpoint_deserialization": 0,
                                   "new_confidence_intervals": 0, "full_Lab65_source_audit": False}}
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(json.dumps({"status": "passed", "groups": len(groups), "chapter": result["chapter"],
                      "markdown": result["markdown"], "output": str(output)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
