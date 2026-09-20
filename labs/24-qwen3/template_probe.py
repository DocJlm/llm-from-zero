"""Optional exact local-tokenizer prompt rendering. No network or model generation."""
import argparse
import hashlib
import json
from pathlib import Path

EXPECTED={"tokenizer.json":"aeb13307a71acd8fe81861d94ad54ab689df773318809eed3cbe794b4492dae4",
          "tokenizer_config.json":"d5d09f07b48c3086c508b30d1c9114bd1189145b74e982a265350c923acd8101"}


def run(directory):
    for name,sha in EXPECTED.items():
        path=directory/name
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest()!=sha:
            raise ValueError("missing or different fixed tokenizer file: "+name)
    import transformers
    import tokenizers
    import jinja2
    from transformers import AutoTokenizer
    codec=AutoTokenizer.from_pretrained(directory,local_files_only=True,trust_remote_code=False,use_fast=True)
    messages=[{"role":"user","content":"请解释token。"}]
    result={}
    for name,kwargs in [("default",{}),("hard_false",{"enable_thinking":False})]:
        result[name]=codec.apply_chat_template(messages,tokenize=False,add_generation_prompt=True,**kwargs)
    soft=[{"role":"user","content":"请解释token。 /no_think"}]
    result["soft_no_think"]=codec.apply_chat_template(soft,tokenize=False,add_generation_prompt=True,enable_thinking=True)
    history=[{"role":"user","content":"第一题"},
             {"role":"assistant","content":"<think>OLD_ONLY</think>答案"},
             {"role":"user","content":"继续"}]
    result["old_history"]=codec.apply_chat_template(history,tokenize=False,add_generation_prompt=True)
    assert result["hard_false"]==result["default"]+"<think>\n\n</think>\n\n"
    assert "/no_think" in result["soft_no_think"] and "<think>" not in result["soft_no_think"]
    assert "OLD_ONLY" not in result["old_history"] and "答案" in result["old_history"]
    return {"versions":{"transformers":transformers.__version__,"tokenizers":tokenizers.__version__,"jinja2":jinja2.__version__},
            "source_sha256":EXPECTED,"cases":result,"vocab":{"base":codec.vocab_size,"total":len(codec)},
            "input_messages":{"basic":messages,"soft":soft,"history":history},
            "program_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            "scope":"real local tokenizer serialization; no weights, inference, API or thinking-compliance test"}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tokenizer-dir",type=Path,required=True)
    parser.add_argument("--output",type=Path)
    args=parser.parse_args()
    if args.output is not None and args.output.exists():parser.error("output already exists")
    report=run(args.tokenizer_dir)
    rendered=json.dumps(report,ensure_ascii=False,indent=2)+"\n"
    if args.output is not None:
        with args.output.open("x",encoding="utf-8") as handle:handle.write(rendered)
    print(rendered,end="")
