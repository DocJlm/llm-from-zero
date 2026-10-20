"""Rebuild prompts, tokenize independently of the adapter, and reconstruct every image patch."""
import argparse
import base64
import io
import json
import math
from pathlib import Path
import numpy as np
from PIL import Image
from tokenizers import AddedToken, Tokenizer

from common_v1 import (LAB, canonical, checked_imports, identity, new_output, read,
                       read_rows, require, sha, verify_manifest, write)


def messages_for(packet, output_rules):
    source = packet["model_input"]
    content = []
    for item in source["content"]:
        if item["modality"] == "text":
            require(set(item) == {"slot_id", "modality", "text", "origin", "perception_scope"}, "text metadata leak")
            content.append({"type": "text", "text": json.dumps(item, ensure_ascii=False)})
        else:
            label = {k: item[k] for k in ("slot_id", "modality", "width", "height")}
            content.extend([{"type": "text", "text": json.dumps(label, ensure_ascii=False)}, {"type": "image"}])
    content.append({"type": "text", "text": "问题：" + source["question"]})
    return [{"role": "system", "content": source["system"] + "\n" + output_rules},
            {"role": "user", "content": content}]


def render_two_messages(messages):
    require([m["role"] for m in messages] == ["system", "user"], "unexpected history")
    parts = []
    for message in messages:
        parts.append("<|im_start|>" + message["role"] + "\n")
        if isinstance(message["content"], str):
            parts.append(message["content"])
        else:
            for item in message["content"]:
                parts.append(item["text"] if item["type"] == "text" else "<|vision_start|><|image_pad|><|vision_end|>")
        parts.append("<|im_end|>\n")
    return "".join(parts) + "<|im_start|>assistant\n"


def manual_pixels(raw, settings, config):
    with Image.open(io.BytesIO(raw)) as image:
        require(image.mode == "RGB" and image.format == "PNG", "image format")
        width, height = image.size
        factor = config["patch_size"] * config["merge_size"]
        h, w = round(height / factor) * factor, round(width / factor) * factor
        if h * w > settings["max_pixels"]:
            ratio = math.sqrt(height * width / settings["max_pixels"])
            h, w = [max(factor, math.floor(x / ratio / factor) * factor) for x in (height, width)]
        elif h * w < settings["min_pixels"]:
            ratio = math.sqrt(settings["min_pixels"] / (height * width))
            h, w = [math.ceil(x * ratio / factor) * factor for x in (height, width)]
        resized = np.asarray(image.resize((w, h), resample=Image.Resampling.BICUBIC))
    pixels = (resized.astype(np.float64) * (1 / 255)).astype(np.float32)
    mean, std = [np.asarray(config[k], dtype=np.float32) for k in ("image_mean", "image_std")]
    pixels = (pixels - mean) / std
    patch, merge, temporal = config["patch_size"], config["merge_size"], config["temporal_patch_size"]
    require((patch, merge, temporal) == (14, 2, 2), "fixed patch configuration")
    gh, gw = h // patch, w // patch
    rows = []
    # Explicit loops rather than the implementation's reshape/transpose chain.
    for block_y in range(gh // merge):
        for block_x in range(gw // merge):
            for dy in range(merge):
                for dx in range(merge):
                    y, x = (block_y * merge + dy) * patch, (block_x * merge + dx) * patch
                    tile = pixels[y:y + patch, x:x + patch].transpose(2, 0, 1)
                    rows.append(np.repeat(tile[:, None, :, :], temporal, axis=1).reshape(-1))
    return np.stack(rows), [1, gh, gw], [w, h]


def audit(prepared, retrieval, state, processor, model_dir, output):
    prepared, retrieval, state, processor, model_dir = map(lambda p: Path(p).resolve(), (prepared, retrieval, state, processor, model_dir))
    for folder in (prepared, retrieval, state, processor):
        verify_manifest(folder)
    checked_imports()
    from qwen_adapter_v2 import OUTPUT_RULES, check_files, LOCK
    check_files(model_dir, LOCK["metadata"])
    run, protocol = read(processor / "report.json"), read(processor / "sources/processor-protocol-v1.json")
    require(run["passed"] and len(run["records"]) == 60, "incomplete processor run")
    for entry in read(processor / "additional-helper-identities.json"):
        from common_v1 import ROOT
        require(identity(ROOT / entry["path"]) == entry, "normalization/resize helper drift")
    output = new_output(output)
    for name in ("audit_processor_v1.py", "common_v1.py"):
        (output / name).write_bytes((LAB / name).read_bytes())
    tokenizer = Tokenizer.from_file(str(model_dir / "tokenizer.json"))
    # from_pretrained merges tokenizer_config additions. Raw tokenizer.json alone
    # omits image_pad/video_pad for this fixed repository revision.
    additions = read(model_dir / "tokenizer_config.json")["added_tokens_decoder"]
    registered = []
    for token_id, fields in sorted(additions.items(), key=lambda item: int(item[0])):
        before = tokenizer.token_to_id(fields["content"])
        token = AddedToken(**fields)
        if fields["special"]:
            tokenizer.add_special_tokens([token])
        else:
            tokenizer.add_tokens([token])
        require(tokenizer.token_to_id(fields["content"]) == int(token_id), "added token ID mismatch")
        if before is None:
            registered.append({"content": fields["content"], "id": int(token_id)})
    config = read(model_dir / "preprocessor_config.json")
    catalog = read(prepared / "bundle-current/catalog.json")
    views = {v["view_id"]: v for v in catalog["views"]}
    source_rows = {(r["question_id"], r["policy"]): r for r in read(retrieval / "run.json")["packets"]}
    state_rows = {(r["question_id"], r["policy"]): r for r in read(state / "report.json")["records"]}
    questions = {q["question_id"]: q["query"] for q in read_rows(prepared / "questions.jsonl")}
    expected = {q + "-" + p for q, p in source_rows}
    expected |= {p + "-image-" + v.lower() for p in protocol["image_diagnostics"]["parents"] for v in ("Full", "Number")}
    require(len(run["records"]) == len({r["key"] for r in run["records"]})
            and {r["key"] for r in run["records"]} == expected, "input matrix")
    checked, comparisons = [], []
    for entry in run["records"]:
        folder = processor / entry["path"]
        packet, report = read(folder / "packet.json"), read(folder / "report.json")
        require(sha(canonical({k: v for k, v in packet.items() if k != "packet_sha256"}))
                == packet["packet_sha256"] == report["packet_sha256"] == entry["packet_sha256"], "packet binding")
        require(report["settings"] == protocol["settings"] and report["model_loaded"] is False
                and report["model_execution"] == "not_started" and report["tokenization_executed"], "execution scope")
        if entry["family"] == "main_text":
            pair = (entry["question_id"], entry["policy"])
            original = read(retrieval / source_rows[pair]["path"] / "packet.json")
            observed = read(state / state_rows[pair]["observe"] / "report.json")["attempt"]["packet"]
            require(packet == observed and packet["model_input"] == original["model_input"]
                    and packet["bindings"] == original["bindings"], "source workspace snapshot")
            require(all(c["modality"] == "text" for c in packet["model_input"]["content"]), "main modality")
        else:
            require(packet["model_input"]["question"] == questions[entry["question_id"]]
                    and packet["model_input"]["route"] == "image"
                    and len(packet["model_input"]["content"]) == 1, "image question/route")
            require(packet["bindings"][0]["view_id"] == entry["parent_id"].lower() + "a" + entry["view"], "image preselection")
        messages = messages_for(packet, OUTPUT_RULES)
        prompt = render_two_messages(messages)
        require(messages == read(folder / "messages.json") and prompt.encode("utf-8") == (folder / "prompt.txt").read_bytes(), "manual template serialization")
        with np.load(folder / "inputs.npz", allow_pickle=False) as archive:
            arrays = {key: archive[key] for key in archive.files}
        require(set(arrays) == set(report["input_arrays"]), "array names")
        for key, value in arrays.items():
            require(report["input_arrays"][key] == dict(shape=list(value.shape), dtype=str(value.dtype), sha256=sha(value.tobytes(order="C"))), "array identity")
        images = [c for c in packet["model_input"]["content"] if c["modality"] == "image"]
        pixel_error, resized_size = None, None
        expanded = prompt
        if images:
            require(len(images) == 1 and set(arrays) == {"input_ids", "attention_mask", "pixel_values", "image_grid_thw"}, "image arrays")
            binding = packet["bindings"][0]
            view = views[binding["view_id"]]
            raw = base64.b64decode(images[0]["image_base64"])
            require(raw == (prepared / "bundle-current" / view["path"]).read_bytes()
                    and sha(raw) == binding["view_sha256"], "image payload")
            expected_pixels, grid, resized_size = manual_pixels(raw, protocol["settings"], config)
            require(arrays["image_grid_thw"].tolist() == [grid]
                    and arrays["pixel_values"].shape == expected_pixels.shape, "image grid/shape")
            pixel_error = float(np.max(np.abs(arrays["pixel_values"] - expected_pixels)))
            require(np.array_equal(arrays["pixel_values"], expected_pixels), "full manual image tensor differs")
            features = math.prod(grid) // 4
            require(expanded.count("<|image_pad|>") == 1, "image placeholders")
            expanded = expanded.replace("<|image_pad|>", "<|image_pad|>" * features)
            mapping = report["image_mapping"][0]
            require(mapping["grid_thw"] == grid and mapping["patch_interval"] == [0, math.prod(grid)], "patch mapping")
        else:
            require(set(arrays) == {"input_ids", "attention_mask"} and not report["image_mapping"], "text arrays")
        encoded = tokenizer.encode(expanded, add_special_tokens=False).ids
        require(arrays["input_ids"].tolist() == [encoded]
                and np.array_equal(arrays["attention_mask"], np.ones_like(arrays["input_ids"])), "manual tokenization or padding")
        require(len(encoded) == report["input_tokens"] == entry["input_tokens"]
                and len(encoded) + 512 <= 8192, "context count")
        if images:
            start, end = encoded.index(151652), encoded.index(151653)
            require(report["image_mapping"][0]["token_interval"] == [start + 1, end]
                    and encoded[start + 1:end] == [151655] * features, "image token mapping")
        checked.append({"key": entry["key"], "family": entry["family"], "tokens": len(encoded),
                        "tensor_bytes": sum(a.nbytes for a in arrays.values()),
                        "resized_wh": resized_size, "maximum_absolute_pixel_error": pixel_error,
                        "passed": True})
    for qid, policy in source_rows:
        if policy != "atomic":
            continue
        a, b = [next(x["tokens"] for x in checked if x["key"] == qid + "-" + p) for p in ("atomic", "adjacent")]
        comparisons.append({"question_id": qid, "atomic_tokens": a, "adjacent_tokens": b, "adjacent_minus_atomic": b - a})
    statistics = []
    for policy in ("atomic", "adjacent"):
        values = [x["tokens"] for x in checked if x["family"] == "main_text" and x["key"].endswith("-" + policy)]
        statistics.append(dict(policy=policy, n=len(values), total=sum(values), minimum=min(values), maximum=max(values), mean=sum(values) / len(values)))
    require([g["actual"] for g in run["guards"]] == ["packet_changed", "reserved_marker", "context_overflow"]
            and all(g["passed"] for g in run["guards"]), "guard outcomes")
    first_tokens = next(x["tokens"] for x in checked if x["key"] == "P01-direct-atomic")
    require(first_tokens + 512 > 1024, "overflow guard not independently explained")
    for folder in (prepared, retrieval, state, processor):
        verify_manifest(folder)
    result = dict(passed=True, inputs=checked, text_statistics=statistics, paired_text_counts=comparisons,
                  tokenizer_config_additions_registered=registered,
                  image_tensors_fully_rebuilt=12, successful_processor_inputs=60,
                  successful_guard_rejections=3, additional_tokenized_overflow_guard=1,
                  model_forward_calls=0, model_weights_loaded=False,
                  processor_manifest_sha256=sha((processor / "manifest.json").read_bytes()),
                  independence_scope="same-author separate manual serialization, shared pinned Rust tokenizer, and explicit Pillow/NumPy full tensor reconstruction; no model inference or independent human semantic review")
    write(output / "audit.json", result)
    print(canonical({"passed": True, "inputs": len(checked), "image_tensors": 12,
                     "max_pixel_error": max(x["maximum_absolute_pixel_error"] or 0 for x in checked),
                     "text_statistics": statistics, "model_forward_calls": 0}).decode())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("prepared", "retrieval", "state", "processor", "model-dir", "output"):
        parser.add_argument("--" + name, required=True)
    args = parser.parse_args()
    audit(args.prepared, args.retrieval, args.state, args.processor, args.model_dir, args.output)
