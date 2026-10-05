"""Record exact generation-tokenizer sources and completed bounded probe evidence."""
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
def read(p): return json.loads((ROOT/p).read_text(encoding="utf-8"))
def identity(p):
    raw=(ROOT/p).read_bytes()
    return {"path":p,"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
src=".venv-dense/Lib/site-packages/transformers/tokenization_utils_base.py"
dest=".references/application-rag-sources/tokenization_utils_base-4.57.3.py"
assert not (ROOT/dest).exists()
(ROOT/dest).write_bytes((ROOT/src).read_bytes())
inputs=read("research/reading/application-rag-tokenizer-inputs.json")
probe=read("research/results/application-rag-tokenizer-v1.json")
validation=read("research/application-rag-tokenizer-validation.json")
assert validation["probe"]==identity("research/results/application-rag-tokenizer-v1.json")
sources=[]
for row in inputs["model_files"]:
    assert identity(row["path"])==row
    name=Path(row["path"]).name
    sources.append({**row,"url":f'https://huggingface.co/{inputs["model"]["id"]}/blob/{inputs["model"]["revision"]}/{name}',
     "status":"metadata_and_bounded_execution" if name=="tokenizer.json" else "full_config_text_reread",
     "scope":"Only NFC normalizer metadata inspected; fast tokenizer/decoder executed on nine frozen inputs. Not a vocabulary/merges full-text audit."
             if name=="tokenizer.json" else "Whole JSON read; tokenizer_config includes all added-token rows and complete Jinja.",
     "evidence":["5ebc05","57c544","5a9231","762ace","dd192e"]})
sources.append({**identity(dest),"source_origin":src,
 "url":"https://github.com/huggingface/transformers/blob/v4.57.3/src/transformers/tokenization_utils_base.py",
 "status":"bounded_source_read","line_ranges":[[1642,1693]],"evidence":["dd192e"],
 "observation":"apply_chat_template renders and then invokes encoding with add_special_tokens=False; no whole-module read claim."})
result={"date":"2026-10-06","status":"bounded_generation_template_tokenizer_probe_verified",
 "model":inputs["model"],"runtime":probe["runtime"],"sources":sources,
 "freeze":identity("research/application-rag-tokenizer-freeze.json"),
 "probe":identity("research/results/application-rag-tokenizer-v1.json"),
 "validation":identity("research/application-rag-tokenizer-validation.json"),
 "notes":identity("research/reading/application-rag-tokenizer-notes.md"),
 "reading_scope":"Config/Jinja complete, tokenizer normalizer metadata and explicit library range only.",
 "tokenizer_executed":True,"model_weights_present":False,"model_execution":False,
 "observed":{"case_count":9,"token_offsets":6702,"main_prompt_tokens":360,
             "main_content_token_sum":343,"non_identity_decodes":1,"normalizer":"NFC",
             "literal_im_start_in_user_content":True},
 "implementation_inputs":identity("research/application-rag-fixtures-freeze-v1.json"),
 "remaining":["Lab91 implementation and bounded execution","1509 remaining sections and full review",
              "independent/final/full-book/public acceptance"]}
with (ROOT/"research/manifests/application-rag-runtime.json").open("x",encoding="utf-8",newline="\n") as f:
    json.dump(result,f,ensure_ascii=False,indent=2); f.write("\n")
print(json.dumps({"status":result["status"],"source_records":len(sources),"actual_cases":9,
                  "model_execution":False},ensure_ascii=False))
