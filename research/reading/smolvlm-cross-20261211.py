"""Cross the two original image controls and test one synthetic fixed-length comparison."""
import argparse
from hashlib import sha256
import inspect
import json
from pathlib import Path
import re

from PIL import Image
import numpy as np
import torch
import transformers
from transformers import AutoProcessor, Idefics3ForConditionalGeneration

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PLAN = HERE / "smolvlm-cross-20261211-plan.json"
MODEL = ROOT / ".references/part16-instruction/smolvlm"


def digest(path):
    h = sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(2**20), b""):
            h.update(block)
    return h.hexdigest()


def read(path, expected=None):
    data = path.read_bytes()
    if expected is not None and sha256(data).hexdigest() != expected:
        raise ValueError(f"Changed input: {path.name}")
    return json.loads(data)


def fingerprint(t):
    return dict(shape=list(t.shape), dtype=str(t.dtype),
                sha256=sha256(t.contiguous().numpy().tobytes()).hexdigest())


def rgb(views):
    # The pinned processor maps [0,255] to [-1,1]. Require an exact recovery of the grid.
    values = (views * 0.5 + 0.5) * 255
    pixels = values.round().to(torch.uint8)
    assert (values - pixels).abs().max().item() < 0.0001
    return pixels.permute(0, 2, 3, 1).contiguous().numpy()


def generate(model, proc, prompt, image, case, item, mode, base, hooks):
    inputs = proc(text=prompt, images=[image], return_tensors="pt", images_kwargs=dict(
        do_image_splitting=mode["do_image_splitting"],
        size={"longest_edge": mode["longest_edge"]},
        max_image_size={"longest_edge": base["max_image_edge"]}))
    values = inputs["pixel_values"]
    before = fingerprint(values)
    if mode["name"] == "repeat":
        assert values.shape[1] == 3 and inputs["pixel_attention_mask"].all()
        values = values.clone()
        values[0, 0] = values[0, 2]
        values[0, 1] = values[0, 2]
        inputs["pixel_values"] = values
    ids = inputs["input_ids"]
    pixels = rgb(values[0])
    hashes = [sha256(v.tobytes()).hexdigest() for v in pixels]
    encoded = {k:fingerprint(v) for k,v in inputs.items()}
    hooks.clear()
    with torch.inference_mode():
        result = model.generate(**inputs, max_new_tokens=base["max_new_tokens"],
                                do_sample=False, num_beams=1, use_cache=True)
    assert torch.equal(result[:, :ids.shape[1]], ids) and len(hooks) == 1
    assert encoded == {k:fingerprint(v) for k,v in inputs.items()}
    new = result[0, ids.shape[1]:].tolist()
    raw = proc.tokenizer.decode(new, skip_special_tokens=False)
    answer = proc.tokenizer.decode(new, skip_special_tokens=True).strip()
    eos = model.generation_config.eos_token_id
    end = new[-1] in ([eos] if isinstance(eos, int) else eos)
    assert end or len(new) == base["max_new_tokens"]
    n = int((ids == model.config.image_token_id).sum().item())
    assert n == hooks[0]["after"][0] * hooks[0]["after"][1]
    row = dict(case=case, mode=mode["name"], rgb=item["rgb_sha256"], reference=item["reference"],
               input_ids=ids[0].tolist(), input_length=ids.shape[1], image_tokens=n,
               pixels=list(values.shape), pixel_mask=list(inputs["pixel_attention_mask"].shape),
               valid_image_pixels=inputs["pixel_attention_mask"].sum(dim=(-2,-1)).tolist(),
               connector=hooks[0], new_tokens=new, raw=raw, answer=answer, eos=end,
               exact=bool(re.fullmatch("[0-9]", answer)) and int(answer)==item["reference"],
               views=hashes, tensors=encoded, before_intervention=before)
    return row, pixels


def measure(model_dir):
    plan = read(PLAN)
    base = read(HERE / plan["base_plan"], plan["base_sha256"])
    prior = read(HERE / plan["baseline"], plan["baseline_sha256"])
    assert prior["plan"] == plan["base_sha256"]
    manifest = read(ROOT / base["model_manifest"], prior["model_manifest"])
    assert (manifest["model"], manifest["revision"]) == (base["model"], base["revision"])
    for entry in manifest["files"]:
        if digest(model_dir / entry["name"]) != entry["sha256"]:
            raise ValueError("Unexpected model file: " + entry["name"])
    assert str(torch.__version__) == prior["torch"] and transformers.__version__ == prior["transformers"]
    torch.set_num_threads(2)
    proc = AutoProcessor.from_pretrained(model_dir, local_files_only=True, use_fast=False)
    image_proc = proc.image_processor
    assert image_proc.image_mean == image_proc.image_std == [0.5]*3
    assert abs(image_proc.rescale_factor - 1/255) < 1e-12
    model = Idefics3ForConditionalGeneration.from_pretrained(
        model_dir, local_files_only=True, dtype=torch.float32, attn_implementation="sdpa").eval()
    message = [{"role":"user","content":[{"type":"image"},{"type":"text","text":base["prompt"]}]}]
    prompt = proc.apply_chat_template(message, add_generation_prompt=True, tokenize=False)
    assert prompt == prior["prompt"]
    hooks, rows, differences, conflicts = [], [], [], []
    def trace(module, inputs, output):
        hooks.append(dict(before=list(inputs[0].shape), after=list(output.shape)))
    handle = model.model.connector.register_forward_hook(trace)
    source = ROOT / plan["source_images"]
    old = {(r["case"],r["mode"]):r for r in prior["rows"]}
    try:
        for i, item in enumerate(base["cases"]):
            with Image.open(source / f"case-{i}.png") as file:
                image = file.convert("RGB")
            assert list(image.size)==base["size"] and sha256(image.tobytes()).hexdigest()==item["rgb_sha256"]
            current, last = {}, {}
            for mode in plan["modes"]:
                name = mode["name"]
                row, pixels = generate(model, proc, prompt, image, i, item, mode, base, hooks)
                rows.append(row)
                current[name], last[name] = row, pixels[-1].copy()
                if (i, name) in old:
                    expected = old[i, name]
                    changed = [k for k,v in expected.items() if row[k]!=v]
                    for j,h in enumerate(row["views"]):
                        with Image.open(source / f"case-{i}-{name}-{j}.png") as saved:
                            if h != sha256(saved.tobytes()).hexdigest():
                                changed.append(f"view-{j}")
                    if changed:
                        conflicts.append([i, name, changed])
                print(i, name, row["input_length"], repr(row["raw"]), row["exact"], flush=True)
            real, repeat = current["tiles"], current["repeat"]
            assert real["tensors"]["pixel_values"] == repeat["before_intervention"]
            assert repeat["views"] == [real["views"][-1]]*3
            assert all(repeat["tensors"][k]==v for k,v in real["tensors"].items() if k!="pixel_values")
            for a,b in plan["pairs"]:
                diff = (last[a]!=last[b]).any(axis=-1)
                x,y = current[a], current[b]
                differences.append(dict(case=i, pair=[a,b], changed_global_pixels=int(diff.sum()),
                    changed_inputs=sorted(k for k in x["tensors"] if x["tensors"][k]!=y["tensors"][k]),
                    changed_tokens=x["new_tokens"]!=y["new_tokens"], changed=x["answer"]!=y["answer"],
                    gained=not x["exact"] and y["exact"], lost=x["exact"] and not y["exact"]))
    finally:
        handle.remove()
    assert len(rows) == 20 and len(differences) == 24
    return dict(plan=digest(PLAN), runner=digest(Path(__file__)), model_manifest=prior["model_manifest"],
                torch=str(torch.__version__), transformers=transformers.__version__, cpu_threads=torch.get_num_threads(),
                processor=type(image_proc).__name__, processor_sha256=digest(Path(inspect.getfile(type(image_proc)))),
                prompt=prompt, rows=rows, differences=differences, baseline_conflicts=conflicts)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Run with Python assertions enabled")
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-dir", type=Path, default=MODEL)
    parser.add_argument("--out", type=Path, required=True, help="A new JSON file")
    args=parser.parse_args()
    if args.out.exists():
        parser.error("Output already exists")
    report=measure(args.model_dir.resolve(strict=True))
    with args.out.open("xb") as output:
        output.write((json.dumps(report, ensure_ascii=False, indent=2)+"\n").encode())
    print("Disagreements with the original eight runs:", report["baseline_conflicts"])
