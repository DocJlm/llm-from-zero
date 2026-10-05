"""Record the actual paper/article reading performed in the 1511 research pass."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / ".references/application-agent-control-sources"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def identity(path):
    raw = path.read_bytes()
    return {"path": path.relative_to(ROOT).as_posix(), "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


acquisition = read(ROOT / "research/manifests/application-agent-control-acquisition.json")
sources = {Path(s["path"]).name: s for s in acquisition["records"]}
for name, spec in sources.items():
    assert all(identity(ROOT / spec["path"])[k] == spec[k] for k in ["path", "bytes", "sha256"])
records = []


def record(name, status, scope, observations, evidence, images=None):
    spec = sources[name]
    records.append({**identity(ROOT / spec["path"]), "url": spec["url"], "status": status,
                    "scope": scope, "observations": observations, "evidence": evidence,
                    "images_actually_viewed": images or [],
                    "execution": "No upstream code/model/benchmark/API execution."})


record("react-2210.03629v3.pdf", "full_adopted_document_read",
       "All33 physical pages: body, references, appendices, all prompt/trajectory/table text. All five figures viewed; garbled figure fonts on2/14/15 recovered by200dpi images.",
       ["Language steps change context rather than the external environment; dense and sparse thought schedules differ by task.",
        "Step caps, fallbacks and samples are explicit experiment choices, not universal stopping guarantees.",
        "HotpotQA ReAct score below CoT while Fever above; best/mean, cumulative and task metrics kept separate.",
        "Table7 no-thought caption conflicts with one printed think step; visible traces may misstate observations."],
       ["41e337", "f2a5f4", "011783", "2c6081", "2d80f0", "c7e04c", "6d0011", "82eff4", "1f60b0", "view_image"],
       [identity(BASE / "react-2210.03629v3" / ("high-resolution/" if n in [2, 14, 15] else "") / f"page-{n:02d}.png")
        for n in [2, 5, 6, 7, 8, 14, 15, 22, 23, 31]])
record("reflexion-neurips2023.pdf", "full_adopted_document_read",
       "All19 pages, references and appendices. All seven figures, numbered results tables, comparison tables and relevant prompt strikeouts viewed; page2 garbling recovered by200dpi.",
       ["Reflection is fallible feedback stored in context, not a weight-gradient update.",
        "Printed Algorithm1 uses OR for pass/budget continuation; literal behaviour violates success-or-budget stop. Source code not yet inspected.",
        "Cumulative trials and final pass@1 conceal different inference work unless budgets and feedback access are specified.",
        "MBPP-Python, starchat-beta and WebShop limitations retained; internal tests can incorrectly accept or reject.",
        "C4/C5 strikeouts are real PDF formatting, not missing ablations; figure7 reflection differs from next successful action."],
       ["12c240", "9d3c8c", "5c07e8", "3804f9", "7638b4", "60913e", "view_image"],
       [identity(BASE / "reflexion-neurips2023" / ("high-resolution/" if n == 2 else "") / f"page-{n:02d}.png")
        for n in [2, 3, 4, 6, 7, 8, 12, 13, 14, 15, 16, 17, 18, 19]])
record("building-effective-agents.html", "full_article_body_and_diagrams_read",
       "Saved main body18544 characters, two appendices and eight mechanism diagrams. Decorative mark and linked SDK/product docs not adopted as read.",
       ["Published2024 date coexists with newer tooling/model edits in the2026 snapshot; avoid presenting this as untouched original2024 text.",
        "Predetermined workflow vs model-directed steps is an architecture distinction, not proof of reliable autonomous completion.",
        "Environment feedback, iteration stops, interface clarity and final human/system checks are separate responsibilities."],
       ["5e446c", "c4c032", "view_image"])
record("react-arxiv-metadata.html", "version_and_license_metadata_checked",
       "Title/version/submission history and CC BY4.0 link only, not all page navigation/external links.",
       ["v3 dated2023-03-10 explicitly described as camera-ready with typo fixes; originalPDF identity frozen."],
       ["turn626view0", "5e446c"])
captions = [
    "Retrieval/tools/memory are separate augmentation interfaces with bidirectional exchange.",
    "Chaining has an explicit program Gate and a failure exit distinct from subsequent model calls.",
    "Routing selects among branches; a router is not itself a general completion verifier.",
    "Parallel branches feed an aggregator; no distributed success semantics follow from the arrows.",
    "Orchestrator determines tasks for workers and a synthesizer combines results.",
    "Evaluator feedback loop has an accepted exit; diagram does not prove evaluator correctness.",
    "Agent acts on environment feedback and has Stop/human interaction, not an unbounded call loop contract.",
    "Coding sequence includes clarification, files, edits/tests, completion/display; tests-pass loop does not exhaust full requirements.",
]
figures = read(BASE / "article-figures.json")["records"]
for spec, observation in zip(figures, captions):
    assert all(identity(ROOT / spec["path"])[k] == spec[k] for k in ["path", "bytes", "sha256"])
    records.append({**identity(ROOT / spec["path"]), "url": spec["url"], "status": "full_diagram_viewed",
                    "scope": "All visible text, nodes and arrows in the saved inline mechanism PNG.",
                    "observations": [observation], "evidence": ["c4c032", "view_image"],
                    "execution": "Static image inspection only."})

# Locate the next reread batch and verify its old frozen snapshot, without claiming new reading.
upstream = read(ROOT / "research/manifests/datawhalechina--hello-agents.json")
manifest = {r["path"]: r for r in upstream["files"]}
selected = ["docs/chapter4/第四章 智能体经典范式构建.md",
            "code/chapter4/llm_client.py", "code/chapter4/tools.py", "code/chapter4/ReAct.py",
            "code/chapter4/Plan_and_solve.py", "code/chapter4/Reflection.py"] + [
                f"docs/images/4-figures/4-{n}.png" for n in range(1, 5)]
next_batch = []
for relative in selected:
    spec = identity(ROOT / ".references/datawhalechina/hello-agents" / relative)
    assert spec["sha256"] == manifest[relative]["sha256"]
    next_batch.append({**spec, "repository": upstream["repository"], "revision": upstream["commit"],
                       "upstream_path": relative, "previous_reading_record": manifest[relative].get("reading_record"),
                       "this_pass": "identity_checked_reread_pending", "new_read_completion": False})

source_manifest = {"schema_version": "agent-control-adopted-sources-v1", "date": "2026-10-06",
                   "records": records, "next_datawhale_reread_batch": next_batch,
                   "other_pending": ["Pinned original ReAct/Reflexion code and relevant loop modules",
                                     "Full Lab93 input/abnormal/budget contract before implementation"]}
ledger = {"schema_version": "agent-control-reading-ledger-v1", "date": "2026-10-06",
          "notes": identity(ROOT / "research/reading/application-agent-control-primary-notes.md"),
          "source_count": len(records), "entries": [
              {k: r[k] for k in ["path", "sha256", "status", "scope", "observations", "evidence"]} for r in records],
          "not_read": [r["path"] for r in next_batch],
          "not_read_scope": "Means not reread in this pass; old completed reading remains in prior ledgers.",
          "independent_review": False, "model_execution": False}
for name, value in [("research/manifests/application-agent-control-sources.json", source_manifest),
                    ("research/reading/application-agent-control-source-ledger.json", ledger)]:
    with (ROOT / name).open("xb") as f:
        f.write((json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
print(json.dumps({"adopted_read_objects": len(records), "datawhale_snapshots_checked_reread_pending": len(next_batch),
                  "model_execution": False}, ensure_ascii=False))
