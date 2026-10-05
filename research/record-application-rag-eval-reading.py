"""Record only the full/bounded source reads actually completed in this batch."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PREFIX = ".references/application-rag-eval-sources/"


def load(name):
    return json.loads((ROOT / name).read_bytes())


def bind(name):
    raw = (ROOT / name).read_bytes()
    return {"path": name, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


acquisition = load(PREFIX + "acquisition-v1.json")
raws = {Path(row["path"]).name: row for row in acquisition["files"]}
records = []
pdf = raws["ragas-2024.eacl-demo.16.pdf"]
records.append({**pdf, "kind": "primary_paper", "version": "EACL2024 official, printed pages150-158",
    "status": "full_text_all_figures_tables_read", "text_pages": list(range(1, 10)),
    "image_pages": [3, 4, 5, 6, 7], "tables": [1, 2, 3, 4], "figures": [1],
    "evidence": ["bc7777", "363a29", "d7cbed", "view_image p3/p4/p5/p6/p7"],
    "observations": ["Reference-free metrics still depend on generated statements/questions and a fallible judge.",
        "Context sentence fraction differs from document Recall; answer-question cosine is not factuality.",
        "Table4 measures pairwise agreement on WikiEval, not model answer correctness; no local replication."],
    "execution": "No Ragas/API/model/WikiEval run; cited papers not inherited as read"})
ir = [
    ("information-retrieval-system-evaluation-1", "Test collection, explicit information need and held-out evaluation", ["turn624view0"], []),
    ("evaluation-of-unranked-retrieval-sets-1", "Precision and Recall denominators, skewed true negatives, harmonic mean", ["turn622view1"], ["img530.png"]),
    ("evaluation-of-ranked-retrieval-results-1", "Top-k, AP/MAP, nDCG exponential gains and query-level aggregation", ["turn622view0"], ["img532.png", "img537.png", "img546.png", "img552.png"]),
    ("assessing-relevance-1", "Pooling, incomplete qrels and assessor disagreement; not every unjudged item is irrelevant", ["turn623view0"], []),
]
figures = {Path(r["path"]).name: r for r in load(PREFIX + "irbook-figure-acquisition.json")["files"]}
for slug, observation, evidence, images in ir:
    row = raws["irbook-" + slug + ".html"]
    records.append({**row, "kind": "official_book_section", "version": "2008 copyright / page generated2009-04-07; current saved bytes",
        "status": "section_text_tables_exercises_and_referenced_plots_read",
        "scope": "Entire presented page body and math alt text; not whole book/chapter or raw HTML audit",
        "evidence": evidence + (["view_image local referenced plots/formula"] if images else []),
        "images": [figures[n] for n in images], "observations": [observation],
        "caveats": ["Some plot rasters are rotated/cropped at outer ticks; no numerical digitization.",
                    "Assessor-agreement empirical thresholds and sample-size rules are not universal acceptance gates."],
        "execution": "read-only"} )
code_observations = {
    "README": "No-relevance-information differs from zero positive labels; main averaging not inspected.",
    "m_recall.c": "Counts thresholded relevant hits over all relevant qrels; zero-num_rel early return is a function return code.",
    "m_recip_rank.c": "First relevant rank reciprocal; this file does not expose a K parameter.",
    "m_ndcg_cut.c": "Linear gain equals positive qrel grade; ideal DCG uses whole judged universe, not only retrieved docs.",
    "form_res_rels.c": "Score desc, equal-score docno desc; unjudged/nonpool differ; judged-only condenses ranks.",
    "get_trec_results.c": "Rank field ignored; sim controls ranking; run_id from last content line.",
}
for name, observation in code_observations.items():
    row = raws[name]
    text = (ROOT / row["path"]).read_text(encoding="utf-8")
    records.append({**row, "kind": "primary_implementation" if name.endswith(".c") else "repository_readme",
        "repository": "usnistgov/trec_eval", "revision": acquisition["trec_eval_revision"],
        "status": "full_file_read", "lines": len(text.splitlines()), "observations": [observation],
        "evidence": ["89f3e9" if name in ("form_res_rels.c", "get_trec_results.c") else "e23660"],
        "license_scope": "Original header retained in ignored snapshot; research/non-commercial permission; no copied source in new lab",
        "execution": "not compiled/imported/executed; other modules not read"})
upstream = load("research/manifests/datawhalechina--all-in-rag.json")
teaching_observations = {
    "docs/chapter6/18_system_evaluation.md": ("ed3f6d", "Full 163-line text, embedded formulas/tables/examples/footnotes; no separate exercise section.",
        "Three relation edges aid diagnosis, but text-overlap example miscounts tokens; empty relevant sets and missing hits need explicit policy."),
    "docs/chapter6/19_common_tools.md": ("f0011a", "Full 162-line text, embedded code and saved output; no separate exercise section.",
        "Response scoring and retrieval scoring differ; reported means lack raw case/judge details for a significance claim."),
    "code/C6/01_llamaindex_evaluation_example.py": ("ed3f6d", "Full 125-line source and comments; no dependency internals.",
        "Same LLM generates and judges; window expansion changes actual context; invalid/empty scoring needs separate treatment."),
    "code/C6/c6_response_eval_dataset.json": ("68122b", "Entire15 queries and15 saved responses; no IPCC source fact-check.",
        "At least five entries are non-question fragments or incomplete questions; saved generated responses are not automatically gold."),
    "docs/chapter6/images/6_1_1.webp": ("68122b view_image", "Full visible triad diagram, labels and three questions.",
        "Query-context, query-response and context-response relations are distinct, not a full acceptance checklist."),
    "docs/chapter6/images/6_2_1.webp": ("68122b view_image", "Full-frame overview only; obscured/dim/small text remains partial.",
        "Foreground trace OK contrasts with hallucinated/incorrect feedback; nested span durations cannot simply be added."),
}
for relative, (evidence, scope, observation) in teaching_observations.items():
    old = next(r for r in upstream["files"] if r["path"] == relative)
    current = bind(".references/datawhalechina/all-in-rag/" + relative)
    assert current["sha256"] == old["sha256"] and current["bytes"] == old["bytes"], relative
    records.append({**current, "repository": upstream["repository"], "revision": upstream["commit"],
        "upstream_path": relative, "url": "https://github.com/datawhalechina/all-in-rag/blob/" + upstream["commit"] + "/" + relative,
        "status": "partial_visual_reread" if relative.endswith("6_2_1.webp") else "full_adopted_object_reread",
        "scope": scope, "observations": [observation], "evidence": [evidence],
        "earlier_reading_record": old["reading_record"], "duplicate_policy": "reread, no new independent tutorial count",
        "execution": "No upstream code/API/model/application execution; domain facts not audited"})
for row in records:
    assert bind(row["path"]) == {k: row[k] for k in ("path", "bytes", "sha256")}
manifest = {"date": datetime.now(timezone.utc).isoformat(), "status": "adopted_sources_read_intake_pending",
    "acquisition": bind(PREFIX + "acquisition-v1.json"), "pdf_preparation": bind(PREFIX + "pdf-preparation-v1.json"),
    "figure_acquisition": bind(PREFIX + "irbook-figure-acquisition.json"), "records": records}
ledger = {"date": manifest["date"], "records": records,
    "primary_notes": bind("research/reading/application-rag-eval-primary-notes.md"),
    "teaching_notes": bind("research/reading/application-rag-eval-teaching-notes.md"),
    "scope": "Actual bounded/full reading only. No new model scoring, trec_eval execution, current product API certification or full-book acceptance."}
for name, value in [("research/manifests/application-rag-eval-sources.json", manifest),
                    ("research/reading/application-rag-eval-source-ledger.json", ledger)]:
    with (ROOT / name).open("xb") as stream:
        stream.write((json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
print(json.dumps({"records": len(records), "trec_eval_revision": acquisition["trec_eval_revision"],
                  "datawhale_reread_objects": len(teaching_observations), "all_source_hashes_checked": True}))
