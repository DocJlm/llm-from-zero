"""Check the three project resource ledgers and the saved Lab122 redirect. No remote access."""
from collections import Counter
from datetime import datetime,timezone
from hashlib import sha256
from importlib import import_module
from io import BytesIO
from math import prod
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit,parse_qs
from zipfile import ZipFile
import json
import re
import subprocess
import sys
from part17_reader_zip import ROOT,HERE,digest,read,write

follow=import_module('reader-transfer-20270101-follow')
SELF=Path(__file__).resolve()
OUT=SELF.with_suffix('.json')
TIP='20eda3ff0430e28660850fa9ae6f04d3b92154a0'
A='labs/121-small-lm-project/'
B='labs/122-capability-project/'
C='labs/123-assistant-research/'
LOCK=B+'public-source-lock-v1.json'
SUMMARY='docs/zh-cn/resources/memory-ledger.md'
LOCK_SHA='c12e4e5f958743d5d32b5ca5134edb92f8ddf13106b3e9b21bb9045b6373f1bd'


def sha(b):return sha256(b).hexdigest()


def selected(raw):
    return sum((key+b'=') in raw for key in [b'Key-Pair-Id',b'Signature',b'Expires'])==3


def redirect(get,entries,repo):
    paths=sorted(p for p in entries if re.search(
        r'(?:^|/)[^/]*(?:[Ss]ource[-_][Ll]ock|[Tt]okenizer[-_][Ll]ock)[^/]*\.json$',p))
    oids=sorted({entries[k][1] for k in paths})
    batch=follow.git(repo,'cat-file','--batch',data=''.join(i+'\n' for i in oids).encode())
    stream=BytesIO(batch)
    seen={}
    for k in oids:
        key,typ,n=stream.readline().decode().split()
        assert key==k and typ=='blob'
        seen[key]=stream.read(int(n))
        assert stream.read(1)==b'\n'
    assert not stream.read() and len(paths)==114 and len(seen)==92
    all_bytes=sum(len(seen[entries[p][1]]) for p in paths)
    assert all_bytes==922488
    hits=[p for p in paths if selected(seen[entries[p][1]])]
    assert len(hits)==3 and all(p.startswith(B) and sha(get(p))==LOCK_SHA for p in hits)
    packages={}
    for path in sorted(k for k in entries if re.fullmatch('docs/public/labs/12[123]-[^/]+/[^/]+[.]zip',k)):
        blob=get(path)
        with ZipFile(BytesIO(blob)) as z:
            names=[]
            for member in z.infolist():
                b=z.read(member)
                if selected(b):
                    assert sha(b)==LOCK_SHA
                    names.append(member.filename)
            assert sorted(names)==(hits if path.startswith('docs/public/'+B) else [])
            packages[path]={'sha256':sha(blob),'positions':len(names),'entries':len(z.infolist())}
    assert len(packages)==6 and sum(r['positions'] for r in packages.values())==6
    original=json.loads(get(LOCK))
    item,=[t for t in original['tokenizer_files'] if t.get('final_url') and selected(t['final_url'].encode())]
    link=urlsplit(item['final_url'])
    q=parse_qs(link.query)
    assert link.scheme=='https' and link.hostname=='us.aws.cdn.hf.co'
    assert q['user_id']==q['X-Xet-Cas-Uid']==['public']
    expires=datetime.fromtimestamp(int(q['Expires'][0]),timezone.utc).isoformat()
    assert expires=='2026-10-20T17:29:45+00:00'
    names={t['filename']:t['sha256'] for t in original['tokenizer_files']}
    assets=ROOT/'.references/capability-project-public-v1/tokenizer'
    assert len(names)==4 and all(digest(assets/name)==value for name,value in names.items())
    result=[]
    with TemporaryDirectory(prefix='local-asset-check-',dir=ROOT/'.references') as folder:
        work=Path(folder)
        for f in ['public_protocol_v1.py','task_v1.py']:
            program=get(B+f)
            assert program==follow.git(ROOT,'show',follow.PIN+':'+B+f)
            (work/f).write_bytes(program)
        target=work/Path(LOCK).name
        command="""import sys,json
sys.path.insert(0,'.')
from public_protocol_v1 import verify_assets
try: print(json.dumps(verify_assets(sys.argv[1],weights=False)))
except ValueError as err:
    assert str(err)=='tokenizer/config asset identity'
    print('null')
"""
        for test in ['original','removed','wrong-hash']:
            data=json.loads(get(LOCK))
            if test!='original':
                for t in data['tokenizer_files']:t.pop('final_url',None)
            if test=='wrong-hash':data['tokenizer_files'][0]['sha256']='0'*64
            target.write_bytes(get(LOCK) if test=='original' else json.dumps(data,ensure_ascii=False).encode())
            if test!='original':assert not selected(target.read_bytes())
            checked=json.loads(subprocess.check_output(
                [sys.executable,'-I','-B','-X','utf8','-c',command,str(assets)],cwd=work))
            assert checked==(None if test=='wrong-hash' else names)
            result.append([test,checked is not None])
    assert not work.exists()
    return dict(paths=len(paths),objects=len(seen),bytes=all_bytes,hits=hits,packages=packages,expires=expires,
                outcomes=result,assets=names,recordsChanged=False,downloaded=False,weights=False)

def projects(get):
    load=lambda path:json.loads(get(path))
    ledger=get(SUMMARY).decode()
    profile=load(A+'profiles-v1.json')
    assert profile['architecture']['tied_input_output_embeddings']
    assert profile['architecture']['block_bias'] and profile['architecture']['ffn_multiplier']==4
    runs={}
    for name,spec in profile['profiles'].items():
        w=spec['width']
        params=(profile['tokenizer']['vocab_size']+spec['context'])*w+spec['layers']*(12*w*w+13*w)+2*w
        targets=prod(spec[k] for k in ['micro_batch_per_rank','world_size','context','accumulation'])
        assert spec['targets_per_update']==targets
        assert spec['target_presentations']==targets*spec['updates']
        runs[name]=[params,targets,spec['world_size']]
    assert runs['single_gpu_research']==[4870912,8192,1] and runs['four_gpu_research']==[4870912,8192,4]
    student=load(B+'contract-v1.json')['research']
    lock=load(LOCK)
    source,=[r for r in load('labs/24-qwen3/sources.json')['configs'] if r['model']=='Qwen3-0.6B']
    assert source['repository']==student['repository']==lock['repository']
    assert source['commit']==student['revision']==lock['revision']
    config=get('labs/24-qwen3/'+source['file'])
    assert sha(config)==source['sha256']
    d=json.loads(config)
    assert d['tie_word_embeddings'] and not d['attention_bias']
    w,f,h,L=[d[k] for k in ['hidden_size','intermediate_size','head_dim','num_hidden_layers']]
    q=h*d['num_attention_heads']
    k=h*d['num_key_value_heads']
    pairs=dict(q_proj=(w,q),k_proj=(w,k),v_proj=(w,k),o_proj=(q,w),gate_proj=(w,f),up_proj=(w,f),down_proj=(f,w))
    total=d['vocab_size']*w+L*(sum(prod(s) for s in pairs.values())+2*w+2*h)+w
    design=student['lora']
    assert set(design['targets'])==pairs.keys()
    adapter=L*design['rank']*sum(sum(s) for s in pairs.values())
    assert (total,adapter)==(student['expected_unique_parameters_from_config'],design['expected_trainable_parameters'])
    training=load(B+'public-contract-v1.json')['training']
    accumulations={}
    for size in training['world_sizes']:
        steps,remainder=divmod(training['global_batch'],training['microbatch_per_rank']*size)
        assert not remainder
        accumulations[str(size)]=steps
    assert accumulations=={'1':16,'2':8,'4':4,'8':2}
    base=C+'results/resource-design-v2/'
    for row in load(base+'manifest.json')['files']:
        content=get(base+row['path'])
        assert len(content)==row['bytes'] and sha(content)==row['sha256']
    report=load(base+'report.json')
    assert not report['actual_model_forward_calls'] and not report['CUDA_operations']
    tensors=load(base+'parameters.json')['parameters']
    assert all(row['meta'] and row['numel']==prod(row['shape']) for row in tensors)
    count=sum(row['numel'] for row in tensors)
    assert count==report['parameter_count']==2208985600
    spec=report['configuration']
    n=spec['max_observed_input_tokens']+spec['output_budget']
    cache=2*n*spec['layers']*spec['kv_heads']*spec['head_dim']*4
    assert cache==report['cases'][0]['kv_cache_element_bytes'] and report['cases'][0]['dtype']=='float32'
    sizes=[16*runs['single_gpu_research'][0],16*total,4*total+16*adapter,4*count,cache]
    assert sizes==[77934592,9536798720,2464940032,8835942400,79708160]
    assert all(str(n) in ledger for n in [*sizes,total,adapter,count,4*adapter])
    return dict(profiles=runs,adapter=adapter,base=total,accumulations=accumulations,metaTensors=len(tensors),
                parameters=count,positions=n,bytes=sizes,deviceTests=False)


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    follow.run.h.b.repo.last.shell()
    work=Path(sys.argv[1]).resolve(strict=True)
    _,repo=follow.base.reopen(work)
    assert read(work/'revision.json')['candidate']==TIP
    listing=follow.run.p.step.files(repo,TIP)
    hashes={}
    def get(path):
        raw=follow.git(repo,'show',TIP+':'+path)
        assert follow.m.scan.git_id('blob',raw)==listing[path][1]
        hashes[path]=sha(raw)
        return raw
    result=dict(program=digest(SELF),reader=TIP,projects=projects(get),redirect=redirect(get,listing,repo),inputs=hashes)
    if not OUT.exists():write(OUT,result)
    assert result==read(OUT)
    print(result['projects'],result['redirect']['outcomes'],flush=True)
