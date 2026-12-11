"""Compare two pinned tokenizer classes holding the same 128000-entry byte vocabulary fixed."""
import argparse
from base64 import b64decode
from hashlib import sha1, sha256
from importlib import import_module, metadata
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[2]
META = ROOT/"research/manifests/llama-token-fields-20261211.json"
CACHE = ROOT/".references/llama-token-fields-20261211"
SAMPLES = ("纸船", "纸船靠岸了。", "A paper boat.", "🛶", "3.1415926", "a b", "a  b",
           "<|eot_id|>", "<|eom_id|>", "<|image|>", "<|finetune_right_pad_id|>", "<|reserved_special_token_2|>")


def inputs(cache, fetch):
    m=json.loads(META.read_bytes())
    files={}
    for item in m["files"]:
        repo, path = item["repo"],item["path"]
        key = repo+"/"+path
        assert item["url"] == f"https://raw.githubusercontent.com/meta-llama/{repo}/{m['revisions'][repo]}/{path}"
        local = cache/key
        if fetch and not local.is_file():
            with urlopen(item["url"],timeout=40) as response:
                raw=response.read(item["bytes"]+1)
        else:
            raw=local.read_bytes()
        assert len(raw)==item["bytes"] and sha256(raw).hexdigest()==item["sha256"], key
        assert sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==item["blob"]
        if not local.exists():
            local.parent.mkdir(parents=True, exist_ok=True)
            local.write_bytes(raw)
        files[key]=raw
    assert len(files)==6
    return files


def byte_rows(encoder, ids):
    pieces=[encoder.model.decode_single_token_bytes(t) for t in ids]
    return [p.hex() for p in pieces]


def read_sample(encoder, text):
    ids = encoder.encode(text,bos=False,eos=False)
    special = encoder.encode(text,bos=False,eos=False,allowed_special="all")
    assert encoder.decode(ids)==encoder.decode(special)==text
    assert encoder.encode(text,bos=True,eos=True)==[encoder.bos_id,*ids,encoder.eos_id]
    parts=byte_rows(encoder,ids)
    assert bytes.fromhex("".join(parts))==text.encode()
    invalid=0
    for item in parts:
        try:
            bytes.fromhex(item).decode()
        except UnicodeDecodeError:
            invalid+=1
    return dict(ids=ids,bytes_hex=parts,invalid_in_isolation=invalid,allowed=special)


def compare(folder, files):
    for name, raw in files.items():
        if name.endswith("LICENSE"):
            continue
        dest=folder/name
        dest.parent.mkdir(exist_ok=True,parents=True)
        dest.write_bytes(raw)
    # Add empty package markers only to the private import directory.
    for name in ["llama3/llama","llama-models/models","llama-models/models/llama3"]:
        (folder/name/"__init__.py").write_bytes(b"")
    sys.path[:0]=[str(folder/"llama3"),str(folder/"llama-models")]
    os.environ["TIKTOKEN_CACHE_DIR"]=str(folder/"tiktoken_cache")
    model=folder/"llama-models/models/llama3/tokenizer.model"
    lines=model.read_bytes().splitlines()
    ranks={b64decode(k, validate=True):int(v) for k,v in (row.split() for row in lines)}
    assert len(lines)==len(ranks)==128000 and set(ranks.values())==set(range(128000))
    assert {bytes([i]) for i in range(256)} <= ranks.keys()
    early=import_module("llama.tokenizer").Tokenizer(str(model))
    later=import_module("models.llama3.tokenizer").Tokenizer(model)
    assert early.pat_str==later.pat_str
    versions = {}
    tables = []
    for name,encoder in [("llama3",early),("llama-models",later)]:
        assert encoder.n_words==encoder.model.n_vocab==128256
        for part, idx in ranks.items():
            assert encoder.model.decode_single_token_bytes(idx)==part
        table={v:k for k,v in encoder.special_tokens.items()}
        assert set(table)==set(range(128000,128256))
        for idx,token in table.items():
            assert encoder.decode([idx])==token
            assert encoder.encode(token, bos=False,eos=False,allowed_special="all")==[idx]
        tables.append(table)
        versions[name]=dict(padding=encoder.pad_id, stops=sorted(encoder.stop_tokens),
                            examples={s:read_sample(encoder,s) for s in SAMPLES})
    a,b=tables
    same=[i for i in a if a[i]==b[i]]
    # Expose the numeric differences and a few identifiers, not the BPE file or the full token list.
    common=early.special_tokens.keys() & later.special_tokens.keys()
    moved=sum(early.special_tokens[k]!=later.special_tokens[k] for k in common)
    assert all(versions["llama3"]["examples"][s]["ids"]==versions["llama-models"]["examples"][s]["ids"] for s in SAMPLES)
    assert same==[128000,128001,128002,128003,128006,128007,128009]
    assert early.special_tokens["<|reserved_special_token_2|>"]==128004
    assert later.special_tokens["<|reserved_special_token_2|>"]==128012
    return dict(inputs=sha256(META.read_bytes()).hexdigest(),tiktoken=metadata.version("tiktoken"),
                base_entries=len(ranks),bytes_checked_per_implementation=len(ranks),special_per_implementation=len(a),
                same_id_and_spelling=same,different_spelling_at_same_id=len(a)-len(same),
                common_spellings=len(common),shared_but_moved=moved,versions=versions,
                scope="Same tokenizer.model used for both classes. No independent claim about the original 3.0 vocabulary "
                      "file, model behavior, chat template selection, padding configuration in other libraries or weights.")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--fetch",action="store_true")
    p.add_argument("--cache",type=Path,default=CACHE)
    p.add_argument("--output",type=Path,default=Path(__file__).with_suffix(".json"))
    args=p.parse_args()
    raw=inputs(args.cache,args.fetch)
    with TemporaryDirectory() as temp:
        result=compare(Path(temp),raw)
    args.output.write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+"\n").encode())
    print(result["common_spellings"],result["shared_but_moved"])
    for k,v in result["versions"].items():
        print(k,v["padding"],v["stops"],v["examples"]["🛶"],v["examples"]["<|eom_id|>"])
