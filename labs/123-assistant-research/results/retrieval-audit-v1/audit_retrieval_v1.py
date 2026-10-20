"""Recompute rankings/selection with separate arithmetic, not the runner or packer."""
import argparse
from collections import Counter
import math
from pathlib import Path

from common_v1 import (LAB, ROOT, canonical, checked_imports, new_output, read,
                       read_rows, require, sha, verify_manifest, write)


def audit(prepared, run, measurement, output):
    prepared, run, measurement = map(lambda p: Path(p).resolve(), (prepared, run, measurement))
    verify_manifest(prepared)
    verify_manifest(run)
    modules = checked_imports()
    output = new_output(output)
    for name in ("audit_retrieval_v1.py", "common_v1.py"):
        (output / name).write_bytes((LAB / name).read_bytes())
    heads, policy = read(prepared / "current-heads.json"), read(prepared / "policy.json")
    documents = [d for d in read_rows(prepared / "documents.jsonl")
                 if heads[d["doc_id"]] == d["revision"]
                 and d["collection_id"] in policy["allowed_collections"]
                 and d["doc_id"] not in policy["denied_documents"]]
    pieces, groups = {}, {}
    for d in documents:
        start = 0
        group = []
        for number, paragraph in enumerate(d["text"].split("\n\n")):
            require(len(paragraph) <= 600, "audit assumes whole paragraphs in this frozen dataset")
            key = f"{d['doc_id']}:r{d['revision']}:c{number}"
            piece = dict(evidence_id=key, doc_id=d["doc_id"], collection_id=d["collection_id"],
                         revision=d["revision"], chunk_index=number, start=start, end=start + len(paragraph),
                         text=paragraph, text_sha256=sha(paragraph.encode("utf-8")),
                         document_text_sha256=d["text_sha256"])
            pieces[key] = piece
            group.append(key)
            start += len(paragraph) + 2
        groups[(d["doc_id"], d["revision"])] = group
    require(len(documents) == 12 and len(pieces) == 60, "allowed count")
    config = read(ROOT / "labs/96-assistant-delivery/src/llm_study_assistant/data/retrieval-config.json")
    # The analyzer is the original, locked module. Scoring, ranking, paragraph
    # splitting and group admission are recomputed here without retrieve/select_units.
    analyzer = modules["retrieval"].Analyzer(config["analyzer"])
    counts = {key: Counter(analyzer(p["text"])) for key, p in pieces.items()}
    n = len(counts)
    lengths = {key: sum(c.values()) for key, c in counts.items()}
    avg = sum(lengths.values()) / n
    df = Counter(term for c in counts.values() for term in c)
    refs = {r["question_id"]: r for r in read_rows(prepared / "evaluation/references.jsonl")}
    metrics = read_rows(measurement / "per-question.jsonl")
    require(len(metrics) == 48 and len({(r["question_id"], r["policy"]) for r in metrics}) == 48, "measurement set")
    layout = {(p["doc_id"], p["revision"]): p for p in read(prepared / "layout.json")}
    checks, score_error = [], 0
    study = read(prepared / "sources/study-v1.json")
    for q in read_rows(prepared / "questions.jsonl"):
        terms = sorted(set(analyzer(q["query"])))
        ranked = []
        for key, c in counts.items():
            matched = [t for t in terms if t in c]
            if not matched:
                continue
            total = 0
            for term in matched:
                idf = math.log((n + 1) / (df[term] + 0.5))
                norm = 1.2 * (0.25 + 0.75 * lengths[key] / avg)
                total += idf * (2.2 * c[term]) / (c[term] + norm)
            p = pieces[key]
            ranked.append((total, p["doc_id"], p["revision"], p["start"], p["end"], key, matched))
        ranked.sort(key=lambda x: (-x[0], *x[1:5]))
        expected_top = ranked[:6]
        actual = read(run / "retrieval" / (q["question_id"] + ".json"))
        require(actual["query_terms"] == terms and actual["unknown_terms"] == [t for t in terms if t not in df], "query analyzer")
        require(actual["allowed_chunk_count"] == actual["statistical_chunk_count"] == 60, "statistics")
        require(len(actual["top_hits"]) == len(expected_top), "top count")
        for rank, (saved, recomputed) in enumerate(zip(actual["top_hits"], expected_top), 1):
            require(saved["evidence"] == pieces[recomputed[5]]
                    and saved["matched_terms"] == recomputed[6] and saved["rank"] == rank, "rank identity")
            error = abs(saved["score"] - recomputed[0])
            require(error < 1e-11, "BM25 score")
            score_error = max(score_error, error)
        for policy_name in ("atomic", "adjacent"):
            retained, used, stopped, decisions = [], 0, False, []
            for rank, top in enumerate(expected_top, 1):
                key, p = top[5], pieces[top[5]]
                group = groups[(p["doc_id"], p["revision"])]
                pos = group.index(key)
                unit = [key] if policy_name == "atomic" else group[max(0, pos - 1):pos + 2]
                fresh = [x for x in unit if x not in retained]
                size = sum(len(pieces[x]["text"].encode("utf-8")) for x in fresh)
                limits = (["max_items"] if len(retained) + len(fresh) > 8 else []) + (["max_text_utf8"] if used + size > 1200 else [])
                status = ("after_budget_cut" if stopped else "duplicate" if not fresh
                          else "budget_exceeded" if limits else "retained")
                if status == "budget_exceeded":
                    stopped = True
                if status == "retained":
                    retained += fresh
                    used += size
                decisions.append(dict(rank=rank, hit=key, unit=unit, fresh=fresh, fresh_text_utf8=size,
                                      status=status, limits=limits if status == "budget_exceeded" else []))
            root = run / policy_name / q["question_id"]
            selection, packet = read(root / "selection.json"), read(root / "packet.json")
            require(selection == dict(evidence=[pieces[k] for k in retained], decisions=decisions,
                                      usage=dict(items=len(retained), text_utf8=used)), "selection reconstruction")
            require(packet["packet_sha256"] == sha(canonical({k: v for k, v in packet.items() if k != "packet_sha256"})), "packet digest")
            model_input = {"schema": "lab114.model-input.v1", "system": modules["packet_v4"].SYSTEM,
                           "question": q["query"], "route": "derived_text", "content": []}
            require(len(packet["bindings"]) == len(retained), "binding count")
            for i, key in enumerate(retained, 1):
                p = pieces[key]
                expected = dict(slot_id=f"T{i}", modality="text", text=p["text"], origin="authored_control",
                                perception_scope="derived text; original media was not supplied through this slot")
                model_input["content"].append(expected)
                binding = packet["bindings"][i - 1]
                box = layout[(p["doc_id"], p["revision"])]["paragraphs"][p["chunk_index"]]["box"]
                require(binding["slot_id"] == f"T{i}" and binding["view_id"] == p["doc_id"] + "Full"
                        and binding["source_selector"] == {"kind": "image", "units": "pixel", "box": box}
                        and binding["source_location"]["source_pixel_cover"] == box
                        and binding["derivation"]["text"] == p["text"]
                        and binding["derivation"]["text_sha256"] == p["text_sha256"], "source binding")
            require(packet["model_input"] == model_input == read(root / "model-input.json"), "model fields/bytes")
            require(packet["usage"] == dict(items=len(retained), text_utf8=used, image_bytes=0,
                                           wire_bytes=len(canonical(model_input))) and not packet["dropped"], "input budget")
            require(packet["token_count"] is None and not packet["tokenization_executed"], "tokenization claim")
            ref = refs[q["question_id"]]
            m = next(r for r in metrics if r["question_id"] == q["question_id"] and r["policy"] == policy_name)
            covered = [x for x in ref["required_paragraph_ids"] if x in retained]
            needed = ref["required_paragraph_ids"]
            require(m["required_ids"] == needed and m["covered_ids"] == covered
                    and m["missing_ids"] == [x for x in needed if x not in retained]
                    and m["coverage"] == (len(covered) / len(needed) if needed else None)
                    and m["all_required"] == (len(covered) == len(needed) if needed else None)
                    and m["limitation_present"] == (ref["limitation_paragraph_id"] in retained if not ref["answerable"] else None)
                    and m["answer_correctness"] is None, "metric meaning")
            checks.append(dict(question_id=q["question_id"], policy=policy_name, items=len(retained),
                               text_utf8=used, passed=True))
    require(study["retrieval"]["budget"]["max_items"] == 8
            and study["retrieval"]["budget"]["max_text_utf8"] == 1200, "audit contract")
    result = {"passed": True, "packets": checks, "ranking_queries": 24,
              "maximum_absolute_BM25_score_error": score_error, "model_calls": 0,
              "prepared_manifest_sha256": sha((prepared / "manifest.json").read_bytes()),
              "retrieval_manifest_sha256": sha((run / "manifest.json").read_bytes()),
              "measurement_summary_sha256": sha((measurement / "summary.json").read_bytes()),
              "independence_scope": "separate arithmetic and projection checks by the same author; locked original analyzer reused; no independent human semantic review"}
    write(output / "audit.json", result)
    print(canonical({"passed": True, "packets": len(checks), "ranking_queries": 24,
                     "maximum_absolute_BM25_score_error": score_error}).decode())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepared", required=True)
    parser.add_argument("--run", required=True)
    parser.add_argument("--measurement", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    audit(args.prepared, args.run, args.measurement, args.output)
