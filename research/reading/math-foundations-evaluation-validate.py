"""Execute every independent article block and audit actual saved evaluation data."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from collections import Counter
import hashlib
import json
import math
import re
import subprocess
import sys
import warnings

ROOT = Path(__file__).resolve().parents[2]
PAGES = [ROOT / "docs/zh-cn/course/03-math-ml" / name for name in (
    "data-splits-and-generalization.md", "classification-metrics-and-thresholds.md")]
report = {
    "date": "2026-09-19", "python": sys.version.split()[0],
    "examples": [], "checks": [],
    "not_checked": [
        "No real trained-model scores, language ability or calibration evaluated",
        "No macOS/Linux shell execution",
        "Shared site build, formula rendering and mobile QA belong to root agent",
        "scikit-learn package not installed; official documentation used only for definitions",
    ],
}
all_ids = set()
for path in (ROOT / "docs/zh-cn").rglob("*.md"):
    match = re.search(r"^id:\s*(.+)$", path.read_text(encoding="utf-8"), re.M)
    if match:
        all_ids.add(match.group(1).strip())
for page in PAGES:
    text = page.read_text(encoding="utf-8")
    prose = re.sub(r"\x60\x60\x60.*?\x60\x60\x60", "", text, flags=re.S)
    assert len(re.findall(r"^# ", prose, re.M)) == 1
    assert text.count("<details>") == text.count("</details>") == 6
    assert text.count("<summary>查看解答</summary>") == 6
    assert len(re.findall(r"^\x60\x60\x60", text, re.M)) % 2 == 0
    front = text.split("---", 2)[1]
    for ident in re.findall(r"^\s*- (?:id: )?(course-[a-z0-9-]+)$", front, re.M):
        assert ident in all_ids, ident
    local_links = re.findall(r"\]\(([^)]+)\)", text)
    local_links += re.findall(r"^\s+link:\s*(\S+)", front, re.M)
    for target in local_links:
        if target.startswith(("https://", "http://", "#")):
            continue
        local = target.split("#")[0]
        path = (ROOT / "docs/public" / local.lstrip("/")) if local.startswith("/images/") else page.parent / local
        if not path.suffix:
            path = path.with_suffix(".md")
        assert path.exists(), (page.name, target)
    blocks = re.findall(r"\x60\x60\x60python\n(.*?)\n\x60\x60\x60", text, re.S)
    for i, code in enumerate(blocks, 1):
        namespace = {}
        output = StringIO()
        with warnings.catch_warnings(), redirect_stdout(output):
            warnings.simplefilter("error")
            exec(compile(code, f"{page.name}:block{i}", "exec"), namespace)
        if page == PAGES[0] and i == 1:
            assert namespace["evaluate"](namespace["paragraph_train"], namespace["paragraph_validation"])[0] == 1
            assert namespace["evaluate"](namespace["document_train"], namespace["document_validation"])[0] == .5
        if page == PAGES[0] and i == 2:
            assert output.getvalue().strip() == "发现重复： A1 X1"
        if page == PAGES[0] and i == 3:
            assert namespace["mean"] == 2
            assert namespace["leaky_mean"] == 26.5
            assert math.isclose(namespace["validation_scaled"][0], 120.024997, abs_tol=5e-7)
        if page == PAGES[1] and i == 1:
            assert namespace["matrix"] == [[4, 1], [2, 3]]
        if page == PAGES[1] and i == 2:
            assert math.isclose(namespace["macro"], 28 / 45)
            assert math.isclose(namespace["weighted"], 92 / 135)
            assert math.isclose(namespace["micro"], 2 / 3)
        if page == PAGES[1] and i == 3:
            assert namespace["chosen"] == .3
            result = namespace["evaluate"](namespace["test_p"], namespace["test_y"], .3)
            assert math.isclose(result["f1"], 4 / 7)
        if page == PAGES[1] and i == 4:
            assert namespace["mean_probability"] == .8
            assert namespace["positive_frequency"] == .8
        report["examples"].append({"page": str(page.relative_to(ROOT)), "block": i, "stdout": output.getvalue()})
    report["checks"].append(f"{page.name}: headings/fences/6 answers/metadata ids/local links pass")
assert len(report["examples"]) == 7

run = subprocess.run(
    [sys.executable, "-X", "utf8", "check_examples.py"],
    cwd=ROOT / "labs/10-evaluation", capture_output=True, text=True,
    encoding="utf-8", check=True)
assert "Ran 22 tests" in run.stderr and "\nOK\n" in run.stderr
report["checks"].append({"lab_tests": run.stderr, "stdout": run.stdout})

saved_path = ROOT / "research/reading/math-foundations-evaluation-run-20260919/report.json"
saved = json.loads(saved_path.read_text(encoding="utf-8"))
assert saved["config"]["script_sha256"] == hashlib.sha256(
    (ROOT / "labs/10-evaluation/evaluation.py").read_bytes()).hexdigest()

def audit_binary(labels, guesses, observed):
    # Direct set intersections, independent of the lab's matrix accumulation.
    real_pos = {i for i, y in enumerate(labels) if y == 1}
    predicted_pos = {i for i, y in enumerate(guesses) if y == 1}
    tp = len(real_pos & predicted_pos)
    fp = len(predicted_pos - real_pos)
    fn = len(real_pos - predicted_pos)
    tn = len(labels) - len(real_pos | predicted_pos)
    assert observed["matrix"] == [[tn, fp], [fn, tp]]
    for key, value in {"tp": tp, "fp": fp, "fn": fn, "tn": tn}.items():
        assert observed[key] == value
    denominators = {"precision": tp + fp, "recall": tp + fn, "f1": 2 * tp + fp + fn}
    for key, denominator in denominators.items():
        expected = (2 * tp if key == "f1" else tp) / denominator if denominator else None
        assert observed[key] == expected
    assert observed["accuracy"] == (tp + tn) / len(labels)

by_id = {r["id"]: r for r in saved["documents"]}
for name in ("paragraph", "document"):
    result = saved["splits"][name]
    train = [by_id[i] for i in result["train_ids"]]
    validation = [by_id[i] for i in result["validation_ids"]]
    mapping = {}
    for doc in {r["doc"] for r in train}:
        labels = [r["label"] for r in train if r["doc"] == doc]
        mapping[doc] = sorted(set(labels), key=lambda x: (-labels.count(x), x))[0]
    all_labels = [r["label"] for r in train]
    fallback = sorted(set(all_labels), key=lambda x: (-all_labels.count(x), x))[0]
    guesses = [mapping.get(r["doc"], fallback) for r in validation]
    assert result["mapping"] == mapping and result["fallback"] == fallback
    assert result["predictions"] == guesses
    audit_binary([r["label"] for r in validation], guesses, result["metrics"])
report["checks"].append("Both split predictions/lookup maps recomputed from saved raw rows and IDs")

hand = saved["hand_binary"]
audit_binary(hand["labels"], hand["predictions"], hand["metrics"])
holdout = saved["holdout"]
validation = holdout["validation_data"]
for candidate in holdout["validation_candidates"]:
    guesses = [int(p >= candidate["threshold"]) for p in validation["probabilities"]]
    audit_binary(validation["labels"], guesses, candidate)
best = max(holdout["validation_candidates"], key=lambda r: (r["f1"] or 0, r["threshold"]))
assert best["threshold"] == holdout["threshold"] == .3
test = holdout["test_data"]
audit_binary(test["labels"], [int(p >= holdout["threshold"]) for p in test["probabilities"]], holdout["test"])

multi = saved["multiclass"]
matrix = [[sum(a == i and b == j for a, b in zip(multi["labels"], multi["predictions"]))
           for j in (0, 1, 2)] for i in (0, 1, 2)]
assert matrix == multi["metrics"]["matrix"] == [[4, 1, 0], [1, 1, 0], [0, 1, 1]]
for row, expected in zip(multi["metrics"]["per_class"],
                         ((.8, .8, .8), (1 / 3, .5, .4), (1, .5, 2 / 3))):
    for key, value in zip(("precision", "recall", "f1"), expected):
        assert math.isclose(row[key], value)
assert math.isclose(multi["metrics"]["macro"]["f1"], 28 / 45)
assert math.isclose(multi["metrics"]["weighted"]["f1"], 92 / 135)
assert math.isclose(multi["metrics"]["micro"]["f1"], 2 / 3)

preprocessing = saved["preprocessing"]
assert preprocessing["mean"] == sum(preprocessing["train"]) / len(preprocessing["train"]) == 2
assert math.isclose(preprocessing["scale"], math.sqrt(2 / 3))
assert preprocessing["leaky_mean"] == 26.5
calibration = saved["calibration"]
assert calibration["bins"][0]["count"] == 0
assert calibration["bins"][0]["positive_frequency"] is None
assert calibration["bins"][1]["count"] == len(calibration["labels"]) == 10
assert calibration["bins"][1]["positive_frequency"] == sum(calibration["labels"]) / 10 == .8
assert calibration["bins"][1]["mean_probability"] == math.fsum(calibration["probabilities"]) / 10 == .8
report["checks"].append("Persisted hand/multiclass/threshold/test/preprocessing/calibration results recomputed")
report["saved_report"] = str(saved_path.relative_to(ROOT))
report["saved_report_sha256"] = hashlib.sha256(saved_path.read_bytes()).hexdigest()
target = ROOT / "research/reading/math-foundations-evaluation-validation.json"
target.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print("Verified 7 independent article blocks, 22 lab checks, 12 answer containers and saved raw-data report; answer reasoning was reviewed separately by hand.")
