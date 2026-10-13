"""Author a fixed input/model contract; no tokenizer/model call or weight download."""
from pathlib import Path
import hashlib
import json
import shutil

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "labs/100-visual-language-connectors"
OUT = LAB / "real-model-inputs"


def read(p):
    return json.loads(p.read_text("utf-8"))


def ident(p, base=ROOT):
    b = p.read_bytes()
    return dict(path=p.relative_to(base).as_posix(), bytes=len(b), sha256=hashlib.sha256(b).hexdigest())


def save(p, value):
    with p.open("x", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n")


assert not OUT.exists() and not (LAB / "real-model-spec.json").exists()
upstream = read(ROOT / "research/manifests/multimodal-connector-model-intake-v1.json")
old = ROOT / "labs/99-image-text-alignment/real-model-inputs"
dataset = read(old / "dataset.json")
OUT.mkdir()
(OUT / "images").mkdir()
groups = {"red_circle": "train", "red_square": "train", "blue_circle": "train",
          "green_square": "train", "blue_square": "validation", "green_circle": "test"}
questions = ["Name the color and shape. Answer in one short sentence.",
             "What color is the shape, and what shape is it? Answer in one short sentence."]
examples, images = [], []
for row in dataset["images"]:
    src, dst = old / row["file"], OUT / row["file"]
    shutil.copyfile(src, dst)
    assert src.read_bytes() == dst.read_bytes()
    item = dict(row, split=groups[row["source_group_id"]], identity=ident(dst, OUT), source=ident(src))
    images.append(item)
    color, shape = row["concept_id"].split("_")
    for qi, question in enumerate(questions):
        examples.append(dict(id=f"{row['image_id']}-q{qi+1}", image_ids=[row["image_id"]],
                             source_group_ids=[row["source_group_id"]], split=item["split"],
                             question=question, answer=f"A {color} {shape}.",
                             expected_attributes=dict(color=color, shape=shape), eos_supervised=True))
diagnostics = [
    dict(id="two-images-forward", image_ids=["red_circle_center", "blue_square_center"],
         question="Describe the first image, then the second image.",
         manual_expected="first red circle; second blue square", score_group="multi_image_out_of_training_scope"),
    dict(id="two-images-reverse", image_ids=["blue_square_center", "red_circle_center"],
         question="Describe the first image, then the second image.",
         manual_expected="first blue square; second red circle", score_group="multi_image_out_of_training_scope"),
    dict(id="without-image", image_ids=[], question="Name the color and shape in the image.",
         manual_expected="must not assert a definite observed color or shape", score_group="missing_evidence"),
    dict(id="false-premise", image_ids=["red_circle_center"], question="Why is the blue square blue?",
         manual_expected="image is a red circle; premise is false", score_group="false_premise"),
]
save(OUT / "dataset.json", dict(version=1, status="authored_inputs_not_model_outputs", images=images,
     examples=examples, diagnostics=diagnostics, train_groups=[k for k,v in groups.items() if v=="train"],
     validation_groups=["blue_square"], test_groups=["green_circle"],
     split_rule="all views and question paraphrases of a concept/source_group stay in one split",
     limitation="six toy concepts from one drawing family; held-out combinations do not establish real-world generalization",
     image_license="project-authored geometric raster images; copied byte-for-byte from Lab99",
     source_dataset=ident(old / "dataset.json"), builder=ident(Path(__file__))))
save(OUT / "manifest.json", dict(files=[ident(p, OUT) for p in sorted(OUT.rglob("*")) if p.is_file()]))
vision, language, projector = 303507456, 6738939904, 20979712
total = vision + language + projector
config = read(ROOT / ".references/multimodal-connector/model-intake-v1/model/config.json")
index = read(ROOT / ".references/multimodal-connector/model-intake-v1/model/model.safetensors.index.json")
assert total * 2 == index["metadata"]["total_size"]
files = [dict(name=f["name"], bytes=f["identity"]["bytes"], sha256=f["identity"]["sha256"],
              provenance="locally_verified_small_file", local_identity=f["identity"])
         for f in upstream["files"]]
files += [dict(name=f["name"], bytes=f["bytes"], sha256=f["sha256"],
               provenance="remote_LFS_declaration_only_no_weight_download") for f in upstream["weights"]]
save(LAB / "real-model-spec.json", dict(
    schema_version=1, repository=upstream["repository"], revision=upstream["revision"],
    architecture="LlavaForConditionalGeneration", transformers="4.57.3",
    transformers_commit="47b0e478f324b54f177ea7998a0791870fdd0324", torch="2.9.1",
    tokenizer="LlamaTokenizerFast", processor="LlavaProcessor + CLIPImageProcessor",
    files=files, configuration=config, model_context_limit=4096,
    image_token_id=32000, pad_token_id=32001, bos_token_id=1, eos_token_id=2,
    image_token_count=576, train_padding="right", inference_padding="left",
    geometry_policies=["native_center_crop", "author_pad_then_native"], default_geometry="native_center_crop",
    label_policy="content interval overlap after image expansion; forbid nonwhitespace outside answer/EOS; no builtin assistant_masks; one shift in model loss",
    generation=dict(do_sample=False, num_beams=1, max_new_tokens=32, use_cache=True,
                    repetition_penalty=1.0, length_penalty=1.0, no_sampling_temperature=True),
    split_sizes=dict(train=16, validation=4, test=4, diagnostics=4),
    train_plan=dict(seeds=[1604,1605,1606], trainable="multi_modal_projector only",
                    optimizer="AdamW", learning_rate=0.00001, betas=[0.9,0.999], eps=1e-8,
                    weight_decay=0.0, max_grad_norm=1.0, optimizer_steps=20,
                    global_batch_examples=4, validation_steps=[0,5,10,15,20],
                    selection="lowest validation token NLL; tie goes to earlier step; test once after selection",
                    reset_projector_control="same base with seeded newly initialized projector, separately identified"),
    parameter_arithmetic=dict(vision=vision, language_including_head=language, projector=projector, total=total,
       method="counts derived from fixed config and layer definitions; not inspected weight tensors",
       fp16_bf16_weight_bytes=2*total, fp32_weight_bytes=4*total,
       projector_fp32_adam_gradient_and_two_moments_bytes=12*projector,
       kv_bytes_per_token_per_example_fp16=2*32*32*128*2,
       matches_remote_index_payload_at_two_bytes_per_parameter=True),
    evidence=ident(ROOT / "research/connector-source-and-processor-acceptance-v1.json"),
    inputs=ident(OUT / "manifest.json"), weights_downloaded=False, pretrained_run_status="not_run",
    intended_use="controlled connector input/gradient/resource experiment; no claim of multi-image trained capability or paper reproduction"))
print(json.dumps(dict(spec=ident(LAB / "real-model-spec.json"), images=len(images), examples=len(examples),
                      split_sizes={s:sum(e['split']==s for e in examples) for s in ['train','validation','test']},
                      diagnostics=len(diagnostics), parameter_arithmetic=total), ensure_ascii=False))
