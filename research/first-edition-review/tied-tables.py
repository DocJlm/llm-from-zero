"""Cross-check storage, tensor roles and independent parameters without loading a checkpoint."""
import json
import os
import sys
from pathlib import Path

os.environ['HF_HUB_OFFLINE']='1'
os.environ['USE_TF']='0'
import torch
from torch import nn
import transformers
from part17_reader_zip import HERE,ROOT,digest,read

OUT=ROOT/'docs/.vitepress/theme/data/tied-tables.json'
M=ROOT/'research/manifests/handy-ollama-import-20261214.json'
CACHE=ROOT/'.references/handy-ollama-import-20261214'


def count(net,inp,out):
    assert inp.shape==out.shape
    state=net.state_dict()
    return dict(rows=inp.shape[0],width=inp.shape[1],keys=len(state),shared=inp is out,
                named=sum(v.numel() for v in state.values()),unique=sum(v.numel() for v in net.parameters()))


def replay():
    assert __debug__ and digest(M)=='af4fc8172f42e7289b29f0a7abe83444f5f4297aa7ce3143ce002b157b35bd4c'
    record=read(M)['evidence']
    assert record['torch']==torch.__version__ and record['transformers']==transformers.__version__
    result={}
    for shared in [False,True]:
        variant='shared' if shared else 'separate'
        emb=nn.Embedding(4,2,dtype=torch.float64)
        head=nn.Linear(2,4,bias=False,dtype=torch.float64)
        with torch.no_grad():
            emb.weight.copy_(torch.arange(8).reshape(4,2))
            if shared:
                head.weight=emb.weight
            else:
                head.weight.copy_(emb.weight)
        assert torch.equal(emb.weight,head.weight)
        toy=count(nn.ModuleDict({'embedding':emb,'head':head}),emb.weight,head.weight)
        with torch.no_grad():
            emb.weight[1,0]+=1
        toy.update(inputAfter=int(emb.weight[1,0]),outputAfter=int(head.weight[1,0]))
        assert toy['outputAfter']==(3 if shared else 2)
        runs=[]
        for proof in record['models']:
            f=CACHE/proof['repo'].split('/')[-1]
            assert digest(f/'config.json')==proof['files']['config.json'] and digest(f/'header.bin')==proof['header']
            spec=json.loads((f/'header.bin').read_bytes()[8:])
            spec.pop('__metadata__')
            with torch.device('meta'):
                cfg=transformers.Qwen2Config.from_json_file(f/'config.json')
                assert cfg.tie_word_embeddings is True
                cfg.tie_word_embeddings=shared
                model=transformers.Qwen2ForCausalLM(cfg)
                assert all(p.is_meta for p in model.parameters())
                assert {k:list(v.shape) for k,v in model.state_dict().items()}=={k:v['shape'] for k,v in spec.items()}
                actual=count(model,model.model.embed_tokens.weight,model.lm_head.weight)
                assert actual['named']==proof['stored']
                assert actual['unique']==(proof['unique'] if shared else proof['stored'])
                runs.append(actual)
        assert len(runs)==2 and runs[0]==runs[1]
        for obj in [toy,*runs]:
            assert obj['shared']==shared
            n=obj['rows']*obj['width']
            assert obj['unique']==obj['named']-n*int(shared)
        result[variant]=dict(toy=toy,qwen=runs[0])
    return (json.dumps(result,indent=2)+'\n').encode()


if __name__=='__main__':
    payload=replay()
    if sys.argv[1:]==['--create']:
        with OUT.open('xb') as file:
            file.write(payload)
    else:
        assert len(sys.argv)==1
    assert OUT.read_bytes()==payload
    print(digest(OUT))
