"""Execute fixed C2 inputs against installed upstream classes; never read expectations or files."""
from copy import deepcopy
from types import SimpleNamespace
import math

import numpy as np
import torch
from transformers.models.qwen3_vl.configuration_qwen3_vl import Qwen3VLVisionConfig
from transformers.models.qwen3_vl.modeling_qwen3_vl import (
    Qwen3VLModel, Qwen3VLTextModel, Qwen3VLTextRotaryEmbedding, Qwen3VLVisionAttention,
)
from transformers.video_utils import VideoMetadata


class C2InputError(ValueError):
    def __init__(self, error_code, message):
        super().__init__(message)
        self.error_code = error_code


def fail(code, message):
    raise C2InputError(code, message)


def positive_integer(value):
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


def envelope(case, inputs):
    registry = {v["id"]: v for v in inputs["videos"]}
    if case["kind"] == "processor":
        names = [name for row in case["rows"] for name in row["videos"]]
        rows = [{"video_count": len(row["videos"]), "question": row["question"]} for row in case["rows"]]
    else:
        names = case["videos"]
        rows = [{"video_count": len(names), "question": "Q"}]
    videos = [deepcopy(registry[name]) for name in names]
    metadata = deepcopy(case.get("metadata_override", [v["metadata"] for v in videos]))
    if case.get("omit_metadata"):
        metadata = None
    return {"videos": videos, "metadata": metadata, "rows": rows,
            "do_sample_frames": "sample_fps" in case,
            "allow_missing_metadata": case.get("allow_missing_metadata_observation", False)}


def validate_envelope(data, limits):
    videos, rows = data["videos"], data["rows"]
    if not (1 <= len(videos) <= limits["max_videos"] and 1 <= len(rows) <= limits["max_rows"]):
        fail("resource_bound", "Video or row count exceeds this finite CPU contract.")
    total = 0
    for video in videos:
        shape = video["shape_TCHW"]
        if len(shape) != 4 or not all(positive_integer(x) for x in shape):
            fail("resource_bound", "TCHW must have four positive integer dimensions, excluding bool.")
        t, c, h, w = shape
        total += t*c*h*w
        if t > limits["max_frames"] or h > limits["max_height"] or w > limits["max_width"]:
            fail("resource_bound", "T/H/W exceeds the declared finite CPU limit.")
    if total > limits["max_total_input_scalars"]:
        fail("resource_bound", "Input scalar count exceeds the declared limit.")
    if any(v["shape_TCHW"][1] != 3 for v in videos):
        fail("channel_count", "This contract requires exactly three channels.")
    if any(v["shape_TCHW"][2] % 32 or v["shape_TCHW"][3] % 32 for v in videos):
        fail("spatial_multiple", "Unresized height and width must be divisible by 32.")
    if any(not isinstance(r["video_count"], int) or isinstance(r["video_count"], bool)
           or r["video_count"] < 0 for r in rows) or sum(r["video_count"] for r in rows) != len(videos):
        fail("placeholder_count", "Row video placeholders must match supplied video arrays.")
    metadata = data["metadata"]
    if metadata is None and data["allow_missing_metadata"] and not data["do_sample_frames"]:
        return
    if not isinstance(metadata, list) or len(metadata) != len(videos):
        fail("metadata_count", "Every video needs one metadata record.")
    for video, meta in zip(videos, metadata):
        fps = meta.get("fps")
        if not isinstance(fps, (int, float)) or isinstance(fps, bool):
            fail("fps_type", "fps must be a number, excluding bool.")
        if not math.isfinite(fps):
            fail("fps_finite", "fps must be finite.")
        if fps <= 0:
            fail("fps_positive", "fps must be positive.")
        indices = meta.get("frames_indices")
        if not isinstance(indices, list) or len(indices) != video["shape_TCHW"][0]:
            fail("indices_length", "Source index count must equal the supplied frame count.")
        if any(not isinstance(i, int) or isinstance(i, bool) for i in indices):
            fail("index_type", "Frame indices must be integers, excluding bool.")
        source_count = meta.get("total_num_frames")
        if not positive_integer(source_count) or any(i < 0 or i >= source_count for i in indices):
            fail("index_range", "Frame index is outside the declared source.")
        if any(a > b for a, b in zip(indices, indices[1:])):
            fail("index_order", "Frame indices must be nondecreasing.")
    if data["do_sample_frames"]:
        for video, meta in zip(videos, metadata):
            t = video["shape_TCHW"][0]
            if meta["total_num_frames"] != t or meta["frames_indices"] != list(range(t)):
                fail("resample_presampled", "Do not resample sparse inputs without composing their source mapping.")


def build_tensor(video):
    t, c, h, w = video["shape_TCHW"]
    recipe = video["recipe"]
    if recipe["kind"] == "constant_rgb":
        return torch.tensor(recipe["rgb"], dtype=torch.uint8, device="cpu")[None, :, None, None].expand(t,c,h,w).clone()
    if recipe["kind"] != "coordinate":
        raise ValueError("Unknown authored video recipe")
    return (
        recipe["offset"]
        + torch.arange(t, dtype=torch.float32)[:, None, None, None]*100000
        + torch.arange(c, dtype=torch.float32)[None, :, None, None]*10000
        + torch.arange(h, dtype=torch.float32)[None, None, :, None]*100
        + torch.arange(w, dtype=torch.float32)[None, None, None, :]
    )


def prepared(case, inputs):
    data = envelope(case, inputs)
    validate_envelope(data, inputs["envelope_limits"])
    arrays = [build_tensor(video) for video in data["videos"]]
    return data, arrays


def video_options(case, data):
    normalize = case.get("normalize_rgb", False)
    options = {"do_resize": False, "do_sample_frames": data["do_sample_frames"],
               "do_rescale": normalize, "do_normalize": normalize,
               "input_data_format": "channels_first", "device": "cpu", "return_metadata": True}
    if data["metadata"] is not None:
        options["video_metadata"] = deepcopy(data["metadata"])
    if data["do_sample_frames"]:
        options["fps"] = case["sample_fps"]
    return options


def run_processor(case, inputs, runtime, extra=None):
    data, arrays = prepared(case, inputs)
    conversations = [
        [{"role": "user", "content": [{"type": "video"} for _ in range(row["video_count"])]
          + [{"type": "text", "text": row["question"]}]}]
        for row in data["rows"]
    ]
    raw_text = runtime.processor.apply_chat_template(
        conversations, tokenize=False, add_generation_prompt=True,
    )
    runtime.processor.tokenizer.padding_side = case.get("padding_side", "right")
    options = video_options(case, data)
    options.update(extra or {})
    # Metadata are mappings, not numeric tensors. Retain them separately before native conversion.
    output = runtime.processor(text=raw_text, videos=arrays, padding=True,
                               return_tensors=None, **options)
    metadata = output.pop("video_metadata", None)
    output.convert_to_tensors("pt")
    result = dict(output)
    result["video_metadata"] = metadata
    result["group_times_from_returned_metadata"] = [
        runtime.processor._calculate_timestamps(np.array(meta.frames_indices, dtype=np.int64),
                                               meta.fps, runtime.video_processor.merge_size)
        for meta in metadata
    ] if metadata is not None else None
    result["raw_templates"] = raw_text
    result["decoded_active"] = [
        runtime.processor.tokenizer.decode(
            ids[mask.bool()].tolist(), skip_special_tokens=False, clean_up_tokenization_spaces=False,
        )
        for ids, mask in zip(result["input_ids"], result["attention_mask"])
    ]
    result["tensor_shapes"] = {k: list(v.shape) for k,v in output.items() if isinstance(v, torch.Tensor)}
    result["tensor_dtypes"] = {k: str(v.dtype) for k,v in output.items() if isinstance(v, torch.Tensor)}
    result["tensor_devices"] = {k: str(v.device) for k,v in output.items() if isinstance(v, torch.Tensor)}
    return result


def rope_result(ids, grids, masks, runtime):
    positions, deltas = Qwen3VLModel.get_rope_index(
        SimpleNamespace(config=runtime.config),
        input_ids=torch.tensor(ids, dtype=torch.long),
        video_grid_thw=torch.tensor(grids, dtype=torch.long),
        attention_mask=torch.tensor(masks, dtype=torch.long),
    )
    return {"input_ids": ids, "attention_mask": masks, "video_grid_thw": grids,
            "position_ids": positions, "rope_deltas": deltas}


@torch.no_grad()
def execute(case, inputs, runtime):
    kind = case["kind"]
    if kind == "video_pack":
        data, arrays = prepared(case, inputs)
        output = runtime.video_processor(videos=arrays, return_tensors="pt", **video_options(case, data))
        return {**dict(output), "tensor_shape": list(output["pixel_values_videos"].shape),
                "tensor_dtype": str(output["pixel_values_videos"].dtype),
                "tensor_device": str(output["pixel_values_videos"].device)}
    if kind == "processor":
        return run_processor(case, inputs, runtime)
    if kind == "text_only":
        result = runtime.processor(text=case["text"], return_tensors="pt")
        return dict(result)
    if kind == "timestamp_helper":
        result = {}
        for form in case["forms"]:
            indices = deepcopy(case["indices"]) if form == "list" else np.array(case["indices"], dtype=np.int64)
            before = deepcopy(indices)
            timestamps = runtime.processor._calculate_timestamps(
                indices, case["fps"], runtime.video_processor.merge_size,
            )
            result[form] = {"before": before, "after": indices, "timestamps": timestamps}
        return result
    if kind == "rope_positions":
        return rope_result(case["input_ids"], case["video_grid_thw"], case["attention_mask"], runtime)
    if kind == "rope_padding":
        first = next(c for c in inputs["normal_cases"] if c["id"] == case["first_row_case"])
        n = len(first["input_ids"][0]); short = case["second_row"]; gap = n-len(short)
        result = {}
        for side in case["sides"]:
            ids = [case["pad_id"]]*gap+short if side == "left" else short+[case["pad_id"]]*gap
            masks = [0]*gap+[1]*len(short) if side == "left" else [1]*len(short)+[0]*gap
            result[side] = rope_result([first["input_ids"][0], ids],
                first["video_grid_thw"]+[case["second_grid"]], [[1]*n,masks], runtime)
        return result
    if kind == "interleaved_frequency_tags":
        values = (torch.arange(3)[:,None,None,None]*10000
                  + torch.arange(2)[None,None,:,None]*100
                  + torch.arange(64)[None,None,None,:])
        before = values.clone()
        output = Qwen3VLTextRotaryEmbedding.apply_interleaved_mrope(None, values, case["mrope_section"])
        return {"before": before, "after": values, "output": output,
                "input_temporal_plane_mutated": not torch.equal(values[0], before[0]),
                "other_planes_unchanged": torch.equal(values[1:], before[1:])}
    if kind == "vision_attention":
        config = Qwen3VLVisionConfig(hidden_size=case["hidden_size"], num_heads=case["num_heads"],
            intermediate_size=8, depth=1, out_hidden_size=4, deepstack_visual_indexes=[])
        config._attn_implementation = case["implementation"]
        module = Qwen3VLVisionAttention(config).to(device="cpu", dtype=torch.float64).eval()
        for parameter, name in [(module.qkv.weight,"qkv_weight"), (module.qkv.bias,"qkv_bias"),
                                (module.proj.weight,"output_weight"), (module.proj.bias,"output_bias")]:
            parameter.copy_(torch.tensor(case[name], dtype=torch.float64))
        values = torch.tensor(case["values"], dtype=torch.float64)
        position = tuple(torch.tensor(case[k], dtype=torch.float64) for k in ["position_cos","position_sin"])
        cuts = torch.tensor(case["cu_seqlens"], dtype=torch.int32)
        grouped = module(values, cuts, position_embeddings=position)
        changed = values.clone()
        changed[case["cu_seqlens"][1]:] += case["second_group_perturbation"]
        perturbed = module(changed, cuts, position_embeddings=position)
        merged = module(values, torch.tensor(case["merged_control_cu_seqlens"],dtype=torch.int32),
                        position_embeddings=position)
        return {"grouped": grouped, "perturbed": perturbed, "merged_control": merged,
                "first_group_unchanged_by_second_group_perturbation":
                    torch.equal(grouped[:case["cu_seqlens"][1]],perturbed[:case["cu_seqlens"][1]]),
                "parameters": {k:v.detach().clone() for k,v in module.state_dict().items()},
                "component": {"hidden_size":4,"num_heads":1,"dtype":"torch.float64","device":"cpu",
                              "implementation":config._attn_implementation,"trained_weights":False}}
    if kind == "deepstack_add":
        b,p,c = case["shape"]
        hidden = (torch.arange(b)[:,None,None]*100 + torch.arange(p)[None,:,None]*10
                  + torch.arange(c)[None,None,:]).to(torch.float64)
        before = hidden.clone()
        result = Qwen3VLTextModel._deepstack_process(None,hidden,torch.tensor(case["visual_mask"]),
                                                    torch.tensor(case["visual_values"],dtype=torch.float64))
        return {"hidden_before":before,"hidden_after":result,"return_is_input_tensor":result is hidden}
    raise ValueError("Unknown frozen C2 case kind: "+kind)


def observe(case, inputs, runtime):
    if case["kind"] == "video_count_helper":
        return runtime.processor._get_num_multimodal_tokens(video_sizes=case["video_sizes"])
    if case["kind"] == "sampling_conflict":
        return runtime.video_processor.sample_frames(
            VideoMetadata(**case["metadata"]), num_frames=case["num_frames"], fps=case["fps"],
        )
    if case["kind"] == "truncation":
        original = next(c for c in inputs["normal_cases"] if c["id"] == case["base_case"])
        return run_processor(original,inputs,runtime,{"truncation":True,"max_length":case["max_length"]})
    raise ValueError("Unknown observation")


def reject(case, inputs):
    base = next(c for c in inputs["normal_cases"] if c["id"] == case["base_case"])
    data = envelope(base,inputs)
    parent = data
    for key in case["path"][:-1]:
        parent = parent[key]
    value = deepcopy(case["value"])
    if isinstance(value,dict) and value == {"$float":"nan"}:
        value = float("nan")
    parent[case["path"][-1]] = value
    validate_envelope(data,inputs["envelope_limits"])
    return {"unexpectedly_accepted":True}
