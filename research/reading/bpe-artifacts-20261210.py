"""Check the pinned vocabularies, packed labels and overlap with the included validation text."""
import argparse
from collections import Counter
from hashlib import sha1, sha256
from itertools import islice
import json
from pathlib import Path
from urllib.parse import quote
from urllib.request import urlopen

import numpy as np
import tokenizers
from tokenizers import Tokenizer

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
REPO="datawhalechina/diy-llm"
COMMIT="3afe8d3883167c1417d796f50c24e1f039f34a01"
DIR="coursework/assignment1-basics/"
ABL="Assignment1_Ablations/"
MODELS=[ABL+"tokenizer.json","bpe_tokenizer/tokenizer.json"]
DATA=ABL+"data.in"
VALID="TinyStoriesV2-GPT4-valid.txt"


def check_inputs(fetch):
    manifest=json.loads((HERE.parent/"manifests/datawhalechina--diy-llm.json").read_bytes())
    assert (manifest["repository"],manifest["commit"])==(REPO,COMMIT)
    entries={f["path"]:f for f in manifest["files"]}
    base=ROOT/".references"/REPO/DIR
    hashes={}
    for name in [*MODELS,DATA,VALID,"get_train_data.py",ABL+"SiLU_train.py"]:
        entry=entries[DIR+name]
        path=base/name
        if not path.is_file() and fetch:
            url=f"https://raw.githubusercontent.com/{REPO}/{COMMIT}/"+quote(DIR+name)
            with urlopen(url,timeout=60) as res:
                raw=res.read(entry["bytes"]+1)
        else:
            raw=path.read_bytes()
        assert len(raw)==entry["bytes"] and sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==entry["blob_sha"]
        if not path.is_file():
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(raw)
        hashes[name]=dict(bytes=len(raw),sha256=sha256(raw).hexdigest(),blob=entry["blob_sha"])
    return base,hashes


def signature(ids):
    return sha256(np.asarray(ids,dtype="<i4").tobytes()).digest()


def line_overlap(base, t, stream):
    breaks=np.flatnonzero(stream==4)
    assert len(breaks) and breaks[-1]==len(stream)-1
    packed=Counter()
    start=0
    for end in breaks:
        packed[signature(stream[start:end])]+=1
        start=end+1
    original=Counter()
    total=empty=natural_eos=0
    with (base/VALID).open(encoding="utf8") as f:
        while batch:=list(islice(f,256)):
            clean=[line.strip() for line in batch if line.strip()]
            total+=len(batch)
            empty+=len(batch)-len(clean)
            for result in t.encode_batch(clean):
                natural_eos+=result.ids.count(4)
                original[signature(result.ids)]+=1
    shared=packed & original
    delimiter=signature([0])
    assert natural_eos==0 and original[delimiter]==27630 and packed[delimiter]==17441
    return dict(physical_lines=total,empty_after_strip=empty,nonempty_lines=total-empty,
                literal_eos_in_encoded_validation=natural_eos,packed_segments=int(len(breaks)),
                validation_distinct=len(original),packed_distinct=len(packed),shared_distinct=len(shared),
                shared_with_multiplicity=sum(shared.values()),shared_delimiter_segments=shared[delimiter],
                shared_other_segments=sum(shared.values())-shared[delimiter])


def check(fetch=False):
    base,hashes=check_inputs(fetch)
    a,b=[(base/name).read_bytes() for name in MODELS]
    assert b.replace(b"\r\n",b"\n")==a+b"\n" and json.loads(a)==json.loads(b)
    config=json.loads(a)
    model=config["model"]
    assert len(model["merges"])==len(set(tuple(m) for m in model["merges"]))==50074
    assert set(model["vocab"].values())==set(range(50257))
    probes={}
    for name in MODELS:
        t=Tokenizer.from_file(str(base/name))
        for text in ("Turn the page.","猫读书","🧩","é","e\u0301","ＡＢＣ","<|endoftext|>","<|eos|>","\x01"):
            ids=t.encode(text).ids
            result=dict(ids=ids,decoded=t.decode(ids,skip_special_tokens=False))
            assert text not in probes or result==probes[text]
            probes[text]=result
    stream=np.fromfile(base/DATA,dtype="<i4")
    assert np.all((stream>=0)&(stream<50257))
    length=128
    optimal,tail=divmod(len(stream)-1,length)
    source=(len(stream)-length-1)//length
    assert len(stream[source*length:source*length+length])==len(stream[source*length+1:source*length+length+1])==length
    overlap=line_overlap(base,t,stream)
    assert (overlap["shared_with_multiplicity"],overlap["shared_other_segments"])==(17690,249)
    return dict(commit=COMMIT,hashes=hashes,numpy=np.__version__,tokenizers=tokenizers.__version__,
                vocabulary=len(model["vocab"]),single_character_tokens=sum(len(tok)==1 for tok in model["vocab"]),
                merges=len(model["merges"]),special={r["content"]:r["id"] for r in config["added_tokens"]},
                normalized_file_bytes_match=True,probes=probes,positions=len(stream),used_ids=len(np.unique(stream)),
                lowest=int(stream.min()),highest=int(stream.max()),num_document_end=int(np.count_nonzero(stream==0)),
                end_then_eos=int(np.count_nonzero((stream[:-1]==0)&(stream[1:]==4))),
                blocks=dict(width=length,mathematically_complete=optimal,source_count=source,
                            next_start=source*length,remaining_labels=tail),overlap=overlap)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--fetch",action="store_true")
    print(json.dumps(check(parser.parse_args().fetch),ensure_ascii=False,indent=2))
