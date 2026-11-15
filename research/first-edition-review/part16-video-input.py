"""Trace the three D02 frame selections through the real Qwen3-VL video processor."""
import argparse
from fractions import Fraction
import hashlib
from importlib import metadata
import json
import os
from pathlib import Path
import re
import subprocess
import sys

os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", TOKENIZERS_PARALLELISM="false")
import numpy as np
import torch
from transformers import AutoTokenizer
from transformers.models.qwen2_vl.image_processing_qwen2_vl_fast import Qwen2VLImageProcessorFast
from transformers.models.qwen3_vl.processing_qwen3_vl import Qwen3VLProcessor
from transformers.models.qwen3_vl.video_processing_qwen3_vl import Qwen3VLVideoProcessor

ROOT = Path(__file__).resolve().parents[2]
LAB = ROOT / "labs/107-video-time-evidence"
sys.path.insert(0, str(LAB))
import timeline


def read(path):
    return json.loads(path.read_bytes())


def sha(data):
    return hashlib.sha256(data).hexdigest()


def processor():
    frozen = read(ROOT / "research/video-qwen3vl-c2-freeze-acceptance-v1.json")
    extra = read(ROOT / "research/manifests/multimodal-video-qwen3vl-c2-runtime-source-v1.json")
    dist = metadata.distribution("transformers")
    assert dist.version == "4.57.3"
    for row in frozen["runtime_sources"] + [extra]:
        assert sha(Path(dist.locate_file(row["installed_distribution_relative"])).read_bytes()) == row["sha256"]
    for row in frozen["model"]["runtime_small_files"]:
        assert sha((ROOT / row["path"]).read_bytes()) == row["sha256"]
    folder = (ROOT / frozen["model"]["runtime_small_files"][0]["path"]).parent
    tokenizer = AutoTokenizer.from_pretrained(folder, local_files_only=True, trust_remote_code=False)
    tokenizer.padding_side = "left"
    return Qwen3VLProcessor(tokenizer=tokenizer, chat_template=read(folder/"chat_template.json")["chat_template"],
        image_processor=Qwen2VLImageProcessorFast(**read(folder/"preprocessor_config.json")),
        video_processor=Qwen3VLVideoProcessor(**read(folder/"video_preprocessor_config.json")))


def main(out):
    out.mkdir(parents=True, exist_ok=False)
    torch.set_num_threads(1)
    native = processor()
    base = LAB / "results/media-first-v1"
    film = base / "B01.mkv"
    probe = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_frames",
                                    "-show_streams", "-of", "json", str(film)])
    raw = subprocess.check_output(["ffmpeg", "-v", "error", "-nostdin", "-i", str(film),
                                  "-pix_fmt", "rgb24", "-f", "rawvideo", "pipe:1"])
    old = read(base/"B01-check.json")["observations"]
    assert sha(raw) == old["decoded_raw"]["sha256"]
    assert raw == (LAB/"materials-v1/cfr-13.rgb").read_bytes()
    frames = np.frombuffer(raw, dtype=np.uint8).reshape(13,64,96,3)
    info = json.loads(probe)
    stream = info["streams"][0]
    assert stream["time_base"] == "1/1000" and stream["avg_frame_rate"] == "25/1"
    states = {p.read_bytes():p.stem for p in (LAB/"materials-v1/states").glob("*.rgb")}
    rows = []
    for i, (pixels, f) in enumerate(zip(frames, info["frames"], strict=True)):
        state = states[pixels.tobytes()]
        rows.append(dict(frame_id=str(i), pts_tick=str(f["pts"]), duration_tick=str(f["duration"]), content_id=state,
                         state=dict(card=state.split("-")[0],lamp_on=state.endswith("-light"))))
    assert [int(r["frame_id"]) for r in rows if r["state"]["lamp_on"]] == old["lamp_frame_indices"]
    line = timeline.normalize(dict(source_id="B01", time_base=[1,1000], origin_tick="0",
        end_tick=str(int(rows[-1]["pts_tick"])+int(rows[-1]["duration_tick"])), timestamp_provenance="ffprobe decoded PTS",
        frames=rows))
    d = read(LAB/"d-plan-v1.json")
    question = read(LAB/"d-materials-v1.json")["questions"]["order"]
    prompt = native.apply_chat_template([{"role":"user","content":[{"type":"video"},{"type":"text","text":question}]}],
                                        tokenize=False,add_generation_prompt=True)
    arrays, selections = {}, []
    for job in (j for j in d["jobs"] if j["group"] == "D02"):
        name = job["sampling"]
        if name == "all13":
            times = [Fraction(int(r["pts_tick"]),1000) for r in rows]
        else:
            k = {"uniform_midpoint4":4, "uniform_midpoint8":8}[name]
            times = [Fraction(2*i+1, 2*k)*line.length for i in range(k)]
        mapping = timeline.sample(line, list(map(str,times)), "nearest_pts")
        indices = list(map(int, mapping["frames"]))
        chosen = np.ascontiguousarray(frames[indices].transpose(0,3,1,2))
        data = native(text=[prompt], videos=[chosen], padding=True, return_tensors=None, do_resize=False,
                      do_sample_frames=False, do_rescale=True, do_normalize=True, return_metadata=True,
                      input_data_format="channels_first", device="cpu",
                      video_metadata=[dict(total_num_frames=13,fps=25.0,frames_indices=indices.copy())])
        meta = data.pop("video_metadata")[0]
        data.convert_to_tensors("pt")
        ids = data["input_ids"][0].tolist()
        decoded = native.tokenizer.decode(ids,skip_special_tokens=False,clean_up_tokenization_spaces=False)
        patches = data["pixel_values_videos"].numpy()
        t,h,w = map(int,data["video_grid_thw"][0])
        inverse = patches.reshape(t,h//2,w//2,2,2,3,2,16,16).transpose(0,6,5,1,3,7,2,4,8).reshape(t*2,3,h*16,w*16)
        rgb = np.rint((inverse+1)*127.5).clip(0,255).astype(np.uint8)
        effective = indices + ([indices[-1]] if len(indices)%2 else [])
        assert np.array_equal(rgb, frames[effective].transpose(0,3,1,2))
        assert len(ids) <= 32768 and ids.count(native.video_token_id) == t*h*w//4
        marks = re.findall(r"<[0-9.]+ seconds>",decoded)
        assert len(marks)==t
        arrays[name+"_patches"]=patches
        arrays[name+"_input_ids"]=data["input_ids"].numpy()
        arrays[name+"_attention_mask"]=data["attention_mask"].numpy()
        selections.append(dict(job=job["id"],sampling=name,queries=list(map(str,times)),indices=indices,
            selected_states=[rows[i]["content_id"] for i in indices],patched_indices=effective,
            returned_metadata_indices=list(map(int,meta.frames_indices)),visual_grid=[t,h,w],time_strings=marks,
            input_length=len(ids),visual_positions=ids.count(native.video_token_id),raw_prompt=prompt,decoded_prompt=decoded,
            patch_shape=list(patches.shape),patch_sha256=sha(patches.tobytes()),recovered_rgb_sha256=sha(rgb.tobytes()),
            lamp_visible=any(rows[i]["state"]["lamp_on"] for i in indices)))
    np.savez_compressed(out/"inputs.npz", **arrays)
    record=dict(model=d["models"]["qwen3vl_2b"]["model_id"],revision=d["models"]["qwen3vl_2b"]["revision"],
                torch=str(torch.__version__),transformers=metadata.version("transformers"),source_sha256=sha(film.read_bytes()),
                decoded_rgb_sha256=sha(raw),frames=rows,selections=selections,
                scope="Input side of existing D02 jobs only. Real FFV1 decode, processor, token IDs and inverse pixel check. No model weight load, answers, training or device timing.")
    (out/"inputs.json").write_bytes((json.dumps(record,ensure_ascii=False,indent=2)+"\n").encode())
    for s in selections:print(s["sampling"],s["indices"],s["time_strings"],s["visual_positions"],s["lamp_visible"])


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    main(p.parse_args().out)
