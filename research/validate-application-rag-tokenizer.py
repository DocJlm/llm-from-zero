"""Inspect stored token IDs and offsets; only decode existing IDs, no re-encoding."""
import difflib
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import unicodedata
from tokenizers import Tokenizer

ROOT=Path(__file__).resolve().parents[1]
def sha(raw): return hashlib.sha256(raw).hexdigest()
def read(path): return json.loads((ROOT/path).read_text(encoding="utf-8"))
path="research/results/application-rag-tokenizer-v1.json"
probe=read(path)
inputs=read(probe["input"]["path"])
assert sha((ROOT/probe["input"]["path"]).read_bytes())==probe["input"]["sha256"]
assert sha((ROOT/"research/probe-application-rag-tokenizer.py").read_bytes())==probe["script_sha256"]
for binding in probe["model_files"]:
    raw=(ROOT/binding["path"]).read_bytes()
    assert len(raw)==binding["bytes"] and sha(raw)==binding["sha256"]
assert version("tokenizers")==probe["runtime"]["tokenizers"]
file=ROOT/probe["model"]["directory"]/"tokenizer.json"
spec=json.loads(file.read_text(encoding="utf-8"))
assert spec["normalizer"]=={"type":"NFC"}
tokenizer=Tokenizer.from_file(str(file))
rows=[]
offset_count=0
for frozen,saved in zip(inputs["cases"],probe["cases"],strict=True):
    assert frozen["id"]==saved["id"] and frozen["messages"]==saved["messages"]
    assert saved["template_arguments"]=={k:frozen[k] for k in ("add_generation_prompt","enable_thinking")}
    ids=saved["input_ids"]; text=saved["rendered"]
    assert len(ids)==saved["input_tokens"]==len(saved["native_offsets"])==len(saved["attention_mask"])
    assert all(type(i) is int and i>=0 for i in ids) and all(v==1 for v in saved["attention_mask"])
    assert len(text)==saved["rendered_codepoints"] and len(text.encode("utf-8"))==saved["rendered_utf8_bytes"]
    assert sha(text.encode("utf-8"))==saved["rendered_utf8_sha256"]
    assert saved["within_input_budget"]==(len(ids)<=1536)
    assert saved["difference_from_content_sum"]==len(ids)-sum(saved["message_content_token_counts"])
    for a,b in saved["native_offsets"]:
        assert 0<=a<=b<=len(text)
        offset_count+=1
    for token in saved["added_tokens"]:
        assert ids[token["position"]]==token["id"]
        a,b=token["native_offset"]
        assert text[a:b]==token["raw_at_offset"]
    decoded=tokenizer.decode(ids,skip_special_tokens=False)
    assert (decoded==text)==saved["decode_reproduces_rendered"]
    assert decoded==unicodedata.normalize("NFC",text)
    rows.append({"id":saved["id"],"input_tokens":len(ids),"decode_raw_equal":decoded==text,
                 "decode_NFC_equal":True,"user_added_tokens":[r for r in saved["added_tokens"] if "user_content" in r["segments"]]})
    if decoded!=text:
        diagnostic={"id":saved["id"],"rendered":text,"decoded_from_saved_ids":decoded,
                    "changed_spans":[{"tag":tag,"raw_codepoints":[a,b],"decoded_codepoints":[c,d],
                                     "raw":text[a:b],"decoded":decoded[c:d]}
                                    for tag,a,b,c,d in difflib.SequenceMatcher(a=text,b=decoded).get_opcodes() if tag!="equal"],
                    "scope":"Decode of saved token IDs only; native NFC explains difference. No repeated template encoding or generation."}
assert sum(not r["decode_raw_equal"] for r in rows)==1
result={"date":"2026-10-06","status":"saved_template_ids_offsets_and_NFC_decode_checked",
 "probe":{"path":path,"bytes":(ROOT/path).stat().st_size,"sha256":sha((ROOT/path).read_bytes())},
 "cases":rows,"token_offsets_checked":offset_count,"unicode_diagnostic":diagnostic,
 "scope":"No re-encoding or model execution; tokenizers decoder run on saved IDs, input/source identities and native offset bounds checked.",
 "remaining":"Native offsets are not complete semantic citation provenance; source text and explicit quotation matching remain authoritative."}
out=ROOT/"research/application-rag-tokenizer-validation.json"
with out.open("x",encoding="utf-8",newline="\n") as f:
    json.dump(result,f,ensure_ascii=False,indent=2); f.write("\n")
print(json.dumps({"status":result["status"],"cases":len(rows),"token_offsets_checked":offset_count,
                  "normalizer":spec["normalizer"],"unicode_changes":diagnostic["changed_spans"]},ensure_ascii=False,indent=2))
