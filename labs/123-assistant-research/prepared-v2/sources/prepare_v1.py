"""Freeze authored native text, references and real PNGs; never call a model."""
import argparse
from importlib.metadata import version
import io
from pathlib import Path
import platform
from PIL import Image, ImageDraw, ImageFont

from common_v1 import (LAB, ROOT, canonical, checked_imports, identity, new_output,
                       read, require, sha, write, write_rows)


def paragraphs(group, page, revision):
    title = group["title"]
    if page == "A":
        b = group["b"] if revision == 2 else group["old_b"]
        update = (f"{title}更正记录：B从{group['old_b']}改为{b}，A仍为{group['a']}。"
                  if revision == 2 else f"{title}原版记录：B暂记为{b}，尚未收到更正。")
        return [
            f"{title}｜数据页｜修订{revision}。以下数字为作者构造的教学记录。",
            f"{title}的记录对象：{group['measurement']}。单位：{group['unit']}。{group['unit_note']}。",
            f"{title}数值：A = {group['a']}；B = {b}。",
            update,
            f"{title}范围：数字只代表这份教学记录，不是真实物理实验测量，也不是模型生成或实验结论。",
        ]
    return [
        f"{title}｜背景与限制页｜修订1。与同组数据页一起阅读。",
        f"{title}观察次数：每组只记了一次观察，没有多次重复的样本。不能把单次值称为多次试验的平均值。",
        f"{title}比较条件：{group['context']}",
        f"{title}未记录的因素：{group['unrecorded']}。现有资料不能确认“{group['cause_question']}”，不能从数值差推出这个原因。",
        group["extra_note"],
    ]


def wrapped(text, draw, font, width):
    lines, line = [], ""
    for char in text:
        if line and draw.textlength(line + char, font=font) > width:
            lines.append(line)
            line = char
        else:
            line += char
    if line:
        lines.append(line)
    require(lines, "empty paragraph")
    return lines


def render(doc, pieces, font_path):
    """Record the actual paragraph boxes; crop diagnostics exclude other paragraphs."""
    image = Image.new("RGB", (1200, 1600), "#faf9f5")
    draw = ImageDraw.Draw(image)
    font = ImageFont.truetype(str(font_path), 30, index=0)
    small = ImageFont.truetype(str(font_path), 23, index=0)
    heading = ImageFont.truetype(str(font_path), 42, index=0)
    draw.rectangle((0, 0, 1200, 12), fill="#176b64")
    draw.text((64, 48), doc["title"], font=heading, fill="#153a36")
    draw.text((64, 110), f"{doc['doc_id']}  /  REV {doc['revision']}  /  原创构造材料",
              font=small, fill="#4d6260")
    boxes, y = [], 185
    for piece in pieces:
        lines = wrapped(piece["text"], draw, font, 1032)
        bottom = y + 32 + 48 * len(lines)
        require(bottom < 1480, "page overflow")
        draw.rounded_rectangle((52, y - 10, 1148, bottom), radius=12,
                               fill="#ffffff", outline="#c9d6d1", width=2)
        draw.text((66, y), f"段 {piece['chunk_index'] + 1}", font=small, fill="#58746c")
        for index, line in enumerate(lines):
            draw.text((84, y + 34 + 48 * index), line, font=font, fill="#172c29")
        boxes.append({"evidence_id": piece["evidence_id"], "text": piece["text"],
                      "box": [52, y - 10, 1149, bottom + 1], "lines": lines,
                      "start": piece["start"], "end": piece["end"]})
        y = bottom + 28
    draw.text((64, 1535), "构造数据 · 非实测结果 · 原文含义需要另行判断", font=small, fill="#4d6260")
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue(), boxes


def reference(group, kind):
    key = group["id"]
    data = lambda n: f"{key.lower()}a:r2:c{n}"
    context = lambda n: f"{key.lower()}b:r1:c{n}"
    required = {
        "direct": [data(1), data(2)],
        "comparison": [data(1), data(2), context(2)],
        "limitation": [context(1)],
        "unanswerable": [],
    }[kind]
    facts = {
        "direct": [f"当前B为{group['b']}{group['unit']}", group["measurement"], group["unit_note"]],
        "comparison": [group["comparison_reference"]],
        "limitation": ["每组只有一次观察，不是多次试验平均值"],
        "unanswerable": [f"未记录{group['unrecorded']}，现有资料不能确认所问原因"],
    }[kind]
    return {"question_id": f"{key}-{kind}", "parent_id": key, "split": group["split"],
            "kind": kind, "answerable": kind != "unanswerable",
            "required_paragraph_ids": required,
            "limitation_paragraph_id": context(3) if kind == "unanswerable" else None,
            "reference_facts": facts, "author_declared": True,
            "scope": "whole-paragraph availability criterion, not a semantic scorer"}


def prepare(output, font_path):
    require(not Path(output).exists(), "output already exists")
    modules = checked_imports()
    spec, study = read(LAB / "corpus-spec-v1.json"), read(LAB / "study-v1.json")
    require(len(spec["groups"]) == 6, "parent count")
    font_path = Path(font_path).resolve()
    require(font_path.is_file(), "font missing")
    for split in ("development", "confirmation"):
        require([g["id"] for g in spec["groups"] if g["split"] == split]
                == study["parent_groups"][split], "split changed")
    output = new_output(output)
    for folder in ("sources", "native", "pages", "evaluation"):
        (output / folder).mkdir()
    for name in ("common_v1.py", "prepare_v1.py", "study-v1.json",
                 "corpus-spec-v1.json", "source-lock-v1.json"):
        (output / "sources" / name).write_bytes((LAB / name).read_bytes())
    retrieval = modules["retrieval"]
    docs, questions, references, layouts, heads, initial_heads = [], [], [], [], {}, {}
    for group in spec["groups"]:
        for page, revision in (("A", 1), ("A", 2), ("B", 1)):
            doc_id = (group["id"] + page).lower()
            body = "\n\n".join(paragraphs(group, page, revision))
            doc = retrieval.make_document(
                dict(doc_id=doc_id, collection_id="course", title=group["title"] +
                     (" · 数据页" if page == "A" else " · 背景与限制"),
                     text=body, course_path=None), revision, "operator_import")
            pieces = list(retrieval.chunks(doc))
            require(len(pieces) == 5, "unexpected chunk split")
            docs.append(doc)
            native_name, image_name = f"{doc_id}-r{revision}.txt", f"{doc_id}-r{revision}.png"
            (output / "native" / native_name).write_bytes(body.encode("utf-8"))
            raw, boxes = render(doc, pieces, font_path)
            (output / "pages" / image_name).write_bytes(raw)
            layouts.append(dict(doc_id=doc_id, revision=revision, parent_id=group["id"],
                                split=group["split"], native="native/" + native_name,
                                image="pages/" + image_name, image_sha256=sha(raw),
                                native_text_sha256=doc["text_sha256"], size=[1200, 1600],
                                paragraphs=boxes))
            heads[doc_id] = revision
            initial_heads.setdefault(doc_id, revision)
        for kind in ("direct", "comparison", "limitation", "unanswerable"):
            questions.append({"question_id": f"{group['id']}-{kind}", "query": group[kind + "_query"]})
            references.append(reference(group, kind))
    private = spec["private_control"]
    docs.append(retrieval.make_document(
        dict(doc_id=private["doc_id"].lower(), collection_id=private["collection_id"],
             title="作者权限诊断", text=private["text"], course_path=None), 1, "operator_import"))
    heads[private["doc_id"].lower()] = initial_heads[private["doc_id"].lower()] = 1
    policy = read(ROOT / "labs/96-assistant-delivery/src/llm_study_assistant/data/default-policy.json")
    policy["registered_collections"] = ["course", "private-control"]
    modules["resources"].validate(policy, "Policy")
    write_rows(output / "documents.jsonl", docs)
    write_rows(output / "questions.jsonl", questions)
    write_rows(output / "evaluation/references.jsonl", references)
    write(output / "current-heads.json", heads)
    write(output / "initial-heads.json", initial_heads)
    write(output / "policy.json", policy)
    write(output / "layout.json", layouts)
    # The same asset ID changes its bytes across bundles: current-head checks can detect staleness.
    bundles = {}
    for name, selection in (("initial", initial_heads), ("current", heads)):
        assets, views = [], []
        for layout in layouts:
            doc_id = layout["doc_id"]
            if selection[doc_id] != layout["revision"]:
                continue
            raw = (output / layout["image"]).read_bytes()
            assets.append(dict(asset_id=doc_id, kind="image", raw=raw, expected_sha256=sha(raw),
                               provenance="Original Lab123 authored teaching page; not a physical measurement. "
                               + f"{doc_id} document revision {layout['revision']}; native text sha256 "
                               + layout["native_text_sha256"]))
            views.append(dict(view_id=doc_id + "Full", source_id=doc_id, selector={"kind": "full"}))
            if doc_id.endswith("a"):
                views.append(dict(view_id=doc_id + "Number", source_id=doc_id,
                                  selector={"kind": "image", "units": "pixel",
                                            "box": layout["paragraphs"][2]["box"]}))
        catalog, files = modules["import_bundle_v1"].make_bundle(assets, views)
        bundles[name] = modules["import_bundle_v1"].write_bundle(output / ("bundle-" + name), catalog, files)
    manifest = {
        "schema": "lab123-prepared-v1", "authorship": spec["origin"],
        "documents": len(docs), "public_document_versions": 18, "public_current_documents": 12,
        "questions": len(questions), "answerable": sum(r["answerable"] for r in references),
        "parent_split": study["parent_groups"], "bundles": bundles,
        "font": {"path": str(font_path), "sha256": sha(font_path.read_bytes()), "redistributed": False},
        "environment": {"python": platform.python_version(), "pillow": version("Pillow"),
                        "jsonschema": version("jsonschema")},
        "source_lock_sha256": sha((LAB / "source-lock-v1.json").read_bytes()),
        "id_mapping": "parent IDs keep P01..P06; Lab96 document/operation IDs use lowercase",
        "model_runs": 0, "text_origin": "native authored text; projections authored_control",
        "files": [identity(p, output) for p in sorted(output.rglob("*")) if p.is_file()],
    }
    write(output / "manifest.json", manifest)
    print(canonical({"status": "prepared", "documents": len(docs), "pages": len(layouts),
                     "questions": len(questions), "manifest_sha256": sha((output / "manifest.json").read_bytes())}).decode())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True)
    parser.add_argument("--font", default="C:/Windows/Fonts/msyh.ttc")
    args = parser.parse_args()
    prepare(args.output, args.font)
