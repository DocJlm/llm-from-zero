"""Bounded fixed-LLaVA input preparation; no pretrained model or network call."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image

LAB = Path(__file__).resolve().parent


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def verify_file(path, entry):
    path = Path(path)
    if path.stat().st_size != entry["bytes"]:
        raise ValueError(f"size mismatch: {path.name}")
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if digest != entry["sha256"]:
        raise ValueError(f"SHA mismatch: {path.name}")


def load_local(model_dir):
    from transformers import CLIPImageProcessor, LlamaTokenizerFast, LlavaProcessor
    model_dir = Path(model_dir)
    spec = read(LAB / "real-model-spec.json")
    for entry in spec["files"]:
        if entry["provenance"] == "locally_verified_small_file":
            verify_file(model_dir / entry["name"], entry)
    tokenizer = LlamaTokenizerFast.from_pretrained(model_dir, local_files_only=True)
    image_processor = CLIPImageProcessor.from_pretrained(model_dir, local_files_only=True)
    config = read(model_dir / "processor_config.json")
    template = (model_dir / "chat_template.jinja").read_text("utf-8")
    processor = LlavaProcessor(tokenizer=tokenizer, image_processor=image_processor, chat_template=template,
                              **{k:v for k,v in config.items() if k != "processor_class"})
    assert tokenizer.bos_token_id == 1 and tokenizer.eos_token_id == 2
    assert tokenizer.pad_token_id == 32001 and processor.image_token_id == 32000
    return spec, processor


def prepare(example, images_by_id, processor, *, training=False, geometry="native_center_crop"):
    """One user turn, one optional assistant target; image order follows image_ids."""
    from transformers.utils.chat_template_utils import render_jinja_template
    if geometry not in ("native_center_crop", "author_pad_then_native"):
        raise ValueError("unknown geometry policy")
    tok = processor.tokenizer
    question = example["question"]
    answer = example.get("answer") if training else None
    for text in [question] + ([answer] if training else []):
        if not isinstance(text, str) or not text.strip():
            raise ValueError("nonempty ordinary text required")
        if any(s in text for s in tok.all_special_tokens + ["USER:", "ASSISTANT:"]):
            raise ValueError("reserved token or role marker in ordinary text")
    if training and example.get("eos_supervised") is not True:
        raise ValueError("this single-turn training contract requires one explicit EOS")
    image_ids = example["image_ids"]
    if len(image_ids) != len(set(image_ids)):
        raise ValueError("duplicate image identity in one example")
    images = []
    for image_id in image_ids:
        if image_id not in images_by_id:
            raise ValueError("unknown image identity")
        row = images_by_id[image_id]
        path = LAB / "real-model-inputs" / row["file"]
        verify_file(path, row["identity"])
        with Image.open(path) as im:
            if im.mode != "RGB" or im.size != (row["width"], row["height"]):
                raise ValueError("unexpected decoded image shape or mode")
            rgb = np.array(im, dtype=np.uint8, copy=True)
            if hashlib.sha256(rgb.tobytes()).hexdigest() != row["decoded_rgb_sha256"]:
                raise ValueError("decoded RGB mismatch")
            image = im.copy()
        if geometry == "author_pad_then_native":
            side = max(image.size)
            bg = tuple(int(v*255) for v in processor.image_processor.image_mean)
            padded = Image.new("RGB", (side, side), bg)
            padded.paste(image, ((side-image.width)//2, (side-image.height)//2))
            image = padded
        images.append(image)
    content = [dict(type="image") for _ in images] + [dict(type="text", text=question)]
    messages = [dict(role="user", content=content)]
    if training:
        messages.append(dict(role="assistant", content=[dict(type="text", text=answer)]))
    prompts, spans = render_jinja_template(
        conversations=[messages], chat_template=processor.chat_template,
        return_assistant_tokens_mask=True, add_generation_prompt=not training, **tok.special_tokens_map)
    prompt = prompts[0]
    if prompt.count("<image>") != len(images):
        raise ValueError("per-example marker/image mismatch before expansion")
    intervals = []
    if training:
        if len(spans[0]) != 1:
            raise ValueError("expected exactly one assistant span")
        a, b = spans[0][0]
        if prompt[a:b] != answer + " ":
            raise ValueError("fixed template assistant content contract changed")
        def map_boundary(p):
            return p + prompt.count("<image>", 0, p) * 575 * len("<image>")
        intervals = [[map_boundary(a), map_boundary(b-1)]]
    expanded = prompt.replace("<image>", "<image>"*576)
    if training:
        intervals.append([len(expanded), len(expanded)+len(tok.eos_token)])
        prompt += tok.eos_token
        expanded += tok.eos_token
    encoded = tok(expanded, add_special_tokens=True, truncation=False, return_offsets_mapping=True)
    ids, offsets = encoded["input_ids"], encoded["offset_mapping"]
    selected = [b>a and any(b>lo and a<hi for lo,hi in intervals) for a,b in offsets]
    if any(s and tid in [1, 32000, 32001] for s,tid in zip(selected,ids)):
        raise ValueError("BOS/image/pad selected for supervision")
    for choose, (a,b) in zip(selected, offsets):
        outside = "".join(expanded[p] for p in range(a,b) if not any(lo<=p<hi for lo,hi in intervals)) if choose else ""
        if outside.strip():
            raise ValueError("supervised token contains non-answer role/content")
    labels = [tid if s else -100 for tid,s in zip(ids, selected)]
    if training:
        per_answer = [tid for tid,(a,b) in zip(ids,offsets) if b>a and b>intervals[0][0] and a<intervals[0][1]]
        if tok.decode(per_answer, skip_special_tokens=False).strip() != answer:
            raise ValueError("answer token span does not decode to exact answer")
        if sum(tid==2 for tid in labels) != 1 or sum(x!=-100 for x in labels[1:]) == 0:
            raise ValueError("nonempty answer plus exactly one EOS required")
    reserve = 0 if training else 32
    if len(ids) + reserve > 4096:
        raise ValueError("expanded input plus generation reserve exceeds context; no truncation")
    batch = processor(text=prompt, images=images or None, return_tensors="np", truncation=False)
    if batch["input_ids"][0].tolist() != ids:
        raise ValueError("actual processor token IDs differ from independent expansion")
    pixels = batch.get("pixel_values")
    pixel_count = 0 if pixels is None else len(pixels)
    if ids.count(32000) != len(images)*576 or pixel_count != len(images):
        raise ValueError("per-example visual count mismatch after processing")
    if pixels is not None and (pixels.shape[1:] != (3,336,336) or not np.isfinite(pixels).all()):
        raise ValueError("unexpected pixels")
    return dict(id=example["id"], image_ids=image_ids, geometry=geometry, training=training,
                prompt=prompt, input_ids=ids, attention_mask=[1]*len(ids), labels=labels if training else None,
                target_count=sum(x!=-100 for x in labels[1:]) if training else 0,
                offset_mapping=offsets, answer_intervals=intervals, pixel_values=pixels,
                image_token_count=ids.count(32000), input_length=len(ids), generation_reserve=reserve)


def collate(rows, *, training):
    """Return torch tensors; flatten pictures by batch row then image order, validate each row first."""
    import torch
    if not rows or any(row["training"] != training for row in rows):
        raise ValueError("nonempty batch with one mode required")
    if len({row["geometry"] for row in rows}) != 1:
        raise ValueError("one geometry policy per experiment batch")
    longest = max(len(row["input_ids"]) for row in rows)
    ids, masks, labels, pixels = [], [], [], []
    for row in rows:
        n = len(row["image_ids"])
        if row["input_ids"].count(32000) != n*576:
            raise ValueError("per-row image count mismatch")
        px = row["pixel_values"]
        if (0 if px is None else len(px)) != n:
            raise ValueError("per-row pixel count mismatch")
        pad = longest-len(row["input_ids"])
        pad_ids, pad_mask = [32001]*pad, [0]*pad
        ids.append(row["input_ids"]+pad_ids if training else pad_ids+row["input_ids"])
        masks.append(row["attention_mask"]+pad_mask if training else pad_mask+row["attention_mask"])
        if training:
            labels.append(row["labels"]+[-100]*pad)
        if px is not None:
            pixels.append(px)
    result = dict(input_ids=torch.tensor(ids, dtype=torch.long), attention_mask=torch.tensor(masks, dtype=torch.long))
    if training:
        result["labels"] = torch.tensor(labels, dtype=torch.long)
    if pixels:
        result["pixel_values"] = torch.from_numpy(np.concatenate(pixels, axis=0))
    return result
