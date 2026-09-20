"""Original symbolic tasks; explicit masks, not token-value padding guesses."""
import hashlib
import json
import math
from pathlib import Path
import torch
from torch.nn import functional as F

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
PAD,BOS,EOS,USER,ASSISTANT=range(5)
IGNORE=-100
CFG_SHA="6ba6726e6789b1ad5e9800fd3b79b73388f627d3ead3aa14afc6e2b99e59601c"
DATA_SHA="91c6f8a915729e465a382e9837094088fc8b66fefd412fa5d03068350baa5e8d"

def require(condition,message):
    if not condition:raise ValueError(message)

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def file_identity(path):
    path=Path(path).resolve();raw=path.read_bytes()
    return {"path":path.relative_to(ROOT).as_posix(),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}

def jsonable(value):
    if isinstance(value,torch.Tensor):return value.detach().cpu().tolist()
    if isinstance(value,dict):return {str(k):jsonable(v) for k,v in value.items()}
    if isinstance(value,(list,tuple)):return [jsonable(v) for v in value]
    return value

def digest(value):
    return hashlib.sha256(json.dumps(jsonable(value),ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()

def load_inputs():
    require(sha(HERE/"config.json")==CFG_SHA,"Fixed config bytes")
    require(sha(HERE/"data.json")==DATA_SHA,"Fixed original data bytes")
    cfg=json.loads((HERE/"config.json").read_text(encoding="utf-8"))
    data=json.loads((HERE/"data.json").read_text(encoding="utf-8"))
    lookup={token:i for i,token in enumerate(cfg["vocabulary"])}
    rows=[]
    for original in data["examples"]:
        row=original.copy();row["prompt_ids"]=[BOS,USER]+[lookup[c] for c in row["prompt"]]+[ASSISTANT]
        row["gold_ids"]=[lookup[row["answer"]],EOS];rows.append(row)
    require(len(rows)==90 and len({r["id"] for r in rows})==90 and len({r["prompt"] for r in rows})==90,"Unique90 original cases")
    groups={g["id"]:g["split"] for g in data["groups"]}
    require(len(groups)==30 and all(groups[r["knowledge_group"]]==r["split"] for r in rows),"Knowledge group split")
    for split,count in [("train",54),("validation",18),("test",18)]:
        require(sum(r["split"]==split for r in rows)==count,"Split count")
    require(sum(r["input_length"] for r in rows if r["split"]=="train")==522,"Input count")
    return cfg,rows

def sft_batch(rows):
    sequences=[r["prompt_ids"]+r["gold_ids"] for r in rows]
    width=max(len(x)-1 for x in sequences)
    x=torch.full((len(rows),width),PAD,dtype=torch.long)
    targets=torch.full_like(x,IGNORE)
    for i,(row,seq) in enumerate(zip(rows,sequences)):
        x[i,:len(seq)-1]=torch.tensor(seq[:-1])
        start=len(row["prompt_ids"])-1
        targets[i,start:start+2]=torch.tensor(row["gold_ids"])
    require(int((targets!=IGNORE).sum())==2*len(rows),"Two scored targets each")
    return x,targets

def pack_responses(rows,tokens):
    require(len(rows)==len(tokens) and bool(rows),"Response rows")
    lengths=[len(t) for t in tokens]
    require(all(1<=n<=3 for n in lengths),"Response lengths1..3")
    sequences=[r["prompt_ids"]+t for r,t in zip(rows,tokens)]
    width=max(len(s)-1 for s in sequences)
    require(width<=16,"No context cropping")
    x=torch.full((len(rows),width),PAD,dtype=torch.long)
    actions=torch.full((len(rows),3),PAD,dtype=torch.long)
    positions=torch.empty((len(rows),3),dtype=torch.long)
    mask=torch.arange(3)[None,:]<torch.tensor(lengths)[:,None]
    full_mask=torch.zeros_like(x,dtype=torch.bool)
    for i,(row,seq,t) in enumerate(zip(rows,sequences,tokens)):
        x[i,:len(seq)-1]=torch.tensor(seq[:-1]);actions[i,:len(t)]=torch.tensor(t)
        start=len(row["prompt_ids"])-1
        positions[i]=torch.arange(start,start+3).clamp_max(width-1)
        full_mask[i,start:start+len(t)]=True
    return {"inputs":x,"actions":actions,"positions":positions,"mask":mask,"full_mask":full_mask}

def response_distributions(logits,packed):
    all_log=F.log_softmax(logits,dim=-1)
    selected=all_log[torch.arange(logits.shape[0])[:,None],packed["positions"]]
    chosen=selected.gather(-1,packed["actions"].unsqueeze(-1)).squeeze(-1)
    return selected,chosen

def grade(row,tokens,stop_reason,vocabulary):
    require(bool(tokens) and len(tokens)<=3 and all(type(t)is int and 0<=t<22 for t in tokens),"Real sampled tokens")
    terminated=tokens[-1]==EOS
    require(EOS not in tokens[:-1],"No actions after EOS")
    require(stop_reason==("eos" if terminated else "length_limit"),"Stop reason")
    require(terminated or len(tokens)==3,"Nonterminated sequence reaches cap")
    allowed={vocabulary.index(t) for t in ("YN" if row["task"]=="equation" else "0123456789")}
    valid=terminated and len(tokens)==2 and tokens[0] in allowed
    correct=valid and tokens==row["gold_ids"]
    status="correct" if correct else "wrong_content" if valid else "terminated_format_invalid" if terminated else "truncated"
    return {"status":status,"terminated":terminated,"format_valid":valid,"correct":correct,"reward":int(correct)}

def summarize(records):
    n=len(records);require(n>0,"Nonempty metric denominator")
    t=sum(r["grade"]["terminated"] for r in records);f=sum(r["grade"]["format_valid"] for r in records);c=sum(r["grade"]["correct"] for r in records)
    return {"N":n,"T":t,"F":f,"C":c,"eos_stop_rate":t/n,"truncation_rate":(n-t)/n,
            "terminated_format_invalid_rate":(t-f)/n,"wrong_content_rate":(f-c)/n,"strict_accuracy":c/n,
            "content_accuracy_given_valid":None if not f else c/f,"records":records}

def nll(model,rows,batch_size=6):
    records=[];flag=model.training;model.eval()
    try:
        with torch.no_grad():
            for start in range(0,len(rows),batch_size):
                chunk=rows[start:start+batch_size];x,y=sft_batch(chunk);logits=model(x)
                losses=F.cross_entropy(logits.flatten(0,1),y.flatten(),ignore_index=IGNORE,reduction="none").reshape(y.shape)
                for i,row in enumerate(chunk):
                    pos=len(row["prompt_ids"])-1
                    records.append({"id":row["id"],"task":row["task"],"content_nll":float(losses[i,pos]),"eos_nll":float(losses[i,pos+1])})
    finally:model.train(flag)
    result={}
    for name in ["all","equation","copy"]:
        part=[r for r in records if name=="all" or r["task"]==name]
        if not part:continue
        content=math.fsum(r["content_nll"] for r in part);eos=math.fsum(r["eos_nll"] for r in part)
        result[name]={"examples":len(part),"targets":2*len(part),"content_sum":content,"eos_sum":eos,"mean_nll":(content+eos)/(2*len(part))}
    return {"summary":result,"records":records}
