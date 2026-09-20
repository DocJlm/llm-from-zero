"""Author checks for the original chapter; no model/quality/hardware measurement."""
from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
import json
import math
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
CHAPTER = ROOT / "research/reading/sft-drafts/choosing-adaptation.md"
OUT = ROOT / "research/reading/adaptation-intro-checks.json"


def main():
    raw = CHAPTER.read_text(encoding="utf-8")
    rows = []
    def check(name, condition, evidence):
        assert condition, name
        rows.append({"name": name, "passed": True, "evidence": evidence})

    blocks = re.findall(r"^```python\n(.*?)^```", raw, re.M | re.S)
    check("two_original_standard_library_blocks", len(blocks) == 2, len(blocks))
    outputs = []
    for index, block in enumerate(blocks, 1):
        stream = StringIO()
        namespace = {"__name__": "__chapter_example__"}
        with redirect_stdout(stream):
            exec(compile(block, f"{CHAPTER.name}:block{index}", "exec"), namespace)
        outputs.append({"index": index, "stdout": stream.getvalue(),
                        "sha256": sha256(block.encode()).hexdigest()})
    check("block1_printed_results", outputs[0]["stdout"] == "0.36\n0.34055\n0.986735\n0.20433\n", outputs[0]["stdout"])
    check("block2_presentations_and_updates", outputs[1]["stdout"] == "3600 14400 45\n", outputs[1]["stdout"])

    # Separately calculate the values from a single sequence event probability.
    answer_sum = -math.log(36 / 100)
    all_sum = -math.log(72 / 10000)
    check("conditional_chain_rule", math.isclose(all_sum, -math.log(.02) + answer_sum),
          {"answer_probability": .36, "joint_probability": .0072,
           "answer_nll": answer_sum, "all_nll": all_sum})
    check("three_target_answer_average", round(answer_sum / 3, 6) == .340550, answer_sum / 3)
    check("five_target_joint_average", round(all_sum / 5, 6) == .986735, all_sum / 5)
    check("wrong_denominator_is_rescaling", math.isclose(answer_sum / 5, (answer_sum / 3) * .6), answer_sum / 5)
    check("exercise2_without_end", round(-math.log(.4) / 2, 6) == .458145,
          {"prefix_probability": .4, "nll_sum": -math.log(.4), "mean": -math.log(.4) / 2})

    first, second = -math.log(.25), -math.log(.6561)
    token_mean, response_mean = (first + second) / 6, (first / 2 + second / 4) / 2
    check("exercise3_two_reductions", round(token_mean, 6) == .301289 and round(response_mean, 6) == .399254,
          {"first_sum": first, "second_sum": second, "token_mean": token_mean, "response_mean": response_mean})
    check("exercise3_weight_ratio", (4 / 6) / (2 / 6) == 2 and (.5 / 2) / (.5 / 4) == 2,
          {"token_reduction_answer_weight_ratio": 2, "response_reduction_short_per_token_ratio": 2})
    check("exercise4_original_examples_unchanged", 120 * 10 * 3 == 3600 and (120 // 5) * 3 == 72,
          {"unique_examples": 120, "answer_positions": 1200, "target_presentations": 3600, "updates_batch5": 72})
    weights = 500_000_000 * 2
    four = 500_000_000 * 4 * 4
    check("conditional_memory_ledger", round(weights / 2**30, 2) == .93 and round(four / 2**30, 2) == 7.45,
          {"weight_bytes_at_two_bytes": weights, "weight_GiB": weights / 2**30,
           "four_fp32_bytes": four, "four_fp32_GiB": four / 2**30,
           "not_included": ["activations", "temporaries", "runtime", "other_copies"]})
    check("one_point_five_billion_ledger", 1_500_000_000 * 4 * 4 == 24_000_000_000, 24_000_000_000)
    check("six_questions_and_solutions", len(re.findall(r"^### [1-6]\. ", raw, re.M)) == 6 and raw.count("<details>") == raw.count("</details>") == raw.count("<summary>查看解答</summary>") == 6, 6)
    check("no_nonexistent_lab_command", "Lab54" not in raw and "labs/54" not in raw, True)

    links = re.findall(r"(?:link: |\]\()(/zh-cn/[^)\n ]+)", raw)
    resolved = []
    for link in links:
        path = ROOT / "docs" / (link.lstrip("/") + ".md")
        assert path.is_file(), link
        resolved.append(link)
    check("existing_internal_links", bool(resolved), resolved)
    check("frontmatter_identity", "id: course-choosing-adaptation\n" in raw and "order: 1001\n" in raw and "part: 第十编 · 微调与后训练\n" in raw, "course-choosing-adaptation/1001")

    report = {"chapter": CHAPTER.relative_to(ROOT).as_posix(), "chapter_sha256": sha256(CHAPTER.read_bytes()).hexdigest(),
              "passed": True, "checks": rows, "count": len(rows), "python_blocks": outputs,
              "scope": "Two printed standard-library blocks, original arithmetic, structural/link checks; no training, model quality, GPU or website acceptance."}
    encoded = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if OUT.exists():
        assert OUT.read_text(encoding="utf-8") == encoded, "Existing report differs; preserve it and choose a new record."
        state = "verified_existing_identical"
    else:
        OUT.write_text(encoded, encoding="utf-8")
        state = "created"
    print(json.dumps({"state": state, "checks": len(rows), "passed": True, "chapter_sha256": report["chapter_sha256"]}))


if __name__ == "__main__":
    main()
