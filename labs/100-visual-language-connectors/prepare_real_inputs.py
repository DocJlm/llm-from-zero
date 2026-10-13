"""Save actual tokenizer/processor records for every declared example, without model weights."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil

os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"
os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
import numpy as np
from real_model_io import LAB, read, load_local, prepare, collate, verify_file


def ident(p, base):
    b=p.read_bytes()
    return dict(path=p.relative_to(base).as_posix(), bytes=len(b), sha256=hashlib.sha256(b).hexdigest())


def save(path, value):
    with path.open("x", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+"\n")


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--model-dir", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args=parser.parse_args()
    output=args.output.resolve()
    if not output.is_relative_to((LAB/"results").resolve()) or output==(LAB/"results").resolve() or output.exists():
        parser.error("output must be a new directory beneath this lab/results")
    spec, processor=load_local(args.model_dir)
    manifest=read(LAB/"real-model-inputs/manifest.json")
    for row in manifest["files"]:
        verify_file(LAB/"real-model-inputs"/row["path"], row)
    data=read(LAB/"real-model-inputs/dataset.json")
    by_id={row["image_id"]:row for row in data["images"]}
    output.mkdir(parents=True)
    (output/"source-copy").mkdir()
    for name in ["real_model_io.py", "prepare_real_inputs.py"]:
        shutil.copyfile(LAB/name, output/"source-copy"/(name+".txt"))
    summaries=[]
    try:
        for geometry in spec["geometry_policies"]:
            folder=output/geometry
            folder.mkdir()
            for training, examples in [(True,data["examples"]),(False,data["examples"]+data["diagnostics"])]:
                rows=[]
                for example in examples:
                    row=prepare(example,by_id,processor,training=training,geometry=geometry)
                    tag=example["id"]+("-train" if training else "-infer")
                    pixels=row["pixel_values"]
                    if pixels is not None:
                        np.savez_compressed(folder/(tag+"-pixels.npz"),pixel_values=pixels)
                    record={k:v for k,v in row.items() if k!="pixel_values"}
                    record["pixel_shape"]=None if pixels is None else list(pixels.shape)
                    record["pixel_sha256"]=None if pixels is None else hashlib.sha256(pixels.tobytes()).hexdigest()
                    save(folder/(tag+".json"),record)
                    rows.append(row)
                    summaries.append({k:record[k] for k in ["id","training","geometry","input_length","target_count","image_token_count"]})
                tensors=collate(rows,training=training)
                # Batch of all declared rows checks left/right padding and mixed 0/1/2 images, not a recommended model batch size.
                np.savez_compressed(folder/("training-batch.npz" if training else "inference-batch.npz"),
                                    **{k:v.numpy() for k,v in tensors.items()})
                attention=tensors["attention_mask"].numpy()
                assert attention.sum(axis=1).tolist()==[row["input_length"] for row in rows]
                if training:
                    labels=tensors["labels"].numpy()
                    assert np.all(labels[attention==0]==-100)
                    assert (labels[:,1:]!=-100).sum(axis=1).tolist()==[row["target_count"] for row in rows]
                    assert np.all(labels[tensors["input_ids"].numpy()==32000]==-100)
        save(output/"report.json",dict(created_utc=datetime.now(timezone.utc).isoformat(),
             status="all_declared_inputs_prepared_not_pretrained_model_execution",records=summaries,
             record_count=len(summaries), geometries=spec["geometry_policies"],
             tokenizer=type(processor.tokenizer).__name__,processor=type(processor).__name__,
             model_spec=ident(LAB/"real-model-spec.json",LAB),inputs=ident(LAB/"real-model-inputs/manifest.json",LAB),
             validation="per-row exact IDs, character spans, RGB identities, image counts/context; whole-set batching pad/label invariants",
             weights_downloaded=False, pretrained_models_executed=0, gpu_or_api_used=False))
    except Exception as exc:
        save(output/"error.json",dict(type=type(exc).__name__,message=str(exc),completed=len(summaries)))
        raise
    finally:
        save(output/"manifest.json",dict(files=[ident(p,output) for p in sorted(output.rglob("*")) if p.is_file()]))
    print(json.dumps(dict(output=str(output),prepared=len(summaries),status="passed")))


if __name__=="__main__":
    main()
