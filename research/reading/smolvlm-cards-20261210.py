"""Run the fixed 256M checkpoint on eight preregistered image/processor combinations."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory

from PIL import Image
import torch
import transformers
from transformers import AutoProcessor, Idefics3ForConditionalGeneration

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
PLAN=HERE/"smolvlm-cards-plan-20261210.json"
MODEL=ROOT/".references/part16-instruction/smolvlm"


def digest(path):
    h=sha256()
    with path.open("rb") as stream:
        for block in iter(lambda:stream.read(2**20),b""):
            h.update(block)
    return h.hexdigest()


def measure(model_dir=MODEL, export_dir=None):
    plan=json.loads(PLAN.read_bytes())
    manifest=json.loads((ROOT/plan["model_manifest"]).read_bytes())
    assert (manifest["model"],manifest["revision"])==(plan["model"],plan["revision"])
    for entry in manifest["files"]:
        if digest(model_dir/entry["name"]) != entry["sha256"]:
            raise ValueError(f"Checkpoint file differs: {entry['name']}")
    torch.set_num_threads(2)
    processor=AutoProcessor.from_pretrained(model_dir,local_files_only=True,use_fast=False)
    model=Idefics3ForConditionalGeneration.from_pretrained(model_dir,local_files_only=True,dtype=torch.float32,
                                                           attn_implementation="sdpa").eval()
    scene_file=ROOT/plan["scene"]
    scene=json.loads(scene_file.read_bytes())
    message=[{"role":"user","content":[{"type":"image"},{"type":"text","text":plan["prompt"]}]}]
    prompt=processor.apply_chat_template(message,add_generation_prompt=True,tokenize=False)
    hooks=[]
    def record_shape(module,inputs,output):
        hooks.append(dict(before=list(inputs[0].shape),after=list(output.shape)))
    handle=model.model.connector.register_forward_hook(record_shape)
    rows=[]
    try:
        for i,c in enumerate(plan["cases"]):
            with Image.open(scene_file.parent/c["source"]) as input_image:
                image=input_image.convert("RGB")
            for box,color in c["edits"]:
                image.paste(tuple(scene[color]),tuple(box))
            assert list(image.size)==plan["size"] and sha256(image.tobytes()).hexdigest()==c["rgb_sha256"]
            if export_dir is not None:
                image.save(export_dir/f"case-{i}.png")
            for mode in plan["modes"]:
                inputs=processor(text=prompt,images=[image],return_tensors="pt",images_kwargs=dict(
                    do_image_splitting=mode["do_image_splitting"],size={"longest_edge":mode["longest_edge"]},
                    max_image_size={"longest_edge":plan["max_image_edge"]}))
                if export_dir is not None:
                    # Both the scale and offset come from this pinned processor.
                    settings=processor.image_processor
                    assert settings.image_mean==settings.image_std==[0.5]*3
                    assert abs(settings.rescale_factor-1/255)<1e-12
                    for j,view in enumerate(inputs["pixel_values"][0]):
                        restored=(view*0.5+0.5)*255
                        pixels=restored.round().to(torch.uint8)
                        assert (restored-pixels).abs().max().item()<0.0001
                        Image.fromarray(pixels.permute(1,2,0).contiguous().numpy()).save(
                            export_dir/f"case-{i}-{mode['name']}-{j}.png")
                ids=inputs["input_ids"]
                hooks.clear()
                with torch.inference_mode():
                    tokens=model.generate(**inputs,max_new_tokens=plan["max_new_tokens"],do_sample=False,
                                          num_beams=1,use_cache=True)
                assert torch.equal(tokens[:,:ids.shape[1]],ids)
                assert len(hooks)==1
                new=tokens[0,ids.shape[1]:].tolist()
                raw=processor.tokenizer.decode(new,skip_special_tokens=False)
                answer=processor.tokenizer.decode(new,skip_special_tokens=True).strip()
                n=int((ids==model.config.image_token_id).sum().item())
                assert n==hooks[0]["after"][0]*hooks[0]["after"][1]
                eos=model.generation_config.eos_token_id
                end=new[-1] in ([eos] if isinstance(eos,int) else eos)
                assert end or len(new)==plan["max_new_tokens"]
                rows.append(dict(case=i,mode=mode["name"],rgb=c["rgb_sha256"],reference=c["reference"],
                                 input_ids=ids[0].tolist(),input_length=ids.shape[1],image_tokens=n,
                                 pixels=list(inputs["pixel_values"].shape),pixel_mask=list(inputs["pixel_attention_mask"].shape),
                                 valid_image_pixels=inputs["pixel_attention_mask"].sum(dim=(-2,-1)).tolist(),
                                 connector=hooks[0],new_tokens=new,raw=raw,answer=answer,eos=end,
                                 exact=bool(re.fullmatch("[0-9]",answer)) and int(answer)==c["reference"]))
    finally:
        handle.remove()
    assert len(rows)==8
    return dict(plan=digest(PLAN),model_manifest=digest(ROOT/plan["model_manifest"]),torch=str(torch.__version__),
                transformers=transformers.__version__,cpu_threads=torch.get_num_threads(),prompt=prompt,rows=rows)


if __name__=="__main__":
    assert __debug__
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-dir", type=Path, default=MODEL)
    parser.add_argument("--output-dir", type=Path, help="Save the measured views and answers in a new directory")
    args=parser.parse_args()
    if args.output_dir is None:
        if args.model_dir!=MODEL:
            parser.error("--model-dir requires --output-dir")
        data=measure()
        Path(__file__).with_suffix(".json").write_bytes((json.dumps(data,indent=2,ensure_ascii=False)+"\n").encode())
    else:
        output=args.output_dir.resolve()
        if output.exists():
            parser.error("output directory already exists")
        with TemporaryDirectory(dir=output.parent) as temp:
            staging=Path(temp)/"run"
            staging.mkdir()
            data=measure(args.model_dir.resolve(strict=True),staging)
            (staging/"answers.json").write_bytes((json.dumps(data,indent=2,ensure_ascii=False)+"\n").encode())
            staging.rename(output)
    for r in data["rows"]:
        print(r["case"],r["mode"],r["pixels"],r["image_tokens"],repr(r["raw"]),r["exact"])
