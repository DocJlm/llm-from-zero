"""Score right-truncated joint inputs with both pinned cross-encoders on CPU."""
from hashlib import sha256
import gc
import json
from pathlib import Path
import struct

import torch
import transformers
from transformers import AutoTokenizer, AutoModelForSequenceClassification

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
LAB=ROOT/'labs/186-notice-reranking'


def digest(path):
    import hashlib
    with path.open('rb') as stream: return hashlib.file_digest(stream,'sha256').hexdigest()


def run_model(name,folder,cards):
    tokenizer=AutoTokenizer.from_pretrained(folder,local_files_only=True)
    model=AutoModelForSequenceClassification.from_pretrained(folder,use_safetensors=True,local_files_only=True).eval()
    assert model.config.num_labels==1 and tokenizer.padding_side==tokenizer.truncation_side=='right'
    reference=cards['common']*cards['copies']
    rows=[]
    worst_single=worst_head=0.
    for q in cards['queries']:
        for layout in ('tail','front'):
            texts=[reference+n['text'] if layout=='tail' else n['text']+reference for n in cards['notices']]
            for cap in (48,256):
                inputs=tokenizer([q['text']]*len(texts),texts,return_tensors='pt',padding=True,
                                 truncation='only_second',max_length=cap)
                batch=model(**inputs,output_hidden_states=True)
                cls=batch.hidden_states[-1][:,0,:]
                head=model.classifier
                manual=torch.tanh(cls@head.dense.weight.T+head.dense.bias)@head.out_proj.weight.T+head.out_proj.bias
                diff=float((manual-batch.logits).abs().max())
                assert diff<1e-4
                worst_head=max(worst_head,diff)
                for i,(notice,fulltext) in enumerate(zip(cards['notices'],texts,strict=True)):
                    raw=tokenizer(q['text'],fulltext)
                    one=tokenizer(q['text'],fulltext,return_tensors='pt',truncation='only_second',max_length=cap,
                                  return_offsets_mapping=True)
                    ids=one.input_ids[0].tolist()
                    end=max(end for (start,end),seq in zip(one.pop('offset_mapping')[0].tolist(),one.sequence_ids(),strict=True) if seq==1)
                    assert ids==inputs.input_ids[i,inputs.attention_mask[i].bool()].tolist()
                    single=float(model(**one).logits[0,0])
                    batched=float(batch.logits[i,0])
                    diff=abs(single-batched)
                    assert diff<.00012,(name,q['id'],layout,cap,i,diff)
                    worst_single=max(worst_single,diff)
                    start=0 if layout=='front' else len(reference)
                    observed=max(0,min(end-start,len(notice['text'])))
                    assert (observed==0) == (layout=='tail' and cap==48)
                    if cap==256: assert len(raw.input_ids)==len(ids) and observed==len(notice['text'])
                    h=sha256(struct.pack('<'+'I'*len(ids),*ids)).hexdigest()
                    rows.append(dict(model=name,question=q['id'],layout=layout,cap=cap,notice=notice['id'],
                                     full_tokens=len(raw.input_ids),tokens=len(ids),ids=ids,input_hash=h,
                                     visible=fulltext[:end],decision_chars=observed,logit=single,batch_logit=batched))
    del model
    gc.collect()
    return rows,dict(max_head_error=worst_head,max_batch_error=worst_single)


@torch.inference_mode()
def main():
    torch.set_num_threads(2)
    cards=json.loads((LAB/'notices.json').read_bytes())
    base=ROOT/'.references/application-rerank-sources/bge-reranker-base'
    large=ROOT/'.references/bge-m3-20261114/bge-reranker-v2-m3'
    m=json.loads((ROOT/'research/manifests/bge-reranker-v2-m3-20261114.json').read_bytes())
    for f in m['files']: assert digest(ROOT/f['path'])==f['sha256']
    out=[];info={}
    for name,directory in [('base',base),('v2-m3',large)]:
        rows,errors=run_model(name,directory,cards)
        out.extend(rows)
        info[name]=dict(weights_sha256=digest(directory/'model.safetensors'),**errors)
    (LAB/'outputs.json').write_bytes((json.dumps(out,ensure_ascii=False,separators=(',',':'))+'\n').encode())
    (HERE/'cpu.json').write_bytes((json.dumps(dict(device='cpu',dtype='float32',torch=torch.__version__,
            transformers=transformers.__version__,pairs=len(out),models=info,
            outputs_sha256=digest(LAB/'outputs.json')),indent=2)+'\n').encode())
    print(len(out),info,flush=True)


if __name__=='__main__': main()
