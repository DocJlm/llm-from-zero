"""Local tokenizer/template and meta-shape checks; never loads a weight file."""
import argparse
import hashlib
import inspect
import json
from pathlib import Path
import platform

import jinja2
import tokenizers
import torch
import transformers
from transformers import AutoConfig, AutoTokenizer
from transformers.models.qwen3 import modeling_qwen3 as dense
from transformers.models.qwen3_moe import modeling_qwen3_moe as moe

ROOT=Path(__file__).resolve().parents[2]
MANIFEST=ROOT/"research/manifests/qwen3-initial-files.json"


def parameter_account(c):
    d,l,v,q,kv,h=(c[k] for k in ["hidden_size","num_hidden_layers","vocab_size",
                                  "num_attention_heads","num_key_value_heads","head_dim"])
    assert not c["attention_bias"] and c["hidden_act"]=="silu"
    embedding=v*d*(1 if c["tie_word_embeddings"] else 2)
    attention=2*d*h*(q+kv)
    norms=2*d+2*h  # two residual-stream norms and shared per-head Q/K RMSNorm weights.
    if c["model_type"]=="qwen3_moe":
        assert c["decoder_sparse_step"]==1 and c["mlp_only_layers"]==[]
        e,k,i=c["num_experts"],c["num_experts_per_tok"],c["moe_intermediate_size"]
        router=d*e
        ff_total=3*d*i*e
        ff_active=3*d*i*k
    else:
        i=c["intermediate_size"]
        e,k,router=0,0,0
        ff_total=ff_active=3*d*i
    per_layer=attention+norms+router+ff_total
    total=embedding+l*per_layer+d
    active=embedding+l*(attention+norms+router+ff_active)+d
    return {"hidden":d,"layers":l,"q_heads":q,"kv_heads":kv,"head_dim":h,
            "q_projection_width":q*h,"kv_projection_width":kv*h,
            "intermediate_dense_config":c["intermediate_size"],"actual_ff_intermediate":i,
            "experts":e,"selected_experts":k,"tied":c["tie_word_embeddings"],
            "embedding_and_head_parameters":embedding,"attention_per_layer":attention,
            "norms_per_layer":norms,"router_per_layer":router,"ff_total_per_layer":ff_total,
            "ff_selected_per_layer":ff_active,"parameters_per_layer":per_layer,
            "total_parameters":total,"non_embedding_parameters":total-embedding,
            "selected_path_count_with_full_embedding_tables":active,
            "bf16_weights_gib":total*2/(2**30),
            "ideal_packed_4bit_weights_gib_no_metadata":total/2/(2**30),
            "conditional_16byte_training_state_gib_no_activations":total*16/(2**30),
            "kv_bytes_per_token_bf16":2*l*kv*h*2,
            "kv_gib_b1_t32768_bf16":2*l*kv*h*2*32768/(2**30)}


def source_info(module):
    file=Path(inspect.getfile(module))
    return {"path":str(file),"sha256":hashlib.sha256(file.read_bytes()).hexdigest()}


def run():
    manifest=json.loads(MANIFEST.read_text(encoding="utf-8"))
    models=[]
    for row in manifest["models"]:
        for entry in row["files"]:
            assert hashlib.sha256((ROOT/entry["path"]).read_bytes()).hexdigest()==entry["sha256"]
        directory=(ROOT/row["files"][0]["path"]).parent
        c=json.loads((directory/"config.json").read_text())
        result=parameter_account(c)
        config=AutoConfig.from_pretrained(directory,local_files_only=True,trust_remote_code=False)
        cls=dense.Qwen3DecoderLayer if c["model_type"]=="qwen3" else moe.Qwen3MoeDecoderLayer
        with torch.device("meta"):
            layer=cls(config,0)
        meta_count=sum(p.numel() for p in layer.parameters())
        assert meta_count==result["parameters_per_layer"]
        result["meta_layer_parameters"]=meta_count
        result["meta_attention_weight_shapes"]={name:list(p.shape) for name,p in layer.self_attn.named_parameters()}
        result["model_pad_token_id"]=config.pad_token_id
        result["max_position_embeddings"]=c["max_position_embeddings"]
        result["rope_scaling"]=c["rope_scaling"]
        result["model"]=row["model"];result["commit"]=row["commit"]
        models.append(result)
    first=manifest["models"][0]
    directory=(ROOT/first["files"][0]["path"]).parent
    codec=AutoTokenizer.from_pretrained(directory,local_files_only=True,trust_remote_code=False,use_fast=True)
    config=AutoConfig.from_pretrained(directory,local_files_only=True,trust_remote_code=False)
    with torch.device("meta"):
        model=dense.Qwen3ForCausalLM(config)
    meta_total=sum(p.numel() for p in model.parameters())
    assert model.model.embed_tokens.weight is model.lm_head.weight
    assert meta_total==models[0]["total_parameters"]
    assert codec.vocab_size==151643 and len(codec)==151669
    assert sorted(codec.get_vocab().values())==list(range(151669))
    assert config.vocab_size-len(codec)==267
    samples={}
    for text in ["我在学 AI。","AI AI","é","e\u0301","ＡI","🙂","/think","/no_think",
                 "<think>","</think>","<|im_start|>user\n你好<|im_end|>\n"]:
        ids=codec.encode(text,add_special_tokens=False)
        samples[text]={"ids":ids,"tokens":codec.convert_ids_to_tokens(ids),"decoded":codec.decode(ids)}
    assert samples["é"]["ids"]==samples["e\u0301"]["ids"]
    assert samples["e\u0301"]["decoded"]=="é"
    assert samples["ＡI"]["decoded"]=="ＡI"
    assert codec.encode("<think>",add_special_tokens=False)==[151667]
    assert codec.encode("</think>",add_special_tokens=False)==[151668]
    assert codec.bos_token_id is None and codec.pad_token_id==151643 and codec.eos_token_id==151645
    assert codec.decode([151667,151668],skip_special_tokens=True)=="<think></think>"
    cases=[]
    def case(name,messages,**kwargs):
        args={"add_generation_prompt":True,**kwargs}
        rendered=codec.apply_chat_template(messages,tokenize=False,**args)
        ids=codec.apply_chat_template(messages,tokenize=True,**args)
        assert ids==codec.encode(rendered,add_special_tokens=False)
        cases.append({"name":name,"messages":messages,"kwargs":args,"rendered":rendered,"ids":ids})
        return rendered
    basic=[{"role":"user","content":"1+1 等于多少？"}]
    default=case("default",basic)
    assert default.endswith("<|im_start|>assistant\n") and "<think>" not in default
    assert case("explicit_true",basic,enable_thinking=True)==default
    false=case("hard_false",basic,enable_thinking=False)
    assert false==default+"<think>\n\n</think>\n\n"
    for switch in ["/think","/no_think"]:
        msgs=[{"role":"user","content":"1+1 等于多少？ "+switch}]
        rendered=case("soft_"+switch[1:],msgs,enable_thinking=True)
        assert switch in rendered and "<think>" not in rendered
        rendered=case("hard_false_with_"+switch[1:],msgs,enable_thinking=False)
        assert switch in rendered and rendered.endswith("<think>\n\n</think>\n\n")
    without=case("no_generation_prompt_false",basic,add_generation_prompt=False,enable_thinking=False)
    assert without==case("no_generation_prompt_true",basic,add_generation_prompt=False,enable_thinking=True)
    multi=[{"role":"system","content":"你是中文学习助手。"},
           {"role":"user","content":"第一题 /think"},
           {"role":"assistant","content":"<think>旧推理ONLY_OLD</think>第一题答案"},
           {"role":"user","content":"第二题 /no_think"}]
    old=case("old_reasoning_removed",multi,enable_thinking=True)
    assert "ONLY_OLD" not in old and "第一题答案" in old and "/think" in old and "/no_think" in old
    separate=[{"role":"user","content":"第一题"},
              {"role":"assistant","reasoning_content":"旧字段ONLY_FIELD","content":"答案"},
              {"role":"user","content":"继续"}]
    assert "ONLY_FIELD" not in case("old_reasoning_field_removed",separate)
    latest=[{"role":"user","content":"第一题"},
            {"role":"assistant","content":"<think>当前推理KEEP_CURRENT</think>当前答案"}]
    assert "KEEP_CURRENT" in case("latest_assistant_reasoning_preserved",latest,add_generation_prompt=False)
    tool_schema=[{"type":"function","function":{"name":"lookup","description":"查询练习编号",
                 "parameters":{"type":"object","properties":{"id":{"type":"integer"}},"required":["id"]}}}]
    tool_flow=[{"role":"user","content":"查询练习7"},
               {"role":"assistant","content":"","reasoning_content":"本轮工具思考KEEP_TOOL",
                "tool_calls":[{"type":"function","function":{"name":"lookup","arguments":{"id":7}}}]},
               {"role":"tool","content":"第一条工具结果"},
               {"role":"tool","content":"第二条工具结果"}]
    rendered=case("same_turn_tool_flow",tool_flow,tools=tool_schema)
    assert "KEEP_TOOL" in rendered and rendered.count("<tool_response>")==2
    assert "<|im_start|>user\n<tool_response>" in rendered and "<|im_start|>tool" not in rendered
    synthetic=[{"role":"user","content":"原问题"},
               {"role":"assistant","content":"<think>保留SYNTHETIC</think>先调用工具"},
               {"role":"user","content":"<tool_response>结果</tool_response>"}]
    assert "SYNTHETIC" in case("wrapped_tool_response_not_new_query",synthetic)
    return {"metadata":{"python":platform.python_version(),"torch":torch.__version__,
                        "transformers":transformers.__version__,"tokenizers":tokenizers.__version__,
                        "jinja2":jinja2.__version__,"probe_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                        "weight_files_loaded":False,"model_forward_or_generation_executed":False,
                        "parameter_check_device":"meta","dense_source":source_info(dense),"moe_source":source_info(moe)},
            "parameter_table":models,"tokenizer":{"class":type(codec).__name__,
                "base_vocab_size":codec.vocab_size,"length_including_added":len(codec),
                "config_weight_rows":config.vocab_size,"extra_weight_rows":267,
                "bos":codec.bos_token_id,"eos":codec.eos_token_id,"pad":codec.pad_token_id,
                "special_ids":codec.all_special_ids,"added_vocab":codec.get_added_vocab(),
                "invalid_row_token_examples":{str(i):codec.convert_ids_to_tokens(i) for i in [151669,151935]},
                "meta_full_06b_parameters":meta_total,"meta_tied":True,"encodings":samples},
            "template_cases":cases,
            "scope":"Actual tokenizer/template execution and meta shape construction only. No model weights, inference quality, or GPU memory measurement."}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path)
    args=parser.parse_args()
    if args.output is not None and args.output.exists():
        parser.error("output exists; choose a new file")
    result=run()
    if args.output:
        with args.output.open("x",encoding="utf-8") as handle:
            json.dump(result,handle,ensure_ascii=False,indent=2);handle.write("\n")
    print(json.dumps({"models":len(result["parameter_table"]),"template_cases":len(result["template_cases"]),
                      "tokenizer_vocab":result["tokenizer"]["length_including_added"],
                      "extra_weight_rows":267,"parameters_06b":result["tokenizer"]["meta_full_06b_parameters"],
                      "weights_loaded":False},ensure_ascii=False))
