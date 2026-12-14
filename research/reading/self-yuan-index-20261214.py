"""Reconcile the Yuan screenshots with the accompanying files. No training or inference."""
import ast
from decimal import Decimal
from importlib.metadata import version
from importlib.util import find_spec
import json
import math
from pathlib import Path
import re
import textwrap
from types import SimpleNamespace

import torch

from systems_image_batch import ImageBatch, SELF
from systems_media_evidence import ROOT, blob, digest, read, tree

PRIOR='b7f880b4a8aa144f75d46e550ca4d8efe03489a779ffced28f9ed04cd0ceff7e'
CACHE=ROOT/'.references'/Path(__file__).stem
TABLE=[860,861,862,863,867,868,869,870,871,872,878,879,880,881,885,886,887,888,
       889,890,891,892,895,896,897,899,900,905,912,913,914,916]


def selected(source,lo,hi):
    block=textwrap.dedent('\n'.join(source.splitlines()[lo-1:hi]))
    return compile(ast.parse(block),f'lines {lo}-{hi}','exec')


def logging_examples():
    # Only the pinned logging branch and the final rounding expression, on CPU.
    path=Path(find_spec('transformers').origin).parent/'trainer.py'
    raw=path.read_bytes()
    assert digest(raw)=='c3eac8fa28bda6330fd4dee131e7fe7d9bdc0fa35d9de944fce52cb97b379bab'
    txt=raw.decode('utf8')
    update=selected(txt,2676,2688)
    log=selected(txt,3205,3205)
    results=[]
    for k,value,enabled in [('tiny',.00001,True),('zero',0.,True),('nan',math.nan,True),
                            ('infinity',math.inf,True),('nan',math.nan,False),('finite',.75,True)]:
        state=SimpleNamespace(global_step=0)
        ctx=dict(torch=torch,is_torch_xla_available=lambda:False,
                 args=SimpleNamespace(logging_nan_inf_filter=enabled),tr_loss=torch.tensor(0.),
                 self=SimpleNamespace(state=state,_globalstep_last_logged=0),logs={})
        for _ in range(10):
            ctx['tr_loss_step']=torch.tensor(value)
            exec(update,ctx)
            state.global_step+=1
        ctx['tr_loss_scalar']=ctx['tr_loss'].item()
        exec(log,ctx)
        results.append(dict(example=k,filter=enabled,input_finite=math.isfinite(value),
                            sum=repr(ctx['tr_loss_scalar']),logged=repr(ctx['logs']['loss'])))
    assert [x['logged'] for x in results]==['0.0']*4+['nan','0.75']
    return dict(source=digest(raw),lines=[[2676,2688],[3205,3205]],steps=10,
                transformers=version('transformers'),torch=torch.__version__,results=results)


def official(name,pin,files):
    root=CACHE/name
    meta=read(root/'head.json')
    assert meta['sha']==pin and meta['id']=='IEITYuan/'+name
    proof=dict(repo=meta['id'],revision=pin,license_reported=meta['cardData']['license'],
               metadata=digest((root/'head.json').read_bytes()),files={})
    for file in ['config.json','configuration_yuan.py',*files]:
        row,=[r for r in meta['siblings'] if r['rfilename']==file]
        raw=(root/file).read_bytes()
        assert row['blobId']==blob(raw) and row['size']==len(raw)
        proof['files'][file]=digest(raw)
    return proof,read(root/'config.json'),root


def moe():
    proof,cfg,root=official('Yuan2-M32-hf','3f5371ba89e7468ea91a7d596371f8e4c6a63003',
                            ['yuan_moe_hf_model.py','pytorch_model.bin.index.json'])
    settings=cfg['moe_config']
    n,k,norm=[settings[key] for key in ['moe_num_experts','moe_top_k','norm_topk_prob']]
    assert (cfg['num_hidden_layers'],n,k,norm)==(24,32,2,True)
    tensors=read(root/'pytorch_model.bin.index.json')['weight_map']
    experts={f'model.layers.{i}.mlp.experts.{e}.w{j}.weight'
             for i in range(24) for e in range(n) for j in (1,2)}
    assert len(tensors)==1875 and experts=={t for t in tensors if '.experts.' in t}
    raw=(root/'yuan_moe_hf_model.py').read_bytes()
    assert digest(raw)=='08af3f3b45049519e0176d44f6ccfce9550cbfdffc2bee7c254ab0adeae17048'
    # Reproduce the two pictured scores. Split the unused mass evenly for an artificial 32-way example.
    probs=torch.tensor([[.25/30,.45,.30]+[.25/30]*29])
    ctx=dict(torch=torch,F=torch.nn.functional,router_logits=probs.log(),
             self=SimpleNamespace(top_k=k,norm_topk_prob=norm))
    exec(selected(raw.decode('utf-8-sig'),639,642),ctx)
    chosen=ctx['selected_experts'].tolist()[0]
    values=ctx['routing_weights']
    assert chosen==[1,2]
    torch.testing.assert_close(values,torch.tensor([[.6,.4]]))
    proof.update(operators=[639,642],keys=len(tensors),expert_keys=len(experts),
                 artificial_probs=probs[0].tolist(),zero_based=chosen,weights=values[0].tolist())
    return proof


def dense():
    proof,cfg,root=official('Yuan2-2B-Mars-hf','51a00771cf84f2ba7b0c82e4cafcd61f13e3dfe9',
                            ['yuan_hf_model.py','LICENSE'])
    raw=(root/'yuan_hf_model.py').read_bytes()
    assert digest(raw)=='e6784264e8515ddcec28692b20470cad7c55e3f02732c9a2de3881912ae0c397'
    assert 'use_shareqk' not in cfg and 'use_shareqk' not in (root/'configuration_yuan.py').read_text('utf8')
    assert 'self.use_shareqk=False' in raw.decode('utf8')
    d,h,layers=(cfg[x] for x in ['hidden_size','intermediate_size','num_hidden_layers'])
    total=8*layers*(4*2*d+3*(d+h))
    assert total==9043968
    proof.update(projection_lines=[261,262,263,292,293,301,302],rank8_estimate=total)
    return proof


def source(cell):
    return ''.join(cell['source'])


def results(cell):
    return ''.join(''.join(o.get('text',o.get('data',{}).get('text/plain',[]))) for o in cell['outputs'])


def training(batch,precision):
    nb=batch.document(r'models/Yuan2\.0/05-.*-'+precision+r'\.ipynb')
    q=json.loads(nb)['cells']
    args,train,infer=(22,24,26) if precision=='bf16' else (24,26,28)
    assert '../dataset/huanhuan-100.json' in source(q[4])
    assert 'ds[:2]' in source(q[5])
    saved=ast.literal_eval(results(q[5]))
    records=json.loads(batch.document(r'dataset/huanhuan-100\.json'))
    assert len(records)==100
    assert [v['instruction'] for v in records[:2]]!=saved['instruction']
    assert saved['instruction'][1] not in {x['instruction'] for x in records}
    config=ast.parse(source(q[args])).body[0].value
    settings={x.arg:ast.literal_eval(x.value) for x in config.keywords}
    assert [settings[k] for k in ['per_device_train_batch_size','gradient_accumulation_steps',
                                  'num_train_epochs','logging_steps','save_steps']]==[4,1,3,10,10]
    assert not settings.get('bf16') and bool(settings.get('fp16'))==(precision=='fp16')
    if precision=='fp16':
        assert 'p.requires_grad' in source(q[21]) and 'to(torch.float32)' in source(q[21])
        assert results(q[21]).strip()==results(q[22]).strip()=='torch.float16'
    assert '9,043,968' in results(q[19])
    dtype='torch.float16' if precision=='fp16' else 'torch.bfloat16'
    assert dtype in source(q[13]) and results(q[15]).strip()==results(q[20]).strip()==dtype
    assert 'checkpoint-70' in source(q[infer]) and 'torch_dtype=torch.bfloat16' in source(q[infer])
    assert saved['instruction'][0]+'<sep>' in source(q[infer])
    assert results(q[infer]).strip()==saved['output'][0]+'<eod>'
    html,=[''.join(o['data']['text/html']) for o in q[train]['outputs'] if 'text/html'in o.get('data',{})]
    flat=' '.join(re.sub(r'<[^>]*>',' ',html).split())
    rows=[(int(k),v) for k,v in re.findall(r'\b(\d+) (\d+\.\d{6})\b',flat)]
    assert [k for k,_ in rows]==list(range(10,71,10))
    report=re.search(r'TrainOutput\(global_step=(\d+), training_loss=([\d.]+)',results(q[train]))
    assert int(report[1])==75 and Decimal(report[2])>0
    return dict(settings=settings,base=dtype,reload='torch.bfloat16',reused_first_pair=True,
                saved_first_two_differ=True,log=rows,steps=75,summary=report[2])


def contrast(batch):
    bf,fp=(training(batch,k) for k in ['bf16','fp16'])
    # Manual transcriptions of image rows 889 and 891. Keep separate from both notebooks.
    images={889:['2.861700']+['0.000000']*6,
            891:['3.930300','0.940300','0.067400','0.000100']+['0.000000']*3}
    diff={i:[k for (k,v),x in zip(fp['log'],r,strict=True) if v!=x] for i,r in images.items()}
    assert diff=={889:[10,20,30,40],891:[10,20,30]}
    return dict(bf16=bf,fp16=fp,screens=images,different_from_fp16=diff)


def web_examples(batch):
    ui=[]
    for name,key,v in [('Yuan2.0-M32','max_new_tokens',256),
                       ('Yuan2.0','max_length',4000),('bilibili_Index-1.9B','max_new_tokens',512)]:
        page=batch.document('models/'+re.escape(name)+r'/03-.*\.md')
        slider,=[i for i,s in enumerate(page.splitlines(),1) if 'st.slider("max_length", 0, 1024, 512' in s]
        (line,code),=[(i,s) for i,s in enumerate(page.splitlines(),1) if 'model.generate(' in s]
        node=ast.parse(code.strip()).body[0].value
        arg,=[kw.value for kw in node.keywords if kw.arg==key]
        assert isinstance(arg,ast.Constant) and arg.value==v
        ui.append(dict(name=name,slider=slider,generate=line,keyword=key,value=v))
    q=json.loads(batch.document(r'models/Yuan2\.0/04-.*\.ipynb'))['cells']
    first=json.loads(results(q[11]))['text'][0]
    other=json.loads(results(q[16]))
    prompt,=ast.literal_eval(ast.parse(source(q[8])).body[0].value)[:1]
    assert first==prompt+other['choices'][0]['text']
    usage=other['usage']
    assert usage['total_tokens']==usage['prompt_tokens']+usage['completion_tokens']==39
    assert re.search(r'\breturn\s*\}',results(q[8]))
    page=batch.document(r'models/bilibili_Index-1\.9B/01-.*\.md')
    code=selected(page,96,108)
    probes=[]
    for history in [None,[],[['q','a']]]:
        payload={'prompt':'next'}
        if history is not None:
            payload['history']=history
        ctx=dict(json_post_list=payload)
        try:
            exec(code,ctx)
        except TypeError:
            assert history is None
            probes.append('TypeError')
        else:
            probes.append([x['role'] for x in ctx['model_input']])
    assert probes==['TypeError',['user'],['user','assistant','user']]
    return dict(sliders=ui,usage=usage,native_includes_prompt=True,unfinished_return=True,
                index_history_omitted_empty_pair=probes)


def links(batch):
    found={}
    for model,ids in [('Yuan2.0-M32',[870,871,872]),('Yuan2.0',[896,897])]:
        text=batch.document('models/'+re.escape(model)+r'/README\.md')
        for i in ids:
            file=batch.corpus.media[i]['path']
            j,=[n for n,line in enumerate(text.splitlines(),1) if '<img src=images/'+Path(file).name+' >' in line]
            found[i]=j
    vllm=batch.document(r'models/Yuan2\.0/04-.*\.md')
    broken=[]
    for no,s in enumerate(vllm.splitlines(),1):
        if re.search(r'!\[\]\(images/05-[01]\.png\)',s):
            rel='models/Yuan2.0/'+s.split('(')[1].split(')')[0]
            assert rel not in tree(SELF)[1]
            broken.append([no,rel])
    assert len(broken)==2
    return dict(unquoted_html=found,unresolved_upstream=broken,unassigned=[887,888])


if __name__=='__main__':
    batch=ImageBatch(__file__,'self-spatial-yi-20261214',PRIOR,TABLE)
    data=dict(links=links(batch),web=web_examples(batch),notebooks=contrast(batch),
              mars=dense(),mixture=moe(),logging=logging_examples(),trained=False,loaded_weights=False)
    batch.finish(data,expected_unique=30)
