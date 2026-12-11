from pathlib import Path
from hashlib import sha256
import json
from tokenizers import Tokenizer
from transformers import AutoProcessor

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LOCAL = ROOT/".references/part16-instruction/smolvlm"


def compare():
    data = json.loads((HERE/"smolvlm-cross-20261211.json").read_bytes())
    manifest = (ROOT/"research/manifests/part16-smolvlm-256m-instruct.json").read_bytes()
    assert sha256(manifest).hexdigest() == data["model_manifest"]
    for entry in json.loads(manifest)["files"]:
        if entry["name"].endswith((".json",".txt")):
            assert sha256((LOCAL/entry["name"]).read_bytes()).hexdigest()==entry["sha256"]
    proc = AutoProcessor.from_pretrained(LOCAL,local_files_only=True,use_fast=False)
    slow = proc.tokenizer
    low = Tokenizer.from_file(str(LOCAL/"tokenizer.json"))
    ids = [49152,49153,49154,1116,49189,49190,216,32,33,36,49279]
    tokens = {i:slow.decode([i],skip_special_tokens=False) for i in ids}
    assert tokens == {i:low.decode([i],skip_special_tokens=False) for i in ids}
    unique = {}
    for r in data["rows"]:
        seq = r["new_tokens"]
        full = slow.decode(seq,skip_special_tokens=False)
        bare = slow.decode(seq,skip_special_tokens=True)
        raw = low.decode(seq,skip_special_tokens=False)
        assert full==r["raw"] and bare.strip()==r["answer"]
        assert low.decode(seq,skip_special_tokens=True)==bare
        assert raw==bare+tokens[49279] and full==bare+" "+tokens[49279]
        unique[r["answer"]] = dict(seq=seq,wrapper=full,backend=raw,bare=bare)
    return dict(class_name=type(slow).__name__, rows=len(data["rows"]),tokens=tokens,examples=unique)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    result=compare()
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(result,indent=2)+"\n").encode())
    print(result)
