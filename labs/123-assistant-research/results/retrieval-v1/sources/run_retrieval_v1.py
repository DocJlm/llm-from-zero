"""Retrieve and build packets without reading any evaluation labels or references."""
import argparse
from pathlib import Path
import time

from common_v1 import (LAB, ROOT, canonical, checked_imports, current_documents, identity,
                       new_output, read, read_rows, require, sha, verify_manifest, write)
from packing_v1 import select_units


def run(prepared, output):
    require(not Path(output).exists(), "output already exists")
    prepared = Path(prepared).resolve()
    manifest = verify_manifest(prepared)  # Integrity only; no reference content enters selection.
    modules = checked_imports()
    study = read(prepared / "sources/study-v1.json")
    output = new_output(output)
    (output / "sources").mkdir()
    for name in ("common_v1.py", "packing_v1.py", "run_retrieval_v1.py", "source-lock-v1.json"):
        (output / "sources" / name).write_bytes((LAB / name).read_bytes())
    started = time.perf_counter()
    documents = current_documents(read_rows(prepared / "documents.jsonl"),
                                  read(prepared / "current-heads.json"))
    policy = read(prepared / "policy.json")
    config = read(ROOT / "labs/96-assistant-delivery/src/llm_study_assistant/data/retrieval-config.json")
    retrieval, packet = modules["retrieval"], modules["packet_v4"]
    allowed = retrieval.allowed_documents(documents, policy, ["course"])
    allowed_chunks = [c for d in allowed for c in retrieval.chunks(d)]
    require(len(allowed) == 12 and len(allowed_chunks) == 60, "unexpected public corpus")
    layout = {(p["doc_id"], p["revision"]): p for p in read(prepared / "layout.json")}
    catalog_sha = manifest["bundles"]["current"]["catalog_sha256"]
    catalog = read(prepared / "bundle-current/catalog.json")
    state = {"allowed_assets": [a["asset_id"] for a in catalog["assets"]],
             "current_heads": {a["asset_id"]: a["identity"]["sha256"] for a in catalog["assets"]}}
    bundle = packet.make_bundle(prepared / "bundle-current", catalog_sha, state)
    items, diagnostics = [], []
    for question in read_rows(prepared / "questions.jsonl"):
        qid, query = question["question_id"], question["query"]
        request = dict(schema_version="lab96.v1", kind="ask", request_id=qid.lower(),
                       task_id="research-main", query=query, collections=["course"],
                       top_k=study["retrieval"]["top_k"], mode="generate")
        t0 = time.perf_counter()
        ranked = retrieval.retrieve(request, documents, policy, config, "retrieve-" + qid.lower())
        retrieval_seconds = time.perf_counter() - t0
        # A control recomputation, not a second model condition or another independent question.
        no_private = retrieval.retrieve(request, allowed, policy, config, "retrieve-" + qid.lower())
        require(ranked == no_private, "private documents influenced public retrieval")
        diagnostics.append({"question_id": qid, "private_add_remove_exact_equal": True,
                            "allowed_chunks": ranked["allowed_chunk_count"],
                            "statistical_chunks": ranked["statistical_chunk_count"]})
        write(output / "retrieval" / (qid + ".json"), ranked)
        for name in ("atomic", "adjacent"):
            t0 = time.perf_counter()
            selected = select_units(ranked["top_hits"], allowed_chunks, name, study["retrieval"]["budget"])
            require(selected["evidence"], "empty selection")
            plan_items, derivations = [], []
            for index, chunk in enumerate(selected["evidence"], 1):
                page = layout[(chunk["doc_id"], chunk["revision"])]
                box = next(p["box"] for p in page["paragraphs"] if p["evidence_id"] == chunk["evidence_id"])
                view_id = chunk["doc_id"] + "Full"
                plan_items.append(dict(slot_id=f"T{index}", view_id=view_id,
                                       use="text", derivation_id=f"D{index}"))
                derivations.append(dict(derivation_id=f"D{index}", view_id=view_id,
                                        source_selector=dict(kind="image", units="pixel", box=box),
                                        text=chunk["text"], origin="authored_control"))
            plan = dict(question=query, route="derived_text", items=plan_items,
                        budget=dict(max_items=8, max_text_utf8=1200,
                                    max_image_bytes=1048576, max_wire_bytes=65536))
            built = packet.build_packet(bundle, catalog_sha, state, plan, derivations)
            require(built["usage"]["items"] == selected["usage"]["items"]
                    and built["usage"]["text_utf8"] == selected["usage"]["text_utf8"]
                    and not built["dropped"], "projection changed frozen selection")
            packet.verify_packet(bundle, built, built["packet_sha256"])
            prefix = Path(name) / qid
            write(output / prefix / "selection.json", selected)
            write(output / prefix / "plan.json", plan)
            write(output / prefix / "derivations.json", derivations)
            write(output / prefix / "packet.json", built)
            write(output / prefix / "model-input.json", built["model_input"])
            items.append(dict(question_id=qid, policy=name, path=prefix.as_posix(),
                              retrieval_seconds=retrieval_seconds,
                              selection_projection_verify_seconds=time.perf_counter() - t0,
                              packet_sha256=built["packet_sha256"],
                              model_input_sha256=sha(canonical(built["model_input"]))))
    write(output / "acl-diagnostics.json", diagnostics)
    write(output / "run.json", {
        "schema": "lab123-retrieval-run-v1",
        "prepared_manifest_sha256": sha((prepared / "manifest.json").read_bytes()),
        "study_sha256": sha((prepared / "sources/study-v1.json").read_bytes()),
        "main_retrieval_calls": 24, "acl_control_retrieval_calls": 24,
        "packets": items, "model_calls": 0, "tokenization_executed": False,
        "elapsed_seconds": time.perf_counter() - started,
        "timing_scope": "single CPU mechanism run including control checks and disk writes; not model throughput",
        "references_used_for_selection": False,
    })
    write(output / "manifest.json", {
        "schema": "lab123-retrieval-files-v1",
        "files": [identity(p, output) for p in sorted(output.rglob("*")) if p.is_file()],
    })
    print(canonical({"status": "packets_frozen", "questions": 24, "packets": len(items),
                     "model_calls": 0, "elapsed_seconds": time.perf_counter() - started}).decode())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepared", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    run(args.prepared, args.output)
