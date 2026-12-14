"""Test three fixed adapter configurations on meta and inspect two CPU-only input paths."""
import ast
from collections import Counter
from contextlib import redirect_stdout
from dataclasses import dataclass
from io import StringIO
import json
import os
from pathlib import Path
import sys
import textwrap
import warnings

from systems_image_batch import ImageBatch
from systems_media_evidence import ROOT, blob, digest, read

PRIOR='0c1aeaab0b966302c1339c9f5a68fb073fdaff0dc9746d615c9b6f4e58135511'
CACHE=ROOT/'.references'/Path(__file__).stem
WHEEL=ROOT/'.references/self-spatial-yi-20261214/peft-0.17.1-py3-none-any.whl'
SHA='3d129d64def3d74779c32a080d2567e5f7b674e77d546e3585138216d903f99e'
if not __debug__ or digest(WHEEL.read_bytes())!=SHA:
    raise RuntimeError('verify the PEFT wheel and use Python without -O')
os.environ['HF_HUB_OFFLINE']='1'
os.environ['USE_TF']='0'
sys.path.insert(0,str(WHEEL))

import torch
import peft
import transformers as hf

PINS={
    'Phi3':('microsoft/Phi-3-mini-4k-instruct','f39ac1d28e925b323eae81227eaba4464caced4e'),
    'Llama':('openbmb/MiniCPM5-1B','ac83f813ba7da263c51a9f3ec37c2072597e54af'),
    'GptOss':('openai/gpt-oss-20b','6cee5e81ee83917806bbde320786a8fb61efebee')
}


def fixed(key):
    repo,rev=PINS[key]
    path=CACHE/repo.split('/')[-1]
    head=read(path/'head.json')
    assert (head['id'],head['sha'])==(repo,rev)
    files={'config.json','model.safetensors.index.json'}
    if any(x['rfilename']=='LICENSE' for x in head['siblings']):
        files.add('LICENSE')
    proof=dict(repo=repo,pin=rev,metadata=digest((path/'head.json').read_bytes()),files={},
               license_reported=head['cardData']['license'])
    for f in sorted(files):
        row,=[x for x in head['siblings'] if x['rfilename']==f]
        buf=(path/f).read_bytes()
        assert len(buf)==row['size'] and blob(buf)==row['blobId']
        proof['files'][f]=digest(buf)
    cfg=getattr(hf,key+'Config').from_json_file(path/'config.json')
    assert cfg.architectures==[key+'ForCausalLM']
    return cfg,set(read(path/'model.safetensors.index.json')['weight_map']),proof


def options(code):
    call,=[n for n in ast.walk(ast.parse(code)) if isinstance(n,ast.Call) and ast.unparse(n.func)=='LoraConfig']
    out={k.arg:ast.literal_eval(k.value) for k in call.keywords if k.arg!='task_type'}
    for kw in call.keywords:
        if kw.arg=='task_type':
            assert ast.unparse(kw.value)=='TaskType.CAUSAL_LM'
            out[kw.arg]='CAUSAL_LM'
    return out


def section(page,i,j):
    return textwrap.dedent('\n'.join(page.splitlines()[i-1:j]))


def cache(cfg):
    assert (cfg.num_hidden_layers,cfg.num_key_value_heads,cfg.head_dim)==(24,2,128)
    one=cfg.num_hidden_layers*cfg.num_key_value_heads*cfg.head_dim*2
    rows=[]
    for n,sides,shown in [(504192,2,11.54),(251788,1,2.88)]:
        size=n*sides*one
        assert round(size/2**30,2)==shown
        rows.append(dict(slots=n,sides=sides,bytes=size,gib=size/2**30,gb=size/1e9))
    return dict(assumption='two bytes per K or V element, no metadata',per_token_pair=2*one,rows=rows)


def check(key,kwargs):
    cfg,keys,result=fixed(key)
    with torch.device('meta'), warnings.catch_warnings(record=True) as captured:
        warnings.simplefilter('always')
        model=getattr(hf,key+'ForCausalLM')(cfg)
        names=set(model.state_dict())
        assert all(p.is_meta for p in model.parameters())
        if key=='GptOss':
            fused={f'model.layers.{i}.mlp.experts.{proj}' for i in range(24)
                   for proj in ('gate_up_proj','down_proj')}
            assert names-keys==fused
            assert keys-names=={p+suffix for p in fused for suffix in ('_scales','_blocks')}
        else:
            assert names==keys
        base=model.num_parameters()
        adapter=peft.get_peft_model(model,peft.LoraConfig(**kwargs))
        assert all(p.is_meta for p in adapter.parameters())
        trainable,total=adapter.get_nb_trainable_parameters()
        assert base+trainable==total
        regular=adapter.base_model.targeted_module_names
        suffixes=Counter(k.split('.')[-1] for k in regular)
        targets=adapter.base_model.targeted_parameter_names
        parameters={k:v for k,v in adapter.named_parameters() if v.requires_grad}
        assert len(parameters)==2*(len(regular)+len(targets))
        experts=sum(v.numel() for k,v in parameters.items() if '.mlp.experts.' in k)
        samples={k:list(v.shape) for k,v in parameters.items() if '.layers.0.' in k}
        for layer in regular:
            module=adapter.base_model.model.get_submodule(layer)
            assert module.get_delta_weight('default').shape==module.get_base_layer().weight.shape
        shapes={}
        if key=='GptOss':
            for k,module in adapter.base_model.model.named_modules():
                if '.mlp.experts' in k and hasattr(module,'parameter_name'):
                    raw=getattr(module.get_base_layer(),module.parameter_name)
                    param=k.removesuffix('.base_layer')+'.'+module.parameter_name
                    assert module.get_delta_weight('default').shape==raw.shape
                    shapes[param]=list(raw.shape)
            assert set(shapes)==set(targets)=={'model.layers.'+k for k in kwargs['target_parameters']}
            assert len(targets)==6 and len(regular)==96 and experts==11059200
            assert trainable-experts==3981312
        elif key=='Phi3':
            assert suffixes=={'o_proj':32,'down_proj':32} and not targets
            assert (trainable,total)==(4456448,3825536000)
        else:
            assert suffixes==dict.fromkeys(kwargs['target_modules'],24) and not targets
            assert trainable==5603328
            result['cache']=cache(cfg)
    warnings_seen=sorted({str(w.message) for w in captured if 'Unsupported layer type' in str(w.message)})
    assert bool(warnings_seen)==(key=='GptOss')
    result.update(options=kwargs,base=base,stored=len(keys),in_memory=len(names),trainable=trainable,total=total,
                  modules=len(regular),types=suffixes,expert_shapes=shapes,expert_elements=experts,
                  layer0=samples,unsupported_layer=warnings_seen)
    return result


def collate(article):
    cls=section(article,167,176)
    assert 'batch = default_data_collator(features)' in cls
    ctx=dict(dataclass=dataclass,AutoTokenizer=object,default_data_collator=hf.default_data_collator)
    exec(cls,ctx)
    pack=ctx['CausalDataCollator'](None)
    def sample(ids,mask):
        return dict(input_ids=ids,attention_mask=mask)
    first=sample([4,5,6],[1,1,1])
    second=sample([7,8],[1,1])
    try:
        pack([first,second])
    except ValueError as exc:
        error=str(exc)
        assert 'sequence of length 3' in error
    else:
        raise AssertionError('unexpected stacking')
    padded=pack([first,sample([7,8,0],[1,1,0])])
    correct=padded['labels'].masked_fill(padded['attention_mask']==0,-100)
    assert padded['labels'].tolist()==[[4,5,6],[7,8,0]] and correct.tolist()==[[4,5,6],[7,8,-100]]
    return dict(ragged_error=error,manual_padding={k:v.tolist() for k,v in padded.items()},
                mask_padding_only=correct.tolist())


def messages(article):
    code=section(article,100,106)
    trials=[{},dict(hisroty=[]),dict(history=[]),dict(history=[['first','blue']])]
    results=[]
    with redirect_stdout(StringIO()):
        for x in trials:
            ctx=dict(json_post_list=dict(prompt='next',**x))
            exec(code,ctx)
            results.append(ctx['messages'])
    assert results==[[dict(role='user',content='next')]]*4
    return dict(trials=trials,messages=results)


def main():
    assert peft.__file__.startswith(str(WHEEL)) and peft.__version__=='0.17.1'
    batch=ImageBatch(__file__,'self-yuan-index-20261214',PRIOR,
                     [*range(917,926),*range(927,933),*range(934,941)])
    mini=json.loads(batch.document(r'models/minicpm5/03-.*\.ipynb'))['cells']
    phi=json.loads(batch.document(r'models/phi-3/.*\.ipynb'))['cells']
    article=batch.document(r'models/gpt-oss/4-.*\.md')
    phi_guide=batch.document(r'models/phi-3/01-.*\.md')
    standard=options(''.join(mini[17]['source']))
    assert standard==options(''.join(phi[16]['source']))
    log=''.join(''.join(o.get('text',[])) for o in phi[18]['outputs'])
    assert '4,456,448' in log and '3,825,536,000' in log
    models={k:check(k,standard if k!='GptOss' else options(section(article,112,125))) for k in PINS}
    evidence=dict(versions=dict(transformers=hf.__version__,torch=torch.__version__,peft=peft.__version__),
                  wheel_sha=SHA,models=models,collator=collate(article),history=messages(phi_guide),
                  loaded_weights=False,device='meta',forward=False,training=False)
    batch.finish(evidence,expected_unique=22)


if __name__=='__main__':
    main()
