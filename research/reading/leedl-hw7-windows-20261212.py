"""Replay the public HW7 dataset builder and audit span visibility using its frozen inputs."""
import argparse
import ast
from collections import Counter
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
from types import SimpleNamespace
from tempfile import NamedTemporaryFile
from urllib.parse import quote
from urllib.request import Request, urlopen
from zipfile import ZipFile

import torch
from torch.utils.data import Dataset
from transformers import BertTokenizerFast

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MANIFEST = ROOT/"research/manifests/leedl-hw7-original-20261212.json"
RESULT = HERE/"leedl-hw7-windows-20261212.json"
STRIDES = (150, 128, 100, 75)


def verified_input(path, info, url, fetch):
    if not path.exists() and fetch:
        path.parent.mkdir(parents=True, exist_ok=True)
        with urlopen(Request(url,headers={"User-Agent":"llm-from-zero-source-review"}),timeout=90) as response:
            raw=response.read(info["bytes"]+1)
        if len(raw)!=info["bytes"] or sha256(raw).hexdigest()!=info["sha256"]:
            raise ValueError("download differs from the recorded input: "+str(path))
        with NamedTemporaryFile(dir=path.parent,delete=False) as f:
            temp=Path(f.name)
            f.write(raw)
        try:
            temp.replace(path)
        finally:
            temp.unlink(missing_ok=True)
    raw=path.read_bytes()
    if len(raw)!=info["bytes"] or sha256(raw).hexdigest()!=info["sha256"]:
        raise ValueError("local input differs: "+str(path))
    return raw


def sources(manifest, fetch):
    cache = ROOT/manifest["cache"]
    needed={"HW07-ntu.ipynb","hw7_data.zip","tokenizer.json","tokenizer_config.json","vocab.txt","config.json"}
    for row in manifest["public_inputs"]:
        if row["file"] in needed:
            verified_input(cache/row["file"],row,row["url"],fetch)
    assert needed <= {row["file"] for row in manifest["public_inputs"]}
    original = json.loads((cache/"HW07-ntu.ipynb").read_bytes())
    original_dir = ROOT/".references/datawhalechina/leedl-tutorial"
    for name in ("HW07-Bert.ipynb","hw7_train.json","hw7_test.json"):
        row=manifest["datawhale_files"][name]
        url="https://raw.githubusercontent.com/datawhalechina/leedl-tutorial/"+manifest["datawhale_commit"]+"/"+quote(row["path"])
        verified_input(original_dir/row["path"],row,url,fetch)
    chinese = json.loads((original_dir/manifest["datawhale_files"]["HW07-Bert.ipynb"]["path"]).read_bytes())
    with ZipFile(cache/"hw7_data.zip") as z:
        datasets = {}
        for name, info in manifest["zip_members"].items():
            raw = z.read(name)
            assert sha256(raw).hexdigest() == info["sha256"]
            if name in manifest["datawhale_files"]:
                assert raw == (original_dir/manifest["datawhale_files"][name]["path"]).read_bytes()
            datasets[name] = json.loads(raw)
    return cache, original, chinese, datasets


def definitions(original, chinese, codec):
    namespace = {"torch":torch, "Dataset":Dataset, "tokenizer":codec}
    for cell, name in [(16,"QA_Dataset"),(18,"evaluate")]:
        def node(book):
            code = "".join(book["cells"][cell]["source"])
            return next(n for n in ast.parse(code).body if getattr(n,"name",None)==name)
        selected = node(original)
        assert ast.dump(selected)==ast.dump(node(chinese))
        exec(compile(ast.Module(body=[selected],type_ignores=[]),f"HW7-cell-{cell}","exec"),namespace)
    return namespace["QA_Dataset"], namespace["evaluate"]


def covers(a,b,n,width,stride):
    # The last window starting no later than a has the greatest possible right endpoint.
    return b < min(n, a//stride*stride + width)


def check_dev_windows(dataset, idx, question, para, stride, left, right, evaluate, decoded):
    dataset.doc_stride = stride
    ids, roles, masks = dataset[idx]
    first = [101]+question.ids[:40]+[102]
    tokens = para.ids
    positions = list(range(0,len(tokens),stride))
    assert ids.shape == roles.shape == masks.shape == (len(positions),193)
    visible = []
    for k,start in enumerate(positions):
        body = tokens[start:start+150]
        seq = first+body+[102]
        pad = 193-len(seq)
        assert ids[k].tolist() == seq+[0]*pad
        assert roles[k].tolist() == [0]*len(first)+[1]*(len(body)+1)+[0]*pad
        assert masks[k].tolist() == [1]*len(seq)+[0]*pad
        if start<=left<=right<start+len(body):
            visible.append((k,len(first)+left-start,len(first)+right-start))
    assert bool(visible) == covers(left,right,len(tokens),150,stride)
    if visible:
        # These scores point deliberately to the annotated span. They are not model predictions.
        k,a,b = visible[0]
        starts = torch.zeros_like(ids,dtype=torch.float32)
        ends = torch.zeros_like(starts)
        starts[k,a] = ends[k,b] = 1
        got = evaluate((ids.unsqueeze(0),), SimpleNamespace(start_logits=starts,end_logits=ends))
        assert got == decoded
    return len(positions),bool(visible)


def audit(split, data, codec, dataset_cls, evaluate):
    questions, paragraphs = data["questions"],data["paragraphs"]
    assert len({q["id"] for q in questions})==len(questions)
    pq = codec([q["question_text"] for q in questions],add_special_tokens=False,verbose=False)
    pp = codec(paragraphs,add_special_tokens=False,verbose=False)
    ds = dataset_cls(split,questions,pq,pp)
    assert (ds.max_question_len,ds.max_paragraph_len,ds.doc_stride)==(40,150,150)
    totals = Counter()
    stats = {stride:Counter() for stride in STRIDES}
    misses = {stride:[] for stride in STRIDES}
    lengths = []
    for i,q in enumerate(questions):
        text = paragraphs[q["paragraph_id"]]
        para = pp[q["paragraph_id"]]
        s,e,answer = q["answer_start"],q["answer_end"],q["answer_text"]
        assert text[s:e+1] == answer and answer
        left,right = para.char_to_token(s),para.char_to_token(e)
        assert left is not None and right is not None
        tokens,offsets = para.ids,para.offsets
        assert offsets[left][0]<=s<offsets[left][1] and offsets[right][0]<=e<offsets[right][1]
        lengths.append(right-left+1)
        span = text[offsets[left][0]:offsets[right][1]]
        decoded = codec.decode(tokens[left:right+1]).replace(" ","")
        totals["exact_offset_slice"] += span==answer
        totals["exact_course_decode"] += decoded==answer
        totals["decoded_mismatches_with_unk"] += decoded!=answer and "[UNK]" in decoded
        totals["decoded_mismatches_with_ascii_space_in_gold"] += decoded!=answer and " " in answer
        totals["questions_over_40_tokens"] += len(pq[i])>40
        mid = (left+right)//2
        centered = max(0,min(mid-75,len(tokens)-150))
        if split=="train":
            ids,roles,mask,a,b = ds[i]
            bias = min(len(pq[i]),40)+2-centered
            assert (a,b)==(left+bias,right+bias) and 0<=a<=b<193
            assert ids[a:b+1].tolist()==tokens[left:right+1] and roles[a]==roles[b]==mask[a]==mask[b]==1
            totals["train_midpoint_at_paragraph_slot_75"] += mid-centered==75
        for stride in STRIDES:
            if split=="dev":
                count,visible = check_dev_windows(ds,i,pq[i],para,stride,left,right,evaluate,decoded)
            else:
                count=len(range(0,len(tokens),stride))
                visible=covers(left,right,len(tokens),150,stride)
                assert visible==any(k<=left and right<min(k+150,len(tokens)) for k in range(0,len(tokens),stride))
            stats[stride]["windows_per_question_summed"] += count
            stats[stride]["gold_token_span_in_one_window"] += visible
            stats[stride]["covered_and_raw_offset_exact"] += visible and span==answer
            stats[stride]["covered_and_course_decode_exact"] += visible and decoded==answer
            if not visible:
                misses[stride].append(q["id"])
    return dict(questions=len(questions),paragraphs=len(paragraphs),mapped_nonempty_gold=len(lengths),
                max_gold_tokens=max(lengths),totals=dict(totals),stride_stats=stats,missing_ids=misses)


def controls(codec, evaluate):
    # Use authentic token layout for an original short string and deliberately constructed endpoint scores.
    enc=codec("在哪","山中有亭",return_tensors="pt")
    ids=enc["input_ids"]
    assert codec.convert_ids_to_tokens(ids[0].tolist())==["[CLS]","在","哪","[SEP]","山","中","有","亭","[SEP]"]
    tests=[("reverse",7,4,""),("question",1,2,"在哪"),("closing_sep",8,8,"[SEP]"),("passage",6,7,"有亭")]
    rows=[]
    for label,s,e,want in tests:
        start=torch.zeros_like(ids,dtype=torch.float32);end=torch.zeros_like(start)
        start[0,s]=8;end[0,e]=7
        reply=evaluate((ids.unsqueeze(0),),SimpleNamespace(start_logits=start,end_logits=end))
        assert reply==want
        rows.append(dict(case=label,selected=[s,e],returned=reply))
    return rows


def main(fetch):
    manifest=json.loads(MANIFEST.read_bytes())
    cache,original,chinese,sets=sources(manifest,fetch)
    torch.set_num_threads(1)
    codec=BertTokenizerFast.from_pretrained(cache,local_files_only=True)
    ds,evaluate=definitions(original,chinese,codec)
    example=codec("李宏毅教授2022機器學習",add_special_tokens=False)["input_ids"]
    assert example==[3330,2131,3675,3136,2956,10550,3582,1690,2119,5424]
    return dict(scope="Split-specific geometry, gold serialization and artificial logits. No QA weights, training, model predictions or leaderboard submissions.",
                manifest_sha256=sha256(MANIFEST.read_bytes()).hexdigest(),
                versions={k:version(k) for k in ("torch","transformers","tokenizers")},slide10_ids=example,
                controls=controls(codec,evaluate),
                train=audit("train",sets["hw7_train.json"],codec,ds,evaluate),
                dev=audit("dev",sets["hw7_dev.json"],codec,ds,evaluate),test_questions=len(sets["hw7_test.json"]["questions"]))


if __name__=="__main__":
    if not __debug__: raise RuntimeError("Enable assertions")
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replay",action="store_true")
    parser.add_argument("--fetch",action="store_true",help="Fetch missing, hash-locked inputs; default is offline.")
    args=parser.parse_args()
    result=main(args.fetch)
    raw=(json.dumps(result,ensure_ascii=False,indent=2)+"\n").encode()
    if args.replay:
        assert RESULT.read_bytes()==raw
    else:
        RESULT.write_bytes(raw)
    print(result["dev"]["stride_stats"],result["train"]["totals"])
