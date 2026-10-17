"""First-run C2 evidence runner. Expected data are read only by this independent verifier."""
from pathlib import Path
from datetime import datetime, timezone
from contextlib import redirect_stdout, redirect_stderr
from collections.abc import Mapping
from types import SimpleNamespace
import argparse
import dataclasses
import hashlib
import importlib.metadata
import io
import json
import logging
import math
import os
import shutil
import sys
import time
import traceback
import uuid
import warnings

ROOT = Path(__file__).resolve().parents[2]
LAB = Path(__file__).resolve().parent
FREEZE = ROOT / "research/video-qwen3vl-c2-freeze-acceptance-v1.json"
FREEZE_SHA = "9398460841e45c3741a2d6c83e1840262bb7d2c2b7f2b036a1f30ba4ab51283c"
EXTRA = ROOT / "research/manifests/multimodal-video-qwen3vl-c2-runtime-source-v1.json"
EXTRA_SHA = "6861009e5aa196676c5b3827adbd64b03c217bc6f51f1560e0dbecbe9a361edf"
sys.dont_write_bytecode = True


def identity(path):
    data = path.read_bytes()
    return {"path": path.relative_to(ROOT).as_posix(), "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest()}


def save(path, value):
    # Never repeatedly truncate a large live result file. A failed publication leaves its temp bytes.
    temporary=path.with_name(path.name+".writing-"+uuid.uuid4().hex)
    with temporary.open("xb") as stream:
        stream.write((json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+"\n").encode("utf-8"))
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temporary,path)


def verify(item):
    actual = identity(ROOT / item["path"])
    if actual["bytes"] != item["bytes"] or actual["sha256"] != item["sha256"]:
        raise ValueError("Source identity changed: "+item["path"])


def compare(actual, expected, atol=0.0, rtol=0.0):
    errors = []
    mismatch_count = 0
    leaves = 0
    max_abs = 0.0
    def bad(path, reason):
        nonlocal mismatch_count
        mismatch_count += 1
        if len(errors) < 6:
            errors.append({"path": path, "reason": reason})
    def visit(a,e,path):
        nonlocal leaves,max_abs
        if isinstance(e,dict):
            if not isinstance(a,dict) or set(a) != set(e):
                bad(path,"dictionary keys/types differ")
                return
            for k in e:
                visit(a[k],e[k],path+"."+str(k))
        elif isinstance(e,list):
            if not isinstance(a,list) or len(a) != len(e):
                bad(path,"list length/types differ")
                return
            for i,(x,y) in enumerate(zip(a,e)):
                visit(x,y,path+"["+str(i)+"]")
        elif isinstance(e,(int,float)) and not isinstance(e,bool):
            leaves += 1
            if not isinstance(a,(int,float)) or isinstance(a,bool) or not math.isfinite(a):
                bad(path,"not a finite numeric value")
                return
            delta=abs(a-e); max_abs=max(max_abs,delta)
            if delta > atol+rtol*abs(e):
                bad(path,f"actual {a!r}, expected {e!r}")
        else:
            leaves += 1
            if type(a) is not type(e) or a != e:
                bad(path,f"actual {a!r}, expected {e!r}")
    visit(actual,expected,"$")
    return {"passed":mismatch_count==0,"leaves_compared":leaves,"mismatch_count":mismatch_count,
            "max_absolute_error":max_abs,"atol":atol,"rtol":rtol,"first_errors":errors}


def evaluate(case, actual, expected, inputs, all_expected, logs):
    checks=[]
    def match(name,a,e,tol=None):
        checks.append({"name":name,**compare(a,e,**(tol or {}))})
    def pixels(references, normalize=False):
        refs=[all_expected["packing_references"][name] for name in references]
        values=[row for ref in refs for row in ref["packed_values"]]
        match("every_packed_scalar",actual.get("pixel_values_videos"),values,
              all_expected["comparison"]["normalized_float32"] if normalize else None)
        match("all_video_grids",actual.get("video_grid_thw"),[r["video_grid_thw"] for r in refs])
        shape=actual.get("tensor_shape",actual.get("tensor_shapes",{}).get("pixel_values_videos"))
        match("packed_shape",shape,[len(values),1536])
        dtype=actual.get("tensor_dtype",actual.get("tensor_dtypes",{}).get("pixel_values_videos"))
        device=actual.get("tensor_device",actual.get("tensor_devices",{}).get("pixel_values_videos"))
        match("pixel_dtype",dtype,"torch.float32")
        match("pixel_device",device,"cpu")
    kind=case["kind"]
    if kind=="video_pack":
        pixels(expected["reference_packs"],case.get("normalize_rgb",False))
        metadata=actual.get("video_metadata",[])
        registry={v["id"]:v for v in inputs["videos"]}
        match("metadata_count",len(metadata),len(case["videos"]))
        for i,name in enumerate(case["videos"]):
            meta=metadata[i] if i<len(metadata) else {}
            desired=registry[name]["metadata"]
            match(f"metadata_{i}_indices",meta.get("frames_indices"),
                  expected.get("sampled_indices",desired["frames_indices"]))
            match(f"metadata_{i}_fps",meta.get("fps"),desired["fps"])
            match(f"metadata_{i}_total_source_frames",meta.get("total_num_frames"),desired["total_num_frames"])
    elif kind=="processor":
        pixels(expected["reference_packs"])
        match("raw_chat_templates",actual.get("raw_templates"),[r["raw_template"] for r in expected["rows"]])
        match("all_input_ids",actual.get("input_ids"),[r["input_ids"] for r in expected["rows"]])
        match("all_attention_masks",actual.get("attention_mask"),[r["attention_mask"] for r in expected["rows"]])
        match("decoded_active_text",actual.get("decoded_active"),[r["expanded_text"] for r in expected["rows"]])
        match("metadata_indices",[m.get("frames_indices") for m in actual.get("video_metadata",[])],
              expected["metadata_indices"])
        if "metadata_fps" in expected:
            match("metadata_fps",[m.get("fps") for m in actual.get("video_metadata",[])],expected["metadata_fps"])
        if "unformatted_times" in expected:
            times=actual.get("group_times_from_returned_metadata")
            match("unformatted_times",times,[expected["unformatted_times"]],all_expected["comparison"]["timestamp"])
        if "warning_contains" in expected:
            text="\n".join(logs)
            match("declared_fallback_warning",all(x in text for x in expected["warning_contains"]),True)
        for i,row in enumerate(expected["rows"]):
            ids=actual.get("input_ids",[])[i] if i<len(actual.get("input_ids",[])) else []
            match(f"row_{i}_video_token_count",ids.count(151656),row["video_token_count"])
            for j,span in enumerate(row["visual_spans"]):
                match(f"row_{i}_visual_span_{j}",ids[span["start"]:span["end"]],
                      [151656]*(span["end"]-span["start"]))
    elif kind=="text_only":
        match("input_ids",actual.get("input_ids"),expected["input_ids"])
        match("attention_mask",actual.get("attention_mask"),expected["attention_mask"])
        match("video_fields_absent",not any(k in actual for k in ["pixel_values_videos","video_grid_thw"]),True)
    elif kind=="timestamp_helper":
        for form in case["forms"]:
            match(form+"_before",actual[form]["before"],case["indices"])
            match(form+"_after",actual[form]["after"],expected[form+"_after"])
            match(form+"_timestamps",actual[form]["timestamps"],expected["timestamps"],all_expected["comparison"]["timestamp"])
    elif kind=="rope_positions":
        match("all_position_ids",actual.get("position_ids"),expected["position_ids"])
        match("all_rope_deltas",actual.get("rope_deltas"),expected["rope_deltas"])
    elif kind=="rope_padding":
        for side in case["sides"]:
            match(side+"_positions",actual[side]["position_ids"],expected[side]["position_ids"])
            match(side+"_deltas",actual[side]["rope_deltas"],expected[side]["rope_deltas"])
    elif kind=="interleaved_frequency_tags":
        original=[[[[10000*a+100*s+i for i in range(64)] for s in range(2)]] for a in range(3)]
        after=[expected["output"],original[1],original[2]]
        match("all_original_tags",actual.get("before"),original)
        match("all_interleaved_output",actual.get("output"),expected["output"])
        match("all_mutated_tags",actual.get("after"),after)
        match("T_plane_mutation",actual.get("input_temporal_plane_mutated"),True)
        match("other_planes_invariant",actual.get("other_planes_unchanged"),True)
    elif kind=="vision_attention":
        for key in ["grouped","perturbed","merged_control"]:
            match(key,actual.get(key),expected[key],all_expected["comparison"]["attention"])
        match("first_group_invariance",actual.get("first_group_unchanged_by_second_group_perturbation"),True)
        names={"qkv.weight":"qkv_weight","qkv.bias":"qkv_bias","proj.weight":"output_weight","proj.bias":"output_bias"}
        match("all_assigned_parameters",actual.get("parameters"),{key:case[value] for key,value in names.items()})
        match("component_scope",actual.get("component"),{"hidden_size":4,"num_heads":1,"dtype":"torch.float64",
              "device":"cpu","implementation":"eager","trained_weights":False})
    elif kind=="deepstack_add":
        for key in ["hidden_before","hidden_after","return_is_input_tensor"]:
            match(key,actual.get(key),expected[key])
    else:
        raise ValueError("No independent evaluator for "+kind)
    return checks


def run(output):
    # Offline flags are in effect before importing libraries or creating the tokenizer.
    os.environ["HF_HUB_OFFLINE"]="1"
    os.environ["TRANSFORMERS_OFFLINE"]="1"
    os.environ["TOKENIZERS_PARALLELISM"]="false"
    report={"scope":"C2 finite CPU input/component contracts; not full 2B execution, semantic video accuracy or training",
            "started_at":datetime.now(timezone.utc).isoformat(),"passed":False,"fatal":None,
            "upstream_execution_started":False,"cases":[]}
    results={}
    save(output/"report.json",report)
    try:
        if hashlib.sha256(FREEZE.read_bytes()).hexdigest()!=FREEZE_SHA:
            raise ValueError("Frozen receipt identity changed")
        frozen=json.loads(FREEZE.read_text(encoding="utf-8"))
        extra=json.loads(EXTRA.read_text(encoding="utf-8"))
        if extra["sha256"]!=EXTRA_SHA:
            raise ValueError("Additional tensor-conversion source identity changed")
        for item in frozen["frozen_C2_files"]+frozen["runtime_sources"]+frozen["model"]["runtime_small_files"]+[extra]:
            verify(item)
        if importlib.metadata.version("transformers")!="4.57.3":
            raise ValueError("This C2 version requires the frozen Transformers4.57.3")
        dist=importlib.metadata.distribution("transformers")
        for item in frozen["runtime_sources"]+[extra]:
            if Path(dist.locate_file(item["installed_distribution_relative"])).read_bytes()!=(ROOT/item["path"]).read_bytes():
                raise ValueError("Installed source differs: "+item["installed_distribution_relative"])
        for item in frozen["frozen_C2_files"]:
            shutil.copyfile(ROOT/item["path"],output/Path(item["path"]).name)
        for name in ["qwen3vl_c2.py","qwen3vl_c2_probe.py"]:
            shutil.copyfile(LAB/name,output/name)
        shutil.copyfile(FREEZE,output/"freeze-receipt.json")
        save(output/"sources.json",{"frozen_sources":frozen["runtime_sources"],"additional_source":extra,
                                   "model_small_files":frozen["model"]["runtime_small_files"]})
        inputs=json.loads((LAB/"qwen3vl-c2-inputs-v1.json").read_text(encoding="utf-8"))
        expected=json.loads((LAB/"qwen3vl-c2-expected-v1.json").read_text(encoding="utf-8"))
        target_inputs={k:inputs[k] for k in ["videos","normal_cases","envelope_limits"]}
        groups=[("normal",inputs["normal_cases"]),("upstream_observation",inputs["upstream_observations"]),
                ("project_rejection",inputs["project_rejections"])]
        report["cases"]=[{"id":case["id"],"category":category,"status":"not_run"} for category,cases in groups for case in cases]
        save(output/"report.json",report)
        import numpy as np
        import torch
        from transformers import AutoTokenizer
        from transformers.models.qwen3_vl.configuration_qwen3_vl import Qwen3VLConfig
        from transformers.models.qwen3_vl.processing_qwen3_vl import Qwen3VLProcessor
        from transformers.models.qwen3_vl.video_processing_qwen3_vl import Qwen3VLVideoProcessor
        from transformers.models.qwen2_vl.image_processing_qwen2_vl_fast import Qwen2VLImageProcessorFast
        import qwen3vl_c2 as core
        torch.set_num_threads(1)
        model_dir=ROOT/".references/multimodal-video/qwen3vl-contract-v1/model"
        load=lambda name:json.loads((model_dir/name).read_text(encoding="utf-8"))
        image_processor=Qwen2VLImageProcessorFast(**load("preprocessor_config.json"))
        video_processor=Qwen3VLVideoProcessor(**load("video_preprocessor_config.json"))
        tokenizer=AutoTokenizer.from_pretrained(str(model_dir),use_fast=True,local_files_only=True,trust_remote_code=False)
        if tokenizer.__class__.__name__!="Qwen2TokenizerFast":
            raise ValueError("Unexpected tokenizer class: "+tokenizer.__class__.__name__)
        processor=Qwen3VLProcessor(image_processor=image_processor,video_processor=video_processor,
                                  tokenizer=tokenizer,chat_template=load("chat_template.json")["chat_template"])
        runtime=SimpleNamespace(processor=processor,video_processor=video_processor,config=Qwen3VLConfig(**load("config.json")))
        versions={name:importlib.metadata.version(name) for name in ["transformers","torch","torchvision","numpy","tokenizers"]}
        report["runtime"]={"versions":versions,"torch_threads":torch.get_num_threads(),"device":"cpu",
                           "torch_module_version":torch.__version__,
                           "model_weights_loaded":False,"full_model_constructed":False}
        def serial(value):
            if isinstance(value,torch.Tensor):
                return value.detach().cpu().tolist()
            if isinstance(value,np.ndarray):
                return value.tolist()
            if isinstance(value,np.generic):
                return serial(value.item())
            if isinstance(value,Mapping):
                return {str(k):serial(v) for k,v in value.items()}
            if isinstance(value,(list,tuple)):
                return [serial(v) for v in value]
            if dataclasses.is_dataclass(value):
                return serial(dataclasses.asdict(value))
            if isinstance(value,float) and not math.isfinite(value):
                return {"nonfinite":repr(value)}
            if value is None or isinstance(value,(str,int,float,bool)):
                return value
            return {"type":type(value).__name__,"repr":repr(value)}
        save(output/"runtime.json",{"versions":versions,"threads":torch.get_num_threads(),"model_config":load("config.json"),
            "effective_video":{"class":type(video_processor).__name__,
                              **{k:serial(getattr(video_processor,k)) for k in ["patch_size","temporal_patch_size","merge_size","fps",
                                  "min_frames","max_frames","size","image_mean","image_std"]}},
            "image_processor_class":type(image_processor).__name__,"tokenizer_class":type(tokenizer).__name__,
            "tokenizer_special_tokens":tokenizer.special_tokens_map,
            "metadata_handling":"Native processor return_tensors=None; pop metadata; native BatchFeature.convert_to_tensors(pt)."})
        record_by_id={r["id"]:r for r in report["cases"]}
        (output/"cases").mkdir()
        report["upstream_execution_started"]=True
        for category,cases in groups:
            for case in cases:
                item=record_by_id[case["id"]]
                before=time.perf_counter()
                stdout,stderr=io.StringIO(),io.StringIO()
                logs=[]
                class Collector(logging.Handler):
                    def emit(self,record):
                        logs.append(self.format(record))
                handler=Collector()
                handler.setFormatter(logging.Formatter("%(levelname)s: %(message)s"))
                logger=logging.getLogger("transformers");logger.addHandler(handler)
                target_case={k:v for k,v in case.items() if k not in ["expected_exception","message_contains","expected_error_code"]}
                actual=None;exception=None;caught=[]
                try:
                    with redirect_stdout(stdout),redirect_stderr(stderr),warnings.catch_warnings(record=True) as caught:
                        warnings.simplefilter("always")
                        if category=="normal":
                            actual=serial(core.execute(target_case,target_inputs,runtime))
                        elif category=="upstream_observation":
                            actual=serial(core.observe(target_case,target_inputs,runtime))
                        else:
                            actual=serial(core.reject(target_case,target_inputs))
                except Exception as exc:
                    exception={"type":type(exc).__name__,"module":type(exc).__module__,"message":str(exc),
                               "error_code":getattr(exc,"error_code",None),"traceback":traceback.format_exc()}
                finally:
                    logs.extend(str(w.message) for w in caught)
                    logger.removeHandler(handler)
                checks=[]
                if category=="normal":
                    if exception is not None:
                        checks=[{"name":"normal_execution","passed":False,"exception_type":exception["type"]}]
                    else:
                        try:
                            checks=evaluate(case,actual,expected["expectations"][case["id"]],inputs,expected,logs)
                        except Exception as exc:
                            checks=[{"name":"independent_verifier","passed":False,"error":repr(exc),"traceback":traceback.format_exc()}]
                elif category=="upstream_observation":
                    want=next(x for x in expected["upstream_observations"] if x["id"]==case["id"])
                    checks=[{"name":"exact_exception_type","passed":exception is not None and exception["type"]==want["expected_exception"]},
                            {"name":"all_message_fragments","passed":exception is not None and all(x in exception["message"] for x in want["message_contains"])}]
                else:
                    want=expected["project_rejections"][case["id"]]
                    checks=[{"name":"project_exception_type","passed":exception is not None and exception["type"]==want["exception"]
                              and exception["module"]=="qwen3vl_c2"},
                            {"name":"exact_error_code","passed":exception is not None and exception["error_code"]==want["error_code"]}]
                passed=bool(checks) and all(c["passed"] for c in checks)
                item.update(status="computed_pending_save",checks=checks,elapsed_seconds=time.perf_counter()-before)
                results[case["id"]]={"category":category,"input_case":case,"actual":actual,"exception":exception,
                                      "stdout":stdout.getvalue(),"stderr":stderr.getvalue(),"logs":logs,
                                      "checks":checks,"passed":passed}
                case_path=output/"cases"/(case["id"]+".json")
                save(case_path,results[case["id"]])
                item.update(status="passed" if passed else "failed",artifact=identity(case_path))
                save(output/"report.json",report)
        save(output/"results.json",results)
        report["counts"]={category:{"total":len(cases),"passed":sum(record_by_id[c["id"]]["status"]=="passed" for c in cases)}
                          for category,cases in groups}
        report["passed"]=all(r["status"]=="passed" for r in report["cases"])
    except Exception as exc:
        report["fatal"]={"type":type(exc).__name__,"message":str(exc),"traceback":traceback.format_exc()}
    finally:
        report["completed_at"]=datetime.now(timezone.utc).isoformat()
        report["saved_artifacts_excluding_report_and_parent_command"]=[
            identity(p) for p in sorted(output.rglob("*")) if p.is_file() and p.name!="report.json"]
        save(output/"report.json",report)
    print(json.dumps({"passed":report["passed"],"counts":report.get("counts"),"fatal":report["fatal"]},ensure_ascii=False))
    return 0 if report["passed"] else 1


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",required=True)
    args=parser.parse_args()
    if not __debug__:
        parser.error("python -O is not supported")
    path=Path(args.output)
    output=(ROOT/path).resolve() if not path.is_absolute() else path.resolve()
    results=(LAB/"results").resolve()
    if output==results or not output.is_relative_to(results):
        parser.error("Output must be strictly inside this Lab results directory")
    if output.exists():
        parser.error("Output already exists; preserve the first result")
    output.mkdir(parents=True)
    return run(output)


if __name__=="__main__":raise SystemExit(main())
