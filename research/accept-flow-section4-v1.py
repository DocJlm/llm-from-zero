"""Accept selected reading, two candidate sections and finite algebra evidence only."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
PARENT = "50713292268853138117c3e73d406c5451011cdb"
OUT = "research/flow-section4-acceptance-v1.json"
LAB = "labs/111-flow-matching/"
CANDIDATE = "research/reading/multimodal-flow-course-candidate.md"
assert not (ROOT / OUT).exists()


def raw(p):
    return (ROOT / p).read_bytes()


def read(p):
    return json.loads(raw(p))


def sha(b):
    return hashlib.sha256(b).hexdigest()


def ident(p):
    b = raw(p)
    return {"path": p, "bytes": len(b), "sha256": sha(b)}


def verify(r):
    assert ident(r["path"]) == {k: r[k] for k in ("path", "bytes", "sha256")}, r["path"]


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def paths(*args):
    return set(filter(None, git(*args).decode("utf-8").split("\0")))


assert git("rev-parse", "HEAD").decode().strip() == PARENT
assert not git("diff", "--cached", "--name-only")
mutable = {"HANDOFF.md", "research/curriculum-multimodal.md", "research/implementation-log.md",
           CANDIDATE, "research/reading/multimodal-flow-intake-v1.md", LAB + "README.md"}
prior_name = "research/flow-intake-acceptance-v1.json"
prior = read(prior_name)
preserved = {r["path"]: r for r in prior["prior_bound_files_preserved"] + prior["files"] + [ident(prior_name)]
             if r["path"] not in mutable}
for r in preserved.values():
    verify(r)
assert raw("research/implementation-log.md").startswith(git("show", PARENT + ":research/implementation-log.md"))
assert raw("docs/.vitepress/theme/data/catalog.json") == git("show", PARENT + ":docs/.vitepress/theme/data/catalog.json")
assert not (ROOT / "docs/zh-cn/course/16-multimodal/flow-matching.md").exists()
catalog = read("docs/.vitepress/theme/data/catalog.json")
assert len(catalog) == 246 and sum(p["kind"] != "navigation" for p in catalog) == 239

paper_manifest = read("research/manifests/multimodal-flow-rf-guide-v1.json")
code_manifest = read("research/manifests/multimodal-flow-rf-code-v1.json")
assert paper_manifest["complete"] and code_manifest["complete"]
assert not paper_manifest["failures"] and not code_manifest["failures"]
assert paper_manifest["model_runs"] == code_manifest["model_runs"] == 0
assert len(paper_manifest["files"]) == 2 and len(code_manifest["files"]) == 15
for r in paper_manifest["files"] + paper_manifest["derived"] + code_manifest["files"] + code_manifest["derived"]:
    verify(r)
for r in code_manifest["files"]:
    b = raw(r["path"])
    assert hashlib.sha1(b"blob " + str(len(b)).encode() + b"\0" + b).hexdigest() == r["blob_sha"]
assert code_manifest["commit"] == "5a1fd4dd3ea7db764ce370a84ce35f9c8b15fde6"

ledger = read("research/reading/multimodal-flow-rf-guide-v1-ledger.json")
assert ledger["rf_paper"]["full_paper_text_and_images"]
assert [p["page"] for p in ledger["rf_paper"]["pages"]] == list(range(1, 42))
assert not ledger["guide_paper"]["full_paper_text_and_images"]
assert [p["page"] for p in ledger["guide_paper"]["pages"]] == list(range(1, 4)) + list(range(25, 35)) + list(range(71, 76))
assert ledger["guide_paper"]["unread_pages"] == [[4, 24], [35, 70], [76, 83]]
for source in ("rf_paper", "guide_paper"):
    for p in ledger[source]["pages"]:
        verify(p["text"])
        verify(p["image"])
        assert p["observation"] and p["status"] == "text_read_and_page_image_viewed"
for r in ledger["code"]["files"]:
    verify(r)
    assert r["observation"] and r["lines_read"][0] == 1
assert len(ledger["code"]["files"]) == 15 and ledger["code"]["full_selected_text_lines"] == 1633
assert not ledger["code"]["whole_repository_read"] and not ledger["code"]["executed"]

numerical = read(LAB + "results/a-paths-reflow-v1.json")
verify(numerical["script"])
for r in numerical["inputs"]:
    verify(r)
assert numerical["passed"] == numerical["total"] == len(numerical["cases"]) == 14
assert all(c["passed"] for c in numerical["cases"])
assert numerical["model_runs"] == numerical["optimizer_steps"] == numerical["network_calls"] == 0
assert not numerical["GPU_used"] and not numerical["upstream_code_executed"]
cases = {r["name"]: r["evidence"] for r in numerical["cases"]}
assert abs(cases["gaussian_squared_cost_drop_equals_S_plus_V"]["energy_identity_residual"]) < 1e-11
assert cases["straight_fixed_point_need_not_be_global_OT"]["analytic_squared_cost"] == 4
assert cases["straight_fixed_point_need_not_be_global_OT"]["identity_map_squared_cost"] == 0
assert cases["author_config_arithmetic_only_not_runtime"]["whole_batches_pairs"] == 9984
assert cases["author_config_arithmetic_only_not_runtime"]["fresh_range_zero_through_n_iters_updates"] == 1300002

static = read("research/flow-candidate-static-v2.json")
verify(static["candidate"])
assert (static["completed_sections"], static["subsections"], static["math"], static["display_math"], static["tables"], static["sources"]) == (4, 61, 427, 60, 2, 7)
assert not static["warnings"] and static["sections12_preserved"] and static["sections12_bytes"] == 21705
old_candidate = git("show", PARENT + ":" + CANDIDATE)
marker = "## 1. 给当前数组配上此刻该走的方向".encode()
old_body = old_candidate[old_candidate.index(marker):]
new_body = raw(CANDIDATE)[raw(CANDIDATE).index(marker):]
assert new_body.startswith(old_body) and len(old_body) == 21705
review = read("research/reading/multimodal-flow-author-review-sections34-v1.json")
verify(review["candidate"])
assert review["full_text_tools"] == ["73a625", "eb88e7"] and review["corrections_after_review"] == 0
assert not review["independent_review"] and not review["whole_chapter_complete"] and not review["formal_page_review"]
for link in re.findall(r"\]\(([^)#]+)(?:#[^)]*)?\)", raw(LAB + "README.md").decode()):
    if not link.startswith(("http://", "https://")):
        assert (ROOT / LAB / link).exists(), link
suffix = raw("HANDOFF.md").split("下方保留历史迁移记录。".encode(), 1)[1]
assert len(suffix) == 12558 and sha(suffix) == "1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2"

new = {LAB + "a_paths_reflow.py", LAB + "results/a-paths-reflow-v1.json"}
new |= {"research/" + p for p in [
    "accept-flow-section4-v1.py", "acquire-flow-rf-code-v1.py", "acquire-flow-rf-guide-v1.py",
    "check-flow-candidate-v2.mjs", "flow-candidate-static-v2.json", "record-flow-rf-guide-v1.py",
    "manifests/multimodal-flow-rf-code-v1.json", "manifests/multimodal-flow-rf-guide-v1.json",
    "reading/multimodal-flow-rf-guide-v1.md", "reading/multimodal-flow-rf-guide-v1-ledger.json",
    "reading/multimodal-flow-author-review-sections34-v1.json"]}
assert paths("ls-files", "--others", "--exclude-standard", "-z") == new
assert paths("diff", "--name-only", "-z") == mutable
files = sorted(new | mutable)
report = {
    "created_at": datetime.now(timezone.utc).isoformat(), "parent": PARENT, "goal_status": "active",
    "previous_goal_turn_classification": "progress", "current_goal_turn_classification": "progress",
    "scope": "RF v1 whole-paper and selected Guide/code reading; candidate sections3-4; finite algebra checks",
    "reading": {"RF_pages_text_and_images": 41, "Guide_pages_text_and_images": 18, "Guide_total_pages": 83,
                "RF_selected_text_files": 15, "RF_selected_text_lines": 1633, "whole_RF_repository_read": False,
                "ledger": ident("research/reading/multimodal-flow-rf-guide-v1-ledger.json")},
    "candidate": ident(CANDIDATE), "completed_sections": 4, "subsections": 61,
    "sections12_preserved": {"bytes": len(old_body), "sha256": sha(old_body)},
    "static": ident("research/flow-candidate-static-v2.json"), "static_tool": "43c4a5",
    "author_review": ident("research/reading/multimodal-flow-author-review-sections34-v1.json"),
    "author_read_tools": ["73a625", "eb88e7"],
    "numerical": ident(LAB + "results/a-paths-reflow-v1.json"), "numerical_tool": "d9805a",
    "numerical_readback_tool": "98b1f9", "new_finite_checks_passed": 14, "cumulative_finite_checks": 25,
    "model_runs": 0, "optimizer_steps": 0, "GPU_used": False, "upstream_code_executed": False,
    "historical_author_experiment_execution_verified": False, "old_checks_rerun": False,
    "new_Datawhale_reading_credit": False, "new_independent_review": False,
    "formal1615": False, "site_content_pages": 239, "site_navigation_pages": 7,
    "site_build_or_browser_rerun": False, "private_repo_check_tool": "0346b6", "public_release": False,
    "pending": ["Guide adopted solver/likelihood sections and modern image-flow primary sources", "sections5-8 and six full answers",
                "original Lab111 material and full A/B/C/D designs", "interactions and formal1615 integration/browser validation",
                "remaining multimodal,part17,families,paper/blog and Datawhale reading, whole first-edition public release"],
    "handoff_history": {"bytes": len(suffix), "sha256": sha(suffix)},
    "prior_bound_files_preserved": list(preserved.values()), "files": [ident(p) for p in files],
    "staged_validation": {"expected_files_with_receipt": len(files) + 1, "require_index_exact_bytes": True}}
(ROOT / OUT).write_bytes((json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode())
print(json.dumps({"accepted": True, "files_including_receipt": len(files) + 1, "prior_files_preserved": len(preserved),
                  "new_finite_checks": 14, "candidate_subsections": 61, "formal1615": False}))
