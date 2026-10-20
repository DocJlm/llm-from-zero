"""Separate author audit of prepared bytes, declared values, splits and crop geometry."""
import argparse
from pathlib import Path
from PIL import Image

from common_v1 import (LAB, canonical, identity, new_output, read, read_rows,
                       require, sha, verify_manifest, write)


def audit(prepared, output):
    prepared = Path(prepared).resolve()
    output = new_output(output)
    (output / "audit_data_v1.py").write_bytes(Path(__file__).read_bytes())
    (output / "common_v1.py").write_bytes((LAB / "common_v1.py").read_bytes())
    manifest = verify_manifest(prepared)
    spec, study = read(prepared / "sources/corpus-spec-v1.json"), read(prepared / "sources/study-v1.json")
    docs = read_rows(prepared / "documents.jsonl")
    docmap = {(d["doc_id"], d["revision"]): d for d in docs}
    questions = read_rows(prepared / "questions.jsonl")
    refs = read_rows(prepared / "evaluation/references.jsonl")
    heads, initial = read(prepared / "current-heads.json"), read(prepared / "initial-heads.json")
    layouts = read(prepared / "layout.json")
    require(len(docs) == len(docmap) == 19 and len(layouts) == 18, "document count")
    require(len(questions) == len(refs) == 24, "question count")
    require(len({q["question_id"] for q in questions}) == 24, "duplicate question")
    require({q["question_id"] for q in questions} == {r["question_id"] for r in refs}, "reference set")
    require(all(set(q) == {"question_id", "query"} for q in questions), "query file contains labels")
    require(sum(r["answerable"] for r in refs) == 18, "answerability denominator")
    qmap, rmap = {q["question_id"]: q for q in questions}, {r["question_id"]: r for r in refs}
    image_checks, gold_checks = [], []
    for g in spec["groups"]:
        prefix = g["id"].lower()
        require(g["id"] in study["parent_groups"][g["split"]], "split mismatch")
        for letter, revision in (("a", 1), ("a", 2), ("b", 1)):
            doc = docmap[(prefix + letter, revision)]
            text, parts = doc["text"], doc["text"].split("\n\n")
            raw = text.encode("utf-8")
            require(len(parts) == 5 and max(map(len, parts)) <= 600, "paragraph structure")
            require(len(raw) == doc["text_bytes"] and sha(raw) == doc["text_sha256"], "text identity")
            record = {k: doc[k] for k in ("doc_id", "collection_id", "revision", "title", "text_sha256", "course_path")}
            require(sha(canonical(record)) == doc["record_sha256"], "record identity")
            require(doc["collection_id"] == "course" and doc["source_kind"] == "operator_import", "origin")
            if letter == "a":
                b = g["old_b"] if revision == 1 else g["b"]
                require(parts[2] == f"{g['title']}数值：A = {g['a']}；B = {b}。", "numeric values")
                require(g["unit"] in parts[1] and g["measurement"] in parts[1]
                        and g["unit_note"] in parts[1], "unit or interpretation")
                require(heads[doc["doc_id"]] == 2 and initial[doc["doc_id"]] == 1, "data heads")
                if revision == 2:
                    require(f"B从{g['old_b']}改为{g['b']}" in parts[3], "correction")
            else:
                require("每组只记了一次观察" in parts[1] and g["context"] in parts[2], "context")
                require(g["unrecorded"] in parts[3] and g["cause_question"] in parts[3], "unknown cause")
                require(parts[4] == g["extra_note"], "source note")
                require(heads[doc["doc_id"]] == initial[doc["doc_id"]] == 1, "context heads")
            page = next(p for p in layouts if (p["doc_id"], p["revision"]) == (doc["doc_id"], revision))
            require(page["parent_id"] == g["id"] and page["split"] == g["split"], "page split")
            require((prepared / page["native"]).read_bytes() == raw, "native text projection")
            require(sha((prepared / page["image"]).read_bytes()) == page["image_sha256"], "image identity")
            with Image.open(prepared / page["image"]) as im:
                require(im.format == "PNG" and im.mode == "RGB" and list(im.size) == [1200, 1600], "PNG metadata")
            cursor, last_bottom = 0, 0
            require(len(page["paragraphs"]) == 5, "layout count")
            for index, (part, box) in enumerate(zip(parts, page["paragraphs"])):
                require(box["evidence_id"] == f"{doc['doc_id']}:r{revision}:c{index}", "paragraph identity")
                require(box["start"] == cursor and box["end"] == cursor + len(part)
                        and text[box["start"]:box["end"]] == box["text"] == part, "Unicode offsets")
                require("".join(box["lines"]) == part, "rendered line text")
                l, t, r, b = box["box"]
                require(0 <= l < r <= 1200 and last_bottom < t < b < 1480, "overlapping/outside boxes")
                last_bottom, cursor = b, cursor + len(part) + 2
            image_checks.append(identity(prepared / page["image"], prepared))
        for kind in ("direct", "comparison", "limitation", "unanswerable"):
            qid = f"{g['id']}-{kind}"
            require(qmap[qid]["query"] == g[kind + "_query"], "query changed")
            ref = rmap[qid]
            expected = {"direct": [f"{prefix}a:r2:c1", f"{prefix}a:r2:c2"],
                        "comparison": [f"{prefix}a:r2:c1", f"{prefix}a:r2:c2", f"{prefix}b:r1:c2"],
                        "limitation": [f"{prefix}b:r1:c1"], "unanswerable": []}[kind]
            require(ref["required_paragraph_ids"] == expected, "reference paragraph set")
            require(ref["parent_id"] == g["id"] and ref["split"] == g["split"]
                    and ref["kind"] == kind and ref["answerable"] == (kind != "unanswerable"), "reference role")
            require(ref["limitation_paragraph_id"] == (f"{prefix}b:r1:c3" if kind == "unanswerable" else None), "unknown limitation")
            gold_checks.append({"question_id": qid, "required_ids_checked": expected})
    private = docmap[(spec["private_control"]["doc_id"].lower(), 1)]
    require(private["text"] == spec["private_control"]["text"]
            and private["collection_id"] == "private-control", "private control")
    policy = read(prepared / "policy.json")
    require(policy["allowed_collections"] == ["course"] and policy["denied_documents"] == [], "shared ACL")
    crop_checks = []
    for name, selection in (("initial", initial), ("current", heads)):
        root = prepared / ("bundle-" + name)
        catalog = read(root / "catalog.json")
        require(sha((root / "catalog.json").read_bytes()) == manifest["bundles"][name]["catalog_sha256"], "catalog")
        require(len(catalog["assets"]) == 12 and len(catalog["views"]) == 18, "bundle count")
        for asset in catalog["assets"]:
            aid = asset["asset_id"]
            page = next(p for p in layouts if p["doc_id"] == aid and p["revision"] == selection[aid])
            require((root / asset["path"]).read_bytes() == (prepared / page["image"]).read_bytes(), "source bytes")
        for view in catalog["views"]:
            asset = next(a for a in catalog["assets"] if a["asset_id"] == view["source_id"])
            require(view["source_sha256"] == asset["identity"]["sha256"], "view binding")
            with Image.open(root / asset["path"]) as source, Image.open(root / view["path"]) as viewim:
                rect = view["transform"]["crop"]
                require(source.crop(rect).tobytes() == viewim.tobytes()
                        and viewim.size == (rect[2] - rect[0], rect[3] - rect[1]), "crop pixel equality")
            if view["view_id"].endswith("Number"):
                page = next(p for p in layouts if p["doc_id"] == view["source_id"] and p["revision"] == selection[view["source_id"]])
                require(rect == page["paragraphs"][2]["box"]
                        and rect[1] > page["paragraphs"][1]["box"][3]
                        and rect[3] < page["paragraphs"][3]["box"][1], "crop excludes units and correction")
                crop_checks.append({"bundle": name, "view_id": view["view_id"], "box": rect})
    result = {"passed": True, "prepared_manifest_sha256": sha((prepared / "manifest.json").read_bytes()),
              "documents": 19, "paragraphs_with_offsets": 90, "images": image_checks,
              "numeric_crop_checks": crop_checks, "questions": gold_checks,
              "reference_semantics": "author-declared, not independently human adjudicated",
              "model_runs": 0, "scope": "separate audit script by the same author; visual review recorded separately"}
    write(output / "audit.json", result)
    print(canonical({"passed": True, "public_paragraphs": 90, "numeric_crops": len(crop_checks),
                     "questions": len(gold_checks)}).decode())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepared", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    audit(args.prepared, args.output)
