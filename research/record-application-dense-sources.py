"""Verify fixed bytes and record human-supplied scopes; never infer reading from download."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / ".references/application-dense-sources"
manifest_path = ROOT / "research/manifests/application-dense-sources.json"
ledger_path = ROOT / "research/reading/application-dense-source-ledger.json"
assert not manifest_path.exists() and not ledger_path.exists(), "Do not replace recorded history"


def identity(path):
    raw = path.read_bytes()
    return {"path": path.relative_to(ROOT).as_posix(), "bytes": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest()}


acquisition = json.loads((BASE / "acquisition-v1.json").read_text(encoding="utf-8"))
primary = []
for row in acquisition["sources"]:
    assert row["status"] == "downloaded_not_read"
    actual = identity(ROOT / row["path"])
    assert actual["bytes"] == row["bytes"] and actual["sha256"] == row["sha256"]
    primary.append({**actual, "url": row["url"], "name": row["name"]})

rag_paths = ["docs/chapter3/06_vector_embedding.md", "docs/chapter3/08_vector_db.md",
             "code/C3/02_langchain_faiss.py", "code/C3/03_llamaindex_vector.py",
             *[f"docs/chapter3/images/3_1_{i}.webp" for i in range(1, 4)],
             "docs/chapter3/images/3_3_1.webp"]
cookbook_prefix = "content/选修-Large Language Models with Semantic Search/"
cookbook_paths = [cookbook_prefix + name for name in [
    "3.嵌入 Embeddings.ipynb", "4.稠密搜索 Dense_Retrieval.ipynb", "utils.py",
    *[f"images/3-{i}.png" for i in range(1, 6)],
    *[f"images/4-{i}.png" for i in range(1, 3)]]]
datawhale = []
for repo, paths in [("all-in-rag", rag_paths), ("llm-cookbook", cookbook_paths)]:
    upstream_manifest = ROOT / f"research/manifests/datawhalechina--{repo}.json"
    upstream = json.loads(upstream_manifest.read_text(encoding="utf-8"))
    by_path = {row["path"]: row for row in upstream["files"]}
    for path in paths:
        expected = by_path[path]
        local = ROOT / f".references/datawhalechina/{repo}" / path
        raw = local.read_bytes()
        actual = identity(local)
        blob = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
        assert len(raw) == expected["bytes"] and blob == expected["blob_sha"], path
        if expected.get("sha256"):
            assert actual["sha256"] == expected["sha256"], path
        datawhale.append({**actual, "repository": upstream["repository"], "commit": upstream["commit"],
                          "upstream_path": path, "git_blob_sha1": blob,
                          "upstream_manifest": upstream_manifest.relative_to(ROOT).as_posix(),
                          "previous_reading_record": expected.get("reading_record")})

notes = "research/reading/application-dense-source-notes.md"
entries = [
    {"source": "sbert-acl-2019.pdf", "status": "full_paper_text_and_page_images_read",
     "scope": "All 11 PDF pages, including 2 figures, 7 tables, acknowledgements and references.",
     "text_evidence": ["4037fe:p1-3", "578312:p4-6", "755a1b:p7-8", "1f438b:p9-11"],
     "page_images": list(range(1, 12)), "notes_section": "Sentence-BERT",
     "not_performed": ["paper code", "training", "benchmark reproduction", "reading cited works"]},
    {"source": "dpr-acl-2020.pdf", "status": "downloaded_extracted_not_body_read",
     "scope": "13 pages extracted; entry/abstract location only. No body or page-image reading yet.",
     "not_performed": ["body reading", "figure reading", "code execution"]},
    {"source": "faiss-metrics.html", "status": "complete_article_body_read",
     "scope": "Extracted text lines1091-1256, all metric sections through farthest; not GitHub UI shell.",
     "text_evidence": ["999641"], "notes_section": "Faiss度量文档",
     "not_performed": ["linked notebooks", "Faiss source/library execution"]},
    {"source": "bge-small-zh-v1.5/README.md", "status": "full_text_read",
     "scope": "Entire shared model card, tables, FAQs, examples, benchmarks, training entry, license.",
     "text_evidence": ["999641:1-173", "a2f74a:174-296", "4037fe:297-end"],
     "notes_section": "BGE-small-zh-v1.5",
     "not_performed": ["linked training resources", "weights download", "inference", "SDK execution"]},
    {"source": "bge-small-zh-v1.5/configuration", "status": "seven_full_files_read",
     "scope": [row["name"] for row in primary if row["name"].startswith("bge-small-zh-v1.5/")
               and row["name"] != "bge-small-zh-v1.5/README.md"],
     "text_evidence": ["48f353"], "notes_section": "BGE-small-zh-v1.5",
     "open_questions": ["wrapper do_lower_case=true vs tokenizer=false", "Normalize load without config"],
     "not_performed": ["tokenizer vocabulary reading", "weight inspection", "library installation"]},
    {"source": "bge-model-metadata.json", "status": "metadata_fields_inspected",
     "scope": "Model commit, modified date, selected tree entries and weight size/LFS hash; no model execution."}
]
for row in datawhale:
    p = row["upstream_path"]
    entry = {"source": row["path"], "repository": row["repository"], "commit": row["commit"]}
    if row["repository"].endswith("all-in-rag"):
        if "/images/" in p:
            old_file = ROOT / "research/reading/systems-batch198-rag-embedding-index-images.jsonl"
            old = next(json.loads(line) for line in old_file.read_text(encoding="utf-8").splitlines()
                       if json.loads(line)["path"] == p)
            assert old["sha256"] == row["sha256"]
            entry.update(status="inherited_actual_image_read_current_hash_verified",
                         reading_date=old["read_date"], inherited_record=old_file.relative_to(ROOT).as_posix(),
                         scope="Prior actual pixels and adjacent prose; not re-viewed on 2026-10-05.",
                         knowledge_points=old["knowledge_points"], technical_caveats=old["technical_caveats"])
        else:
            entry.update(status="full_text_reread", reading_date="2026-10-05",
                         scope="Entire article or companion Python file, including linked exercise prompts.",
                         text_evidence=["90a872" if "06_vector" in p else "f9d47d"],
                         notes_section="Datawhale all-in-rag")
    elif p.endswith("3.嵌入 Embeddings.ipynb"):
        entry.update(status="full_notebook_text_reread", reading_date="2026-10-05",
                     scope="All38 cells: teaching prose, code, saved text/HTML; excludes runtime/CSS/SVG shells.",
                     text_evidence=["8a8dde"], notes_section="llm-cookbook",
                     execution="No cells/API/model run; external figures separately recorded.")
    elif p.endswith("4.稠密搜索 Dense_Retrieval.ipynb"):
        entry.update(status="inherited_full_text_plus_bounded_reread",
                     inherited_record="research/reading/systems-batch13-cookbook06.jsonl",
                     inherited_reading_date="2026-09-19", inherited_scope="All62 cells teaching/code/saved text/HTML.",
                     new_reread_scope="cell7 figure explanation; full cells29-39 in065615.",
                     limited_attempt="9cf1d1 cells0-19 output truncated, not credited as complete new reread.",
                     notes_section="llm-cookbook", execution="No cells/API/index/model run.")
    elif p.endswith("utils.py"):
        entry.update(status="prior_full_text_read_current_definitions_checked",
                     scope="Previously read in1506; current rg950d38 confirms keyword_search/dense_retrieval/print_result only.",
                     notes_section="llm-cookbook")
    else:
        entry.update(status="actual_image_viewed", reading_date="2026-10-05",
                     scope="Complete static image personally viewed alongside referenced Notebook cell.",
                     notes_section="llm-cookbook：七张新看图片逐张观察",
                     interpretation="Image-specific observation and limitation are in the named notes table.",
                     file_format="JPEG despite .png name" if p.endswith("4-2.png") else "PNG")
    entries.append(entry)

now = datetime.now(timezone.utc).isoformat()
manifest = {"recorded_utc": now, "scope": "1507 source identities; no inference from acquisition to reading",
            "primary": primary, "datawhale": datawhale, "model_metadata_only": acquisition["model"],
            "notes": identity(ROOT / notes), "raw_snapshots_committed": False}
ledger = {"recorded_utc": now, "reader": "root", "independent_review": False, "notes": notes,
          "entries": entries, "global_execution": "No model weights downloaded, no model/API/training run."}
for path, value in [(manifest_path, manifest), (ledger_path, ledger)]:
    path.write_bytes((json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
print(json.dumps({"primary_files_verified": len(primary), "datawhale_files_verified": len(datawhale),
                  "reading_entries": len(entries), "manifest": str(manifest_path), "ledger": str(ledger_path)},
                 ensure_ascii=False))
