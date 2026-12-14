"""Compare immutable tensor headers, six small data windows and two uninitialized model structures."""
import json
import math
import os
from pathlib import Path
import re
import subprocess

os.environ['HF_HUB_OFFLINE']='1'
os.environ['USE_TF']='0'
import torch
import transformers
from jinja2.sandbox import SandboxedEnvironment
from systems_image_batch import ImageBatch
from systems_media_evidence import ROOT, blob, digest, read

REPO='datawhalechina/handy-ollama'
PRIOR='eb9bb7d8343a318d8cd31811d92152d90adf3af36e86e391e4f8dee2f2770823'
CACHE=ROOT/'.references'/Path(__file__).stem
NAMES=['lm_head.weight','model.embed_tokens.weight','model.layers.0.self_attn.q_proj.weight']
PINS={
    'Qwen1.5-0.5B':('8f445e3628f3500ee69f24e1303c9f10f5342a39',
                   '701966e6f2a40565760c147c3769642e40fe033da068a0abb671469cafa58c7b',
                   'db48c3d0471c1a813080ad8b4a2b9583e0305df8e2284aad3105ab8aa88c6662'),
    'Qwen1.5-0.5B-Chat':('4d14e384a4b037942bb3f3016665157c8bcb70ea',
                        '331de25b45b24f5f79040f15134f1772755ae9ff5c4397546b0a4a3899b3ceff',
                        '02be666e8eb634a193dd9b8f75805c28d13c576dbfb246f8d5b032bfba5ecadd'),
}


def model(name):
    path=CACHE/name
    rev,first,q=PINS[name]
    meta=read(path/'head.json')
    assert meta['id']=='Qwen/'+name and meta['sha']==rev
    entries={x['rfilename']:x for x in meta['siblings']}
    proof=dict(repo=meta['id'],revision=rev,metadata=digest((path/'head.json').read_bytes()),
               license_reported=meta['cardData']['license'],files={})
    for file in ['LICENSE','config.json','generation_config.json','tokenizer_config.json','README.md']:
        b=(path/file).read_bytes()
        assert blob(b)==entries[file]['blobId'] and len(b)==entries[file]['size']
        proof['files'][file]=digest(b)
    entry=entries['model.safetensors']
    data=(path/'header.bin').read_bytes()
    assert digest(data)=='818cda530f28f2030a2c243c36d766bd035516e05a9bc50a8670ae4c089cfdbd'
    assert len(data)==33000==8+int.from_bytes(data[:8],'little')
    spec=json.loads(data[8:])
    assert spec.pop('__metadata__')=={'format':'pt'} and len(spec)==291
    total=end=0
    for row in sorted(spec.values(),key=lambda v:v['data_offsets'][0]):
        start,stop=row['data_offsets']
        count=math.prod(row['shape'])
        assert row['dtype']=='BF16' and end==start and stop-start==count*2
        total+=count
        end=stop
    assert len(data)+end==entry['size']==1239173352 and total==meta['safetensors']['total']==619570176
    samples=[]
    for i,key in enumerate(NAMES):
        raw=(path/f'window-{i}.bin').read_bytes()
        a,b=spec[key]['data_offsets']
        assert len(raw)==4096 and len(raw)<=b-a and digest(raw)==(q if i==2 else first)
        samples.append(dict(name=key,start=len(data)+a,end_inclusive=len(data)+a+4095,sha256=digest(raw)))
    assert spec[NAMES[0]]['data_offsets']!=spec[NAMES[1]]['data_offsets']
    with torch.device('meta'):
        cfg=transformers.Qwen2Config.from_json_file(path/'config.json')
        net=transformers.Qwen2ForCausalLM(cfg)
        assert cfg.tie_word_embeddings and net.model.embed_tokens.weight is net.lm_head.weight
        assert {k:list(v.shape) for k,v in net.state_dict().items()}=={k:v['shape'] for k,v in spec.items()}
        assert all(p.is_meta for p in net.parameters())
        assert sum(w.numel() for w in net.state_dict().values())==total
        assert net.num_parameters()==total-151936*1024==463987712
    tpl=read(path/'tokenizer_config.json')['chat_template']
    build=SandboxedEnvironment().from_string(tpl)
    trials=[build.render(messages=msgs,add_generation_prompt=True) for msgs in (
            [dict(role='user',content='test')],[dict(role='system',content='x'),dict(role='user',content='test')])]
    generation=read(path/'generation_config.json')
    proof.update(header=digest(data),header_bytes=len(data),bytes=entry['size'],lfs_sha256_reported=entry['lfs']['sha256'],
                 keys=len(spec),stored=total,unique=net.num_parameters(),head_is_embedding=True,windows=samples,
                 eos=cfg.eos_token_id,generation_eos=generation['eos_token_id'],do_sample=generation['do_sample'],
                 prompts=[digest(t.encode()) for t in trials])
    return proof,trials


def examples(batch):
    imports,storage,gpu=[batch.document(r'docs/C3/'+str(i)+r'\. .*\.md') for i in (1,2,3)]
    s=imports.splitlines()
    assert 'Qwen/Qwen1.5-0.5B' in s[158] and s[190]=='hf download Qwen/Qwen1.5-0.5B'
    assert '--outfile Qwen_instruct_0.5b.gguf --outtype f16' in s[224]
    assert 'Qwen-0.5B.Q3_K_M.gguf' in s[29] and 'Qwen2-0.5B.Q3_K_M.gguf' in s[51]
    assert 'OLLAMA_MODELS' in storage and 'OLLAMA_GPU_LAYER' in gpu
    root=CACHE.parent/'handy-ollama-host-20261214'
    prior=read(ROOT/'research/manifests/handy-ollama-host-20261214.json')
    configs={}
    for tag,row in prior['evidence']['go']['versions'].items():
        raw=(root/tag/'config.go').read_bytes()
        assert digest(raw)==row['sha256']
        configs[tag]={k:bool(k.encode() in raw) for k in ['OLLAMA_GPU_LAYER','OLLAMA_MODELS','CUDA_VISIBLE_DEVICES']}
        assert list(configs[tag].values())==[False,True,True]
    script='\n'.join(gpu.splitlines()[70:110])+'\n'
    assert script.startswith('#!/bin/bash') and script.splitlines()[4].startswith('if[[')
    bash=os.environ.get('HANDY_AUDIT_BASH','C:/Program Files/Git/bin/bash.exe' if os.name=='nt' else 'bash')
    env={k:v for k,v in os.environ.items() if k.upper() not in {'BASH_ENV','ENV','SHELLOPTS','BASHOPTS'}}
    env['LC_ALL']='C'
    # Syntax check on stdin. Do not run the commands or load a profile.
    run=subprocess.run([bash,'--noprofile','--norc','-n'],input=script.encode(),env=env,capture_output=True)
    assert run.returncode==2 and b'line 5' in run.stderr and b'syntax error' in run.stderr
    return dict(config_keys=configs,script=digest(script.encode()),parse_only=True,
                bash=subprocess.check_output([bash,'--version'],env=env,text=True).splitlines()[0],
                exit=run.returncode,tutorial_line=75)


if __name__=='__main__':
    batch=ImageBatch(__file__,'handy-ollama-host-20261214',PRIOR,range(1034,1057),repo=REPO)
    base,chat=[model(k) for k in PINS]
    assert base[0]['lfs_sha256_reported']!=chat[0]['lfs_sha256_reported']
    assert base[1][0].replace('helpful assistant<','helpful assistant.<')==chat[1][0]!=base[1][0]
    assert base[1][1]==chat[1][1]
    assert [base[0]['eos'],chat[0]['eos']]==[151643,151645]
    result=dict(models=[base[0],chat[0]],tutorial=examples(batch),torch=torch.__version__,
                transformers=transformers.__version__,loaded_weights=False,computed_full_file_hash=False,
                header_request=[0,65535],retained_header=[0,32999],sample_bytes_each=4096)
    batch.finish(result,expected_unique=23)
