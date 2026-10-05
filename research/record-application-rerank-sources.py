"""Record only actual full, bounded and inherited reading with fixed identities."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / ".references/application-rerank-sources"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def identity(path):
    raw = path.read_bytes()
    return {"path": path.relative_to(ROOT).as_posix(), "bytes": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest()}


rows = []
acquired = read(BASE / "acquisition-v1.json")
for source in acquired["sources"]:
    assert source["status"] == "downloaded_not_read"
    actual = identity(ROOT / source["path"])
    assert actual["bytes"] == source["bytes"] and actual["sha256"] == source["sha256"]
    row = {**actual, "url": source["url"], "date": "2026-10-06", "status": "downloaded_not_read",
           "scope": "Fixed bytes only; no reading inferred.", "observations": []}
    name = source["name"]
    if name == "rrf-sigir-2009.pdf":
        row.update(status="full_text_and_all_page_images_read", scope="2 pages, 3 tables, both formulas and references; no code/data reproduction.",
                   observations=["Rank contribution 1/(k+r), k60 fixed after pilot; table1 k80 slightly higher.",
                                 "Complete-permutation definition needs explicit top-list absence/duplicate/tie contract for this application.",
                                 "Table2/3 contain non-winning RRF comparisons; no universal improvement guarantee."],
                   evidence=["d24ae5", "view_image both rendered pages"])
    elif name == "bert-reranking-v5.pdf":
        row.update(status="full_text_and_all_page_images_read", scope="v5 all5pages, 1table1figure, Eq1 and references; no appendix; no author code/training.",
                   observations=["Query/passages jointly encoded, query cap64 and pair cap512 in historical method.",
                                 "BM25 candidate omissions bound what reranking can recover.",
                                 "Distinct evaluation metrics, annotation coverage and Wikipedia contamination matter; historical counts have tuple/pair denominator caveats."],
                   evidence=["d24ae5", "1ae1d4", "view_image all five pages"])
    elif name.endswith("/README.md"):
        row.update(status="bounded_text_read", scope="Lines129-211,331-418,502-529 only; other headings located, external links not read.",
                   observations=["Chinese/English reranker returns pair logits via AutoModelForSequenceClassification.",
                                 "ONNX comparison example invokes model_ort on both sides, so it does not validate backend parity.",
                                 "Current model is fixed teaching baseline, not a latest/best claim."], evidence=["4c9499"])
    elif name in ["bge-reranker-base/config.json", "bge-reranker-base/tokenizer_config.json", "bge-reranker-base/special_tokens_map.json"]:
        row.update(status="full_text_read", scope="Whole configuration JSON; no model/tokenizer execution.",
                   observations=[{"config.json": "12layers,768hidden,12heads,3072ff,250002vocab,1label,514position slots.",
                                  "tokenizer_config.json": "XLMRobertaTokenizer, model_max_length512; class name does not itself prove fast-tokenizer runtime behavior.",
                                  "special_tokens_map.json": "Distinct BOS/EOS/pad/UNK/mask symbols and mask AddedToken flags."}[Path(name).name]],
                   evidence=["814888"])
    elif name == "bge-reranker-metadata.json":
        row.update(status="metadata_fields_inspected", scope="model ID/revision/modified and sibling names/sizes/git/LFS identities; not whole JSON prose reading.",
                   observations=["Pinned revision2cfc18c9415c912f9d8155881c133215df768a70; weight1112206140B still not downloaded."],
                   evidence=["fc9b88"])
    rows.append(row)

audit = [json.loads(line) for line in (ROOT / "research/reading/systems-corpus-coverage-audit.jsonl").read_text(encoding="utf-8").splitlines()]
lookup = {(r["repository"], r["path"]): r for r in audit}
upstreams = [
    ("docs/chapter4/11_hybrid_search.md", "4877a4", "Full419lines, all inline code, shown outputs and exercises.", "Single routes filter, hybrid requests omit filter; learned sparse weights are not BM25."),
    ("docs/chapter4/15_advanced_retrieval_techniques.md", "7549ef", "Full354lines, all code and exercise; image rereading excluded.", "Joint input/score range/batching distinctions; ordinary BERT+MaxSim is not trained ColBERT."),
    ("code/C4/01_hybrid_search.py", "380799", "Entire source; not imported/executed.", "RRF pool has different filter; fixed collection deletion and unused BATCH_SIZE remain demonstration limitations."),
    ("code/C4/07_rerank_and_refine.py", "380799", "Entire source; not imported/executed.", "20 candidates to5 via untrained MaxSim then LLM extraction; no source-proof guarantee."),
    ("code/C4/work_rerank_and_refine.py", "380799", "Entire exercise source; not imported/executed.", "Chinese separators and300/20 overlap reduce but do not contractually eliminate duplicates."),
    ("code/C4/01_hybrid_search_v2.py", "8daa19", "Entire alternative source; not imported/executed.", "SigLIP+TFIDF changes both representations; a new unfitted instance against reused data may fit only the query."),
    ("code/C3/work_multimodal_dragon_search.py", "8daa19", "Entire explicitly linked exercise source; not imported/executed.", "Multimodal single-vector retrieval is not two-route rank fusion."),
]
for name, evidence, scope, observation in upstreams:
    path = ROOT / ".references/datawhalechina/all-in-rag" / name
    entry = identity(path)
    prior = lookup[("datawhalechina/all-in-rag", name)]
    assert prior["commit"] == "583a61b09869bc3afc4552289171f6ec188f2c76"
    blob = hashlib.sha1(b"blob " + str(entry["bytes"]).encode() + b"\0" + path.read_bytes()).hexdigest()
    assert blob == prior["blob_sha"]
    if prior.get("sha256"):
        assert entry["sha256"] == prior["sha256"]
    rows.append({**entry, "repository": prior["repository"], "commit": prior["commit"], "upstream_path": name,
                 "git_blob_sha1": blob, "date": "2026-10-06", "status": "full_text_reread", "scope": scope,
                 "observations": [observation], "evidence": [evidence]})
name = "content/选修-Large Language Models with Semantic Search/5.重排 Rerank.ipynb"
prior = lookup[("datawhalechina/llm-cookbook", name)]
entry = identity(ROOT / ".references/datawhalechina/llm-cookbook" / name)
assert entry["sha256"] == prior["sha256"] and prior["reading_status"] == "full_text_read"
rows.append({**entry, "repository": prior["repository"], "commit": prior["commit"], "date": "2026-10-06",
             "status": "inherited_full_text_plus_bounded_reread", "inherited_ledger": "research/reading/systems-batch13-cookbook06.jsonl:2",
             "scope": "Original65cells teaching/code/saved text+HTML; current0-based19-24,38-46,54-61 reread. Runtime shell/JS/CSS/SVG excluded.",
             "observations": ["Candidate407 can move to first only if retained; high relevance score is not fact probability.",
                              "Undefined rerank_responses_zh and out-of-order results_zh illustrate saved outputs not proving sequential reproducibility."],
             "evidence": ["f46955 currentSHA matches prior audit", "4c9499 partial output", "9b3aa7 closes truncated ranges"]})
for fig in read(BASE / "cookbook-images/acquisition-v1.json"):
    assert fig["status"] == "downloaded_not_viewed"
    entry = identity(ROOT / fig["path"])
    assert entry["sha256"] == fig["sha256"]
    prior = lookup.get((fig["repository"], fig["upstream_path"]))
    if prior:
        assert prior["blob_sha"] == fig["git_blob_sha1"]
    rows.append({**entry, "repository": fig["repository"], "commit": fig["commit"], "url": fig["url"],
                 "date": "2026-10-06", "status": "full_image_viewed", "scope": "Whole static teaching figure with view_image.",
                 "observations": ["Unscaled two-dimensional illustration; no measured embedding coordinates." if fig["upstream_path"].endswith("5-1.png")
                                  else "Ten-to-five schematic and illustrative0.2/0.3/0.9/0.6/0.5 scores; false sentence can still be relevant."],
                 "evidence": ["d5fd43 acquisition then individual view_image"]})

for filename, scope, observations in [
    ("modeling_xlm_roberta.py", "1140-1231 and1424-1454; whole adopted classification forward/head, adjacent QA opening only.",
     ["First-position dense/tanh/linear yields a scalar logit.", "num_labels1 with default labels uses MSE; explicit reranking training loss is required."]),
    ("tokenization_xlm_roberta_fast.py", "123-176; full pair special-token and type-ID builders, next save_vocabulary opening only.",
     ["Pair template<s>A</s></s>B</s> uses4specials, type IDs allzero; actual fast backend still needs verification."]),
]:
    origin = ROOT / ".venv-dense/Lib/site-packages/transformers/models/xlm_roberta" / filename
    snapshot = BASE / "transformers-4.57.3" / filename
    snapshot.parent.mkdir(parents=True, exist_ok=True)
    with snapshot.open("xb") as stream:
        stream.write(origin.read_bytes())
    rows.append({**identity(snapshot), "source_origin": origin.relative_to(ROOT).as_posix(), "library": "transformers4.57.3",
                 "date": "2026-10-06", "status": "bounded_source_read", "scope": scope,
                 "observations": observations, "evidence": ["6f47fb"], "license": "Original upstream Apache2.0 file header retained."})

manifest = {"date": "2026-10-06", "status": "primary_and_teaching_reading_recorded_runtime_pending",
            "acquisition": identity(BASE / "acquisition-v1.json"), "pdf_preparation": identity(BASE / "pdf-preparation-v1.json"),
            "pdf_pages_read": {"rrf-sigir-2009": 2, "bert-reranking-v5": 5}, "model": acquired["model"], "sources": rows,
            "notes": [identity(ROOT / "research/reading" / name) for name in ["application-rerank-primary-notes.md", "application-rerank-teaching-notes.md"]],
            "execution": "Acquisition/extraction/static source reading only; no upstream service, model loading/inference or training.",
            "remaining": ["actual tokenizer contract", "complete experimental fixture freeze", "Lab90 implementation/results", "1508 complete chapter/review/site gates"]}
for path, value in [
    (ROOT / "research/manifests/application-rerank-sources.json", manifest),
    (ROOT / "research/reading/application-rerank-source-ledger.json", {"date": "2026-10-06", "records": rows}),
]:
    with path.open("xb") as stream:
        stream.write((json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
print(json.dumps({"records": len(rows), "papers_all_pages_read": 7, "new_teaching_images_viewed": 2,
                  "upstream_texts_full_reread": len(upstreams), "model_weights_downloaded": False}, ensure_ascii=False))
