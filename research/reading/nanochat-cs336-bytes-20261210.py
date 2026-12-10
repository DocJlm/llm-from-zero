"""Run both nanochat byte-table revisions and its BPB reducer on a fixed CS336 GPT-2 fixture."""
import ast
from collections import Counter
from functools import lru_cache
from types import SimpleNamespace
import json
import math
import os
from pathlib import Path

import tiktoken
from tiktoken_ext.openai_public import r50k_pat_str
import torch
from torch.nn import functional as F

HERE=Path(__file__).resolve().parent
REF=HERE.parents[1]/".references/byte-accounting"
EOT="<|endoftext|>"


def install(nodes,scope,path):
    exec(compile(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])),str(path),"exec"),scope)


def vocabulary():
    folder=REF/"cs336/tests"
    common=ast.parse((folder/"common.py").read_bytes())
    test=ast.parse((folder/"test_tokenizer.py").read_bytes())
    fn=next(n for n in common.body if isinstance(n,ast.FunctionDef) and n.name=="gpt2_bytes_to_unicode")
    loader=next(n for n in test.body if isinstance(n,ast.FunctionDef) and n.name=="get_tokenizer_from_vocab_merges_path")
    # Capture the original test loader's bytes, merge pairs, and special list before the assignment adapter.
    scope=dict(os=os,json=json,lru_cache=lru_cache,get_tokenizer=lambda vocab,merges,special:(vocab,merges,special))
    install([fn,loader],scope,"CS336-fixed-loader")
    vocab,merges,special=scope[loader.name](folder/"fixtures/gpt2_vocab.json",folder/"fixtures/gpt2_merges.txt",[EOT])
    ranks={b:i for i,b in vocab.items() if b!=EOT.encode()}
    special_id,=(i for i,b in vocab.items() if b==EOT.encode())
    assert len(ranks)==50256 and special==[EOT] and all(a+b in ranks for a,b in merges)
    return tiktoken.Encoding("fixed-cs336-gpt2",pat_str=r50k_pat_str,mergeable_ranks=ranks,special_tokens={EOT:special_id}),vocab,merges


def byte_table(revision,encoding):
    script=REF/revision/"scripts/tok_train.py"
    source=ast.parse((REF/revision/"nanochat/tokenizer.py").read_bytes())
    cls=next(n for n in source.body if isinstance(n,ast.ClassDef) and n.name=="RustBPETokenizer")
    kept={"__init__","get_vocab_size","get_special_tokens","encode_special","decode","decode_single_token_bytes"}
    cls.body=[n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name in kept]
    scope=dict(torch=torch,lru_cache=lru_cache)
    install([cls],scope,"nanochat-wrapper-"+revision)
    scope["tokenizer"]=scope["RustBPETokenizer"](encoding,EOT)
    nodes=ast.parse(script.read_bytes()).body
    start=next(i for i,n in enumerate(nodes) if isinstance(n,ast.Assign) and ast.unparse(n.targets[0])=="vocab_size" and ast.unparse(n.value)=="tokenizer.get_vocab_size()")
    stop=next(i for i in range(start,len(nodes)) if isinstance(nodes[i],ast.Assign) and ast.unparse(nodes[i].targets[0])=="token_bytes_path")
    install(nodes[start:stop],scope,str(script))
    return scope["token_bytes"]


class UniformModel:
    def __init__(self,classes):
        self.classes=classes

    def get_device(self):
        return "cpu"

    def __call__(self,x,y,loss_reduction):
        logits=torch.zeros(y.numel(),self.classes,dtype=torch.float32)
        return F.cross_entropy(logits,y.reshape(-1),ignore_index=-1,reduction=loss_reduction).reshape_as(y)


def budget_examples():
    path=REF/"nanochat/scripts/base_eval.py"
    source=ast.parse(path.read_bytes())
    body=next(n.body for n in ast.walk(source) if isinstance(n,ast.If) and
              isinstance(n.test,ast.Compare) and ast.unparse(n.test)=="'bpb' in eval_modes")
    start=next(i for i,n in enumerate(body) if isinstance(n,ast.Assign) and ast.unparse(n.targets[0])=="tokens_per_step")
    end=next(i for i,n in enumerate(body) if isinstance(n,ast.Assign) and ast.unparse(n.targets[0])=="steps")
    rows=[]
    for requested in (11,12,23,24):
        args=SimpleNamespace(device_batch_size=2,split_tokens=requested)
        scope=dict(args=args,sequence_len=3,ddp_world_size=2,print0=lambda *args:None)
        install(body[start:end+1],scope,path)
        rows.append(dict(requested=requested,used=args.split_tokens,global_step=scope["tokens_per_step"],steps=scope["steps"]))
    assert [r["used"] for r in rows]==[0,12,12,24]
    return rows


def verify():
    torch.set_num_threads(1)
    encoding,vocab,merges=vocabulary()
    old=byte_table("parent",encoding)
    new=byte_table("fix",encoding)
    current=byte_table("nanochat",encoding)
    assert torch.equal(new,current)
    special=encoding.encode_single_token(EOT)
    assert new.tolist()==[0 if i==special else len(vocab[i]) for i in range(len(vocab))]
    delta=Counter(x-y for x,y in zip(old.tolist(),new.tolist(),strict=True) if x!=y)
    samples=[]
    for text in ["书","🙂","é","A\u0301","tile","\x00"]:
        ids=encoding.encode_ordinary(text)
        raw=[encoding.decode_single_token_bytes(i) for i in ids]
        assert b"".join(raw)==text.encode()
        samples.append(dict(text=text,ids=ids,pieces=[b.hex() for b in raw],
                       raw_bytes=sum(len(b) for b in raw),string_roundtrip_bytes=sum(int(old[i]) for i in ids)))
    code=REF/"nanochat/nanochat/loss_eval.py"
    scope=dict(torch=torch,dist=torch.distributed,math=math)
    install([n for n in ast.parse(code.read_bytes()).body if isinstance(n,ast.FunctionDef) and n.name=="evaluate_bpb"],scope,str(code))
    measure=scope["evaluate_bpb"]
    ids=encoding.encode_ordinary("书A")
    # The second batch exercises the negative-target branch; the first exercises the unmasked branch.
    targets=[ids+[special],[special,-1]+ids]
    batches=[(torch.zeros((1,len(row)),dtype=torch.long),torch.tensor([row])) for row in targets]
    model=UniformModel(len(vocab))
    metrics={}
    for name,table in [("old",old),("new",new)]:
        measured=measure(model,batches,2,table)
        denominator=sum(int(table[t]) for row in targets for t in row if t>=0)
        expected=2*len(ids)*math.log2(len(vocab))/denominator
        assert math.isclose(measured,expected,rel_tol=2e-6)
        metrics[name]=dict(bytes=denominator,bpb=measured,analytic_bpb=expected)
    empty=(torch.zeros((1,2),dtype=torch.long),torch.tensor([[special,-1]]))
    assert math.isinf(measure(model,[empty],1,new)) and math.isinf(measure(model,batches,0,new))
    return dict(cs336_revision="a158843b20107949f1a8d7df1b05cd33b9166712",assignment_version="Spring 2026, 26.0.3, page 11",
                nanochat_parent="5e43f1eb81c632bd7588c76dddab49bd8ea8c268",nanochat_fix="2ce972a3696b92b0ed1c74ed2af7b6c465b50b0d",
                nanochat_revision="92d63d4e8bb4df75c3b71618f31ddde2378b2bcd",ids=len(vocab),merges=len(merges),
                changed_lengths=sum(delta.values()),old_minus_new_distribution=dict(sorted(delta.items())),samples=samples,
                targets=targets,uniform_evaluation=metrics,all_masked="positive infinity",zero_steps="positive infinity",
                base_eval_step_budgets=budget_examples(),torch=str(torch.__version__),tiktoken=tiktoken.__version__,
                scope="GPT-2 fixture, two fixed counting loops and a uniform-logit CPU evaluator. No nanochat model, training corpus or upstream leaderboard rerun.")


if __name__=="__main__":
    assert __debug__
    record=verify()
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(record,ensure_ascii=False,indent=2,allow_nan=False)+"\n").encode())
    print(record["changed_lengths"],record["samples"][:2],record["uniform_evaluation"])
