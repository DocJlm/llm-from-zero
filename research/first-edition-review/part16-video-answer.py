"""Run all three original D02 video requests in CPU FP32 using the fixed Qwen checkpoint."""
import argparse
import gc
import hashlib
from importlib import metadata
import json
import math
import os
from pathlib import Path
import platform
import struct
import tempfile
import time

os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", TOKENIZERS_PARALLELISM="false")
import numpy as np
import torch
from transformers import AutoTokenizer, GenerationConfig, Qwen3VLConfig, Qwen3VLForConditionalGeneration
from transformers.integrations.accelerate import init_empty_weights
from transformers.modeling_utils import no_init_weights

ROOT = Path(__file__).resolve().parents[2]
LAB = ROOT / "labs/107-video-time-evidence"
FROZEN = ROOT / "research/video-qwen3vl-c2-freeze-acceptance-v1.json"


def read(path):
    return json.loads(path.read_bytes())


def write(path, data):
    with path.open("x", encoding="utf8", newline="\n") as stream:
        json.dump(data, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write("\n")


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def map_checkpoint(weights, spec, backing, config):
    """Widen the verified BF16 payload exactly, then let the OS page read-only FP32 weights."""
    assert weights.stat().st_size == spec["declared_bytes"] and digest(weights) == spec["upstream_lfs_sha256"]
    with weights.open("rb") as source, backing.open("xb") as expanded:
        size = struct.unpack("<Q", source.read(8))[0]
        header = json.loads(source.read(size))
        header.pop("__metadata__", None)
        tensors = sorted(header.items(), key=lambda item:item[1]["data_offsets"][0])
        cursor = 0
        for key, entry in tensors:
            a,b = entry["data_offsets"]
            assert a == cursor and entry["dtype"] == "BF16" and b-a == 2*math.prod(entry["shape"]), key
            cursor = b
        assert source.tell() + cursor == weights.stat().st_size
        while chunk := source.read(4*1024*1024):
            bits = np.frombuffer(chunk, dtype="<u2").astype("<u4")
            bits <<= 16
            expanded.write(bits.tobytes())
    assert backing.stat().st_size == 2*cursor
    with no_init_weights(), init_empty_weights(include_buffers=False):
        model = Qwen3VLForConditionalGeneration(config)
    mapped = np.memmap(backing, mode="r", dtype="<f4")
    state = {}
    for key, entry in tensors:
        a,b = entry["data_offsets"]
        state[key] = torch.from_numpy(mapped[a//2:b//2].reshape(entry["shape"]))
    assert config.tie_word_embeddings and "lm_head.weight" not in state
    state["lm_head.weight"] = state["model.language_model.embed_tokens.weight"]
    model.load_state_dict(state, strict=True, assign=True)
    model.tie_weights()
    model.requires_grad_(False).eval()
    assert all(p.device.type=="cpu" and p.dtype==torch.float32 for p in model.parameters())
    assert all(t.device.type=="cpu" for t in model.buffers())
    assert model.lm_head.weight.data_ptr() == model.get_input_embeddings().weight.data_ptr()
    assert all(model.get_parameter(k).data_ptr() == state[k].data_ptr() for k in state)
    return model, dict(stored_tensors=len(tensors), unique_parameters=sum(p.numel() for p in model.parameters()),
                       checkpoint_sha256=spec["upstream_lfs_sha256"], mapped_fp32_bytes=backing.stat().st_size)


def main(weights, inputs, out, scratch):
    spec = read(LAB/"d-plan-v1.json")
    model_spec = spec["models"]["qwen3vl_2b"]
    source = read(inputs/"inputs.json")
    assert metadata.version("transformers")==model_spec["transformers"] and source["revision"]==model_spec["revision"]
    jobs = [j for j in spec["jobs"] if j["group"]=="D02"]
    assert [s["job"] for s in source["selections"]] == [j["id"] for j in jobs]
    frozen = read(FROZEN)
    for row in frozen["model"]["runtime_small_files"]:
        assert digest(ROOT/row["path"]) == row["sha256"]
    folder = (ROOT / frozen["model"]["runtime_small_files"][0]["path"]).parent
    torch.set_num_threads(1)
    torch.manual_seed(1611)
    config = Qwen3VLConfig.from_pretrained(folder, local_files_only=True, attn_implementation="eager")
    tokenizer = AutoTokenizer.from_pretrained(folder, local_files_only=True, trust_remote_code=False)
    gen = GenerationConfig.from_pretrained(folder,local_files_only=True)
    gen.do_sample = False
    gen.num_beams = 1
    gen.max_new_tokens = 8
    gen.top_k = gen.top_p = gen.temperature = None
    gen.use_cache = True
    gen.repetition_penalty = 1.0
    assert gen.eos_token_id == [151645,151643] and gen.pad_token_id == 151643
    out.mkdir(parents=True, exist_ok=False)
    with tempfile.TemporaryDirectory(prefix="video-fp32-",dir=scratch,ignore_cleanup_errors=True) as temporary:
        start = time.perf_counter()
        model, loading = map_checkpoint(weights, model_spec["weight"], Path(temporary)/"weights.fp32", config)
        assert config.vision_config._attn_implementation == config.text_config._attn_implementation == "eager"
        write(out/"run.json", dict(model=source["model"], revision=source["revision"], loading=loading,
              load_and_expand_seconds=time.perf_counter()-start, attention="eager", device="CPU", dtype="float32", threads=1,
              python=platform.python_version(), torch=torch.__version__, transformers=metadata.version("transformers"),
              generation=gen.to_dict(), input_arrays_sha256=digest(inputs/"inputs.npz"), input_record_sha256=digest(inputs/"inputs.json")))
        print("model ready",flush=True)
        with np.load(inputs/"inputs.npz",allow_pickle=False) as data, torch.inference_mode():
            for case, job in zip(source["selections"], jobs, strict=True):
                name = case["sampling"]
                ids = torch.from_numpy(data[name+"_input_ids"])
                mask = torch.from_numpy(data[name+"_attention_mask"])
                patches = torch.from_numpy(data[name+"_patches"])
                assert hashlib.sha256(patches.numpy().tobytes()).hexdigest()==case["patch_sha256"]
                assert tokenizer.decode(ids[0].tolist(),skip_special_tokens=False,clean_up_tokenization_spaces=False)==case["decoded_prompt"]
                assert ids.shape==mask.shape==(1,case["input_length"]) and mask.all()
                begin = time.perf_counter()
                output = model.generate(input_ids=ids, attention_mask=mask, pixel_values_videos=patches,
                    video_grid_thw=torch.tensor([case["visual_grid"]]), generation_config=gen, use_model_defaults=False)
                elapsed = time.perf_counter()-begin
                assert torch.equal(output[:,:ids.shape[1]],ids)
                tokens = output[0,ids.shape[1]:].tolist()
                raw = tokenizer.decode(tokens,skip_special_tokens=True,clean_up_tokenization_spaces=False)
                normalized = raw.strip()
                choice = normalized if normalized in ("A","B","C") else None
                states = case["selected_states"]
                lamp = next((i for i,s in enumerate(states) if s.endswith("-light")),None)
                slot = next((i for i,s in enumerate(states) if s.startswith("slot-")),None)
                reference = "C" if lamp is None or slot is None or lamp==slot else ("A" if lamp<slot else "B")
                row=dict(job=job["id"], condition=job, tokens=tokens, raw=raw, decoded_with_special_tokens=tokenizer.decode(tokens),
                         choice=choice, view_reference=reference, matches=choice==reference,
                         stop="eos" if tokens and tokens[-1] in gen.eos_token_id else "token_limit",
                         generation_seconds=elapsed, input_ids=ids[0].tolist(), indices=case["indices"])
                write(out/(job["id"]+".json"),row)
                print(job["id"], repr(raw), reference, row["stop"], round(elapsed,2),flush=True)
        del model
        gc.collect()


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--weights",type=Path,required=True)
    parser.add_argument("--inputs",type=Path,default=Path(__file__).resolve().parent/"part16-video-record")
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--scratch",type=Path,help="Existing scratch directory with space for the 8.51 GB temporary mapping.")
    args=parser.parse_args()
    main(args.weights,args.inputs,args.out,args.scratch)
