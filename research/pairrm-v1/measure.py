"""Run both orientations and self-pairs with the fixed published PairRM encoder and head."""
import gc
import hashlib
import importlib.util
from itertools import product
import json
from pathlib import Path
import struct
import torch
from transformers import AutoTokenizer, DebertaV2Config
import transformers

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
LAB=ROOT/'labs/187-answer-order'


@torch.inference_mode()
def main():
    torch.set_num_threads(2)
    manifest=json.loads((ROOT/'research/manifests/pairrm-20261114.json').read_bytes())
    snapshot=ROOT/manifest['snapshot']
    for row in manifest['files']:
        with (snapshot/row['path']).open('rb') as f:
            assert hashlib.file_digest(f,'sha256').hexdigest()==row['sha256']
    module_path=snapshot/'code/llm_blender/pair_ranker/pairrm.py'
    spec=importlib.util.spec_from_file_location('fixed_pairrm',module_path)
    implementation=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(implementation)
    config=DebertaV2Config.from_json_file(str(snapshot/'hf/config.json'))
    model,loading=implementation.DebertaV2PairRM.from_pretrained(snapshot/'model',config=config,
                    use_safetensors=True,local_files_only=True,output_loading_info=True)
    assert not any(loading[k] for k in ('missing_keys','unexpected_keys','mismatched_keys','error_msgs')),loading
    model.eval()
    tokenizer=AutoTokenizer.from_pretrained(snapshot/'model',local_files_only=True)
    assert len(tokenizer)==config.vocab_size and config.n_tasks==1
    prompts=json.loads((LAB/'prompts.json').read_bytes())
    rows=[];largest=0
    for case in prompts:
        source=tokenizer.encode('<|source|>'+case['instruction'],truncation=True,max_length=1224)
        room=(2048-len(source))//2
        for a,b in product(case['answers'],repeat=2):
            left=tokenizer.encode('<|candidate1|>'+case['answers'][a],truncation=True,max_length=room)
            right=tokenizer.encode('<|candidate2|>'+case['answers'][b],truncation=True,max_length=room)
            ids=source+left+right
            inputs=tokenizer.pad({'input_ids':[ids]},return_tensors='pt',padding='max_length',max_length=2048)
            out=model(**inputs,output_hidden_states=True)
            h=out.hidden_states[-1][0]
            assert len(h)==len(ids)
            prefixes=(config.source_prefix_id,config.cand1_prefix_id,config.cand2_prefix_id)
            assert all(ids.count(token)==1 for token in prefixes)
            s,l,r=[h[ids.index(token)] for token in prefixes]
            hidden,head=model.head_layer[1],model.head_layer[4]
            def value(candidate):
                nonlinear=torch.tanh(hidden.weight@torch.cat([s,candidate])+hidden.bias)
                return float((head.weight@nonlinear+head.bias).item())
            x,y=value(l),value(r)
            z=float(out.logits.item())
            largest=max(largest,abs((x-y)-z))
            assert abs((x-y)-z)<.00002
            rows.append(dict(prompt=case['id'],left=a,right=b,tokens=len(ids),source_tokens=len(source),
                             left_tokens=len(left),right_tokens=len(right),markers=[ids.index(t) for t in prefixes],
                             ids_sha256=hashlib.sha256(struct.pack('<'+'I'*len(ids),*ids)).hexdigest(),
                             left_head=x,right_head=y,margin=z))
    (LAB/'comparisons.json').write_bytes((json.dumps(rows,indent=2)+'\n').encode())
    result=dict(torch=torch.__version__,transformers=transformers.__version__,device='cpu',dtype='float32',
                model_revision=manifest['model_revision'],config_revision=manifest['hf_weight_metadata']['revision'],
                code_revision=manifest['code_revision'],loading=loading,layers=config.num_hidden_layers,
                hidden=config.hidden_size,rows=len(rows),max_head_difference=largest,
                data_sha256=hashlib.sha256((LAB/'comparisons.json').read_bytes()).hexdigest())
    (HERE/'cpu.json').write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print(result,flush=True)


if __name__=='__main__': main()
