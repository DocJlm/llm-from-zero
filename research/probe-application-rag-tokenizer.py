"""Run only the precommitted Qwen chat-template/tokenizer probes, with full inputs."""
from datetime import datetime, timezone
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
def sha(raw): return hashlib.sha256(raw).hexdigest()
def read(p): return json.loads((ROOT/p).read_text(encoding="utf-8"))
freeze=read("research/application-rag-tokenizer-freeze.json")
inputs=read(freeze["input"]["path"])
assert sha((ROOT/freeze["input"]["path"]).read_bytes())==freeze["input"]["sha256"]
for row in inputs["model_files"]+[inputs["saved_source"]]:
    raw=(ROOT/row["path"]).read_bytes()
    assert len(raw)==row["bytes"] and sha(raw)==row["sha256"],row["path"]
runtime={key:version(key) for key in inputs["runtime"]}
assert runtime==inputs["runtime"],runtime
from transformers import AutoTokenizer

started=datetime.now(timezone.utc).isoformat()
then=time.monotonic()
tokenizer=AutoTokenizer.from_pretrained(str(ROOT/inputs["model"]["directory"]),
                                       local_files_only=True,trust_remote_code=False,use_fast=True)
assert tokenizer.is_fast and type(tokenizer).__name__=="Qwen2TokenizerFast"
assert sha(tokenizer.chat_template.encode("utf-8"))==inputs["template_utf8_sha256"]
added=set(tokenizer.get_added_vocab().values())
rows=[]
for case in inputs["cases"]:
    messages=case["messages"]
    assert [m["role"] for m in messages]==["system","user"]
    kwargs={"add_generation_prompt":case["add_generation_prompt"],"enable_thinking":case["enable_thinking"]}
    rendered=tokenizer.apply_chat_template(messages,tokenize=False,**kwargs)
    direct=tokenizer.apply_chat_template(messages,tokenize=True,truncation=False,padding=False,**kwargs)
    encoded=tokenizer(rendered,add_special_tokens=False,truncation=False,padding=False,
                      return_attention_mask=True,return_offsets_mapping=True)
    assert direct==encoded["input_ids"]
    assert len(encoded["attention_mask"])==len(direct) and all(encoded["attention_mask"])
    segments=[("template","<|im_start|>system\n"),("system_content",messages[0]["content"]),
              ("template","<|im_end|>\n<|im_start|>user\n"),("user_content",messages[1]["content"]),
              ("template","<|im_end|>\n")]
    suffix=""
    if case["add_generation_prompt"]:
        suffix="<|im_start|>assistant\n"
        if not case["enable_thinking"]: suffix+="<think>\n\n</think>\n\n"
        segments.append(("generation_prefix",suffix))
    assert rendered=="".join(text for _,text in segments)
    cursor=0
    spans=[]
    for kind,text in segments:
        spans.append({"kind":kind,"codepoints":[cursor,cursor+len(text)]})
        cursor+=len(text)
    observed_added=[]
    for index,(id,offset) in enumerate(zip(direct,encoded["offset_mapping"])):
        if id not in added: continue
        a,b=offset
        observed_added.append({"position":index,"id":id,"token":tokenizer.convert_ids_to_tokens(id),
            "native_offset":[a,b],"raw_at_offset":rendered[a:b],
            "segments":[s["kind"] for s in spans if a<s["codepoints"][1] and b>s["codepoints"][0]],
            "listed_special":id in tokenizer.all_special_ids})
    content_counts=[len(tokenizer(m["content"],add_special_tokens=False)["input_ids"]) for m in messages]
    row={"id":case["id"],"scope":case["scope"],"messages":messages,
         "template_arguments":kwargs,"rendered":rendered,"rendered_utf8_sha256":sha(rendered.encode("utf-8")),
         "message_content_codepoints":[len(m["content"]) for m in messages],
         "rendered_codepoints":len(rendered),"rendered_utf8_bytes":len(rendered.encode("utf-8")),
         "input_ids":direct,"native_offsets":encoded["offset_mapping"],"attention_mask":encoded["attention_mask"],
         "input_tokens":len(direct),"within_input_budget":len(direct)<=inputs["budget"]["input_token_limit"],
         "message_content_token_counts":content_counts,"content_count_sum":sum(content_counts),
         "difference_from_content_sum":len(direct)-sum(content_counts),
         "generation_suffix":suffix,"segments":spans,"added_tokens":observed_added,
         "render_then_encode_ids_equal":True,
         "decode_reproduces_rendered":tokenizer.decode(direct,skip_special_tokens=False,
                 clean_up_tokenization_spaces=False)==rendered}
    rows.append(row)
byid={r["id"]:r for r in rows}
assert byid["Q01-main"]["messages"]==byid["Q01-thinking-template"]["messages"]==byid["Q01-no-generation-prefix"]["messages"]
assert json.loads(byid["Q01-main"]["messages"][1]["content"])==json.loads(byid["Q01-compact-json"]["messages"][1]["content"])
assert byid["literal-delimiters"]["added_tokens"]
result={"started_utc":started,"finished_utc":datetime.now(timezone.utc).isoformat(),
        "elapsed_seconds":time.monotonic()-then,"python":sys.version,"runtime":runtime,
        "tokenizer_class":type(tokenizer).__name__,"input":freeze["input"],
        "script_sha256":sha(Path(__file__).read_bytes()),"model":inputs["model"],
        "model_files":inputs["model_files"],"budget":inputs["budget"],"cases":rows,
        "scope":"Actual template/tokenizer only. Full rendered strings and IDs retained; no weights, generation, service, or quality claim.",
        "model_execution":False,"tokenizer_execution":True}
target=ROOT/"research/results/application-rag-tokenizer-v1.json"
with target.open("x",encoding="utf-8",newline="\n") as f:
    json.dump(result,f,ensure_ascii=False,indent=2); f.write("\n")
print(json.dumps({"elapsed_seconds":result["elapsed_seconds"],
 "cases":[{k:r[k] for k in ("id","input_tokens","content_count_sum","difference_from_content_sum",
                          "within_input_budget","decode_reproduces_rendered")} for r in rows],
 "result":{"path":target.relative_to(ROOT).as_posix(),"bytes":target.stat().st_size,"sha256":sha(target.read_bytes())}},
 ensure_ascii=False,indent=2))
