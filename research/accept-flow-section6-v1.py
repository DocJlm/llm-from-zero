"""Accept candidate sections5-6, actual reading and bounded CPU evidence; not formal chapter completion."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
PARENT = "74a9c5e7e5f5c8835f4541ffb5452643adac983a"
OUT = "research/flow-section6-acceptance-v1.json"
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
prior_name = "research/flow-section4-acceptance-v1.json"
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

source_manifest = read("research/manifests/multimodal-flow-sd3-solvers-v1.json")
ode_manifest = read("research/manifests/multimodal-flow-ode-runtime-v1.json")
for manifest in (source_manifest, ode_manifest):
    assert manifest["complete"] and not manifest["failures"] and manifest["model_runs"] == 0
    for r in manifest["files"] + manifest.get("derived", []) + manifest.get("metadata", []):
        verify(r)
        if "blob_sha" in r:
            b = raw(r["path"])
            assert hashlib.sha1(b"blob " + str(len(b)).encode() + b"\0" + b).hexdigest() == r["blob_sha"]
assert source_manifest["paper_pages"] == 28 and len(source_manifest["files"]) == 6
assert source_manifest["commit"] == "883b836841679d8791a5e346c861dd914fbb618d"
assert len(ode_manifest["files"]) == 23 and ode_manifest["commit"] == "657943acefa826ef04c025ebeb1ff5e9d60dc268"

ledger_path = "research/reading/multimodal-flow-sd3-solvers-v1-ledger.json"
ledger = read(ledger_path)
assert ledger["SD3_paper"]["full_paper_text_and_images_read"] and not ledger["SD3_paper"]["arxiv_v1_full_read"]
verify(ledger["SD3_paper"]["source"])
assert [p["page"] for p in ledger["SD3_paper"]["pages"]] == list(range(1, 29))
assert [p["page"] for p in ledger["Guide_new_pages"]] == list(range(11, 16))
for p in ledger["SD3_paper"]["pages"] + ledger["Guide_new_pages"]:
    verify(p["text"])
    verify(p["image"])
    assert p["observation"] and p["status"] == "full_page_text_and_image_read"
old_guide = set(p["page"] for p in read("research/reading/multimodal-flow-rf-guide-v1-ledger.json")["guide_paper"]["pages"])
assert set(ledger["Guide_cumulative_read_pages"]) == old_guide | set(range(11, 16))
assert len(ledger["Guide_cumulative_read_pages"]) == ledger["Guide_cumulative_count"] == 23
assert not ledger["Guide_full_paper_read"] and not ledger["new_Datawhale_credit"]
for field, file_count, lines in (("SD3_code", 5, 1351), ("ODE_code", 13, 1810)):
    rows = ledger[field]["files"]
    assert len(rows) == file_count and sum(r["lines_read"][1] for r in rows) == lines == ledger[field]["lines"]
    assert not ledger[field]["whole_repository_read"]
    for r in rows:
        verify(r["source"])
        assert r["lines_read"][0] == 1 and r["observation"]

first = read(LAB + "results/a-solvers-sd3-v1.json")
follow = read(LAB + "results/a-likelihood-fp32-v1.json")
verify(first["script"])
verify(follow["script"])
verify(follow["previous_report"])
for r in first["inputs"]:
    verify(r)
for r in first["source_extractions"] + follow["source_extractions"]:
    verify(r["source"])
assert first["total"] == len(first["cases"]) == 16 and first["passed"] == 15
failed = [c for c in first["cases"] if not c["passed"]]
assert len(failed) == 1 and failed[0]["name"] == "Guide_exact_divergence_image_shape_limit"
assert failed[0]["message"] == "expected scalar type Double but found Float"
assert "ut_dot_z = torch.einsum" in failed[0]["traceback"]
assert follow["passed"] and follow["completed_checks"] == 1 and follow["previous_failure_preserved"]
assert follow["old_passed_cases_rerun"] == 0 and follow["max_error"] < 1e-4
assert follow["expected_exact_branch_IndexError"] and not follow["upstream_modified"]
assert not follow["FP64_Hutchinson_supported_by_this_snapshot"]
assert first["learned_model_runs"] == first["optimizer_updates"] == follow["learned_model_runs"] == follow["optimizer_updates"] == 0
assert not first["GPU_used"] and not follow["GPU_used"] and not first["global_packages_installed"]
cases = {c["name"]: c["evidence"] for c in first["cases"] if c["passed"]}
assert [r["calls"] for r in cases["cubic_output_interpolation_can_add_calls"]] == [4, 14]
assert all(r["calls"] == 103 and r["accepted"] == 15 and r["rejected"] == 2 for r in cases["adaptive_rejections_count_even_when_no_new_output"])
assert all(r["calls"] == 4 and r["branch_samples"] == 8 for r in cases["SD3_CFG_denoised_wrapper_and_Euler_calls"]["rows"])

static = read("research/flow-candidate-static-v3.json")
verify(static["candidate"])
assert (static["completed_sections"], static["subsections"], static["math"], static["display_math"], static["tables"], static["sources"]) == (6, 96, 568, 72, 4, 11)
assert not static["warnings"] and static["sections14_preserved"]
old_candidate = git("show", PARENT + ":" + CANDIDATE)
marker = "## 1. 给当前数组配上此刻该走的方向".encode()
old_body = old_candidate[old_candidate.index(marker):]
assert raw(CANDIDATE)[raw(CANDIDATE).index(marker):].startswith(old_body)
assert len(old_body) == static["sections14_bytes"] == 53728
review_path = "research/reading/multimodal-flow-author-review-sections56-v1.json"
review = read(review_path)
verify(review["candidate"])
assert review["full_text_tools"] == ["9e0256", "6e5647"] and review["corrections_after_review"] == 0
assert not review["independent_review"] and not review["whole_chapter_complete"] and not review["formal_page_review"]
for link in re.findall(r"\]\(([^)#]+)(?:#[^)]*)?\)", raw(LAB + "README.md").decode()):
    if not link.startswith(("http://", "https://")):
        assert (ROOT / LAB / link).exists(), link
suffix = raw("HANDOFF.md").split("下方保留历史迁移记录。".encode(), 1)[1]
assert len(suffix) == 12558 and sha(suffix) == "1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2"

new = {LAB + p for p in ["a_solvers_sd3.py", "a_likelihood_fp32.py", "results/a-solvers-sd3-v1.json", "results/a-likelihood-fp32-v1.json"]}
new |= {"research/" + p for p in [
    "accept-flow-section6-v1.py", "acquire-flow-ode-runtime-v1.py", "acquire-flow-sd3-solvers-v1.py",
    "check-flow-candidate-v3.mjs", "flow-candidate-static-v3.json", "record-flow-sd3-solvers-v1.py",
    "manifests/multimodal-flow-ode-runtime-v1.json", "manifests/multimodal-flow-sd3-solvers-v1.json",
    "reading/multimodal-flow-sd3-solvers-v1.md", "reading/multimodal-flow-sd3-solvers-v1-ledger.json",
    "reading/multimodal-flow-author-review-sections56-v1.json"]}
assert paths("ls-files", "--others", "--exclude-standard", "-z") == new
assert paths("diff", "--name-only", "-z") == mutable
files = sorted(new | mutable)
report = {
    "created_at": datetime.now(timezone.utc).isoformat(), "parent": PARENT, "goal_status": "active",
    "previous_goal_turn_classification": "progress", "current_goal_turn_classification": "progress",
    "scope": "SD3 formal paper/selected Guide and code reading, sections5-6, bounded CPU solver and interface evidence",
    "reading": {"SD3_paper_pages": 28, "Guide_new_pages": 5, "Guide_cumulative_pages": 23, "Guide_total_pages": 83,
                "SD3_selected_text_files": 5, "SD3_selected_text_lines": 1351,
                "ODE_selected_text_files": 13, "ODE_selected_text_lines": 1810, "ledger": ident(ledger_path)},
    "candidate": ident(CANDIDATE), "completed_sections": 6, "subsections": 96,
    "sections14_preserved": {"bytes": len(old_body), "sha256": sha(old_body)},
    "static": ident("research/flow-candidate-static-v3.json"), "static_tool": "064c27",
    "author_review": ident(review_path), "author_read_tools": ["9e0256", "6e5647"],
    "numerical_first": ident(LAB + "results/a-solvers-sd3-v1.json"), "numerical_first_tool": "4cca37/f57ebc",
    "numerical_first_passed": 15, "numerical_first_failed": 1, "numerical_readback": "7090a1",
    "targeted_followup": ident(LAB + "results/a-likelihood-fp32-v1.json"), "followup_tool": "47b7bd", "followup_readback": "6e5647",
    "targeted_passed": 1, "prior_failure_preserved": True, "cumulative_completed_checks": 41,
    "learned_model_runs": 0, "optimizer_updates": 0, "GPU_used": False, "selected_upstream_helpers_executed": True,
    "full_upstream_model_executed": False, "historical_author_experiments_reproduced": False, "old_passed_checks_rerun": False,
    "new_Datawhale_reading_credit": False, "new_independent_review": False,
    "formal1615": False, "site_content_pages": 239, "site_navigation_pages": 7,
    "site_build_or_browser_rerun": False, "private_repo_check_tool": "af8001", "public_release": False,
    "pending": ["original Lab111 materials and complete B/C/D designs", "sections7-8 and six complete answers",
                "interactions and formal1615 integration/browser validation",
                "remaining multimodal,part17,families,paper/blog and Datawhale reading, whole first-edition public release"],
    "handoff_history": {"bytes": len(suffix), "sha256": sha(suffix)},
    "prior_bound_files_preserved": list(preserved.values()), "files": [ident(p) for p in files],
    "staged_validation": {"expected_files_with_receipt": len(files) + 1, "require_index_exact_bytes": True}}
(ROOT / OUT).write_bytes((json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode())
print(json.dumps({"accepted": True, "files_including_receipt": len(files) + 1, "prior_files_preserved": len(preserved),
                  "new_passed": 15, "retained_failure": 1, "followup_passed": 1, "candidate_subsections": 96, "formal1615": False}))
