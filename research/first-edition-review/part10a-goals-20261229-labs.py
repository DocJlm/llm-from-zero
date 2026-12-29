"""Check 1001/1003 in the reader package and decompose the frozen test losses by answer."""
import contextlib
from hashlib import sha256
from importlib import import_module
from io import BytesIO,StringIO
import json
import math
import os
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import torch

replay=import_module('part10-replay-20261229')
SELF=Path(__file__).resolve()
ROOT=replay.ROOT
SHA=replay.sha
OUT=SELF.with_suffix('.json')
WIDGET=ROOT/'docs/.vitepress/theme/data/sft-answers.json'
PAGES=[ROOT/'docs/zh-cn/course/10-finetuning'/(name+'.md') for name in
       ('choosing-adaptation','chat-templates-and-labels','small-sft-training')]
SMALL='docs/public/labs/shift-reload/shift-reload.zip'
LABELS='8a829d92b42af270123fb0264c43a8c0f21c32a679c735bf2f525911424499e6'
NAMES=['shared_expanded_step0','selected_full_sequence','selected_assistant_only']


def expand(files,root):
    for name,b in files.items():
        p=(root/name).resolve()
        assert p.is_relative_to(root)
        p.parent.mkdir(parents=True,exist_ok=True)
        with p.open('xb') as f:
            f.write(b)


def boundaries(base):
    import subprocess
    raw=replay.git('show','HEAD:'+SMALL)
    assert SHA(raw)==LABELS
    root=base/'shift'
    with ZipFile(BytesIO(raw)) as z:
        assert len(z.namelist())==12 and z.testzip() is None
        expand({p.removeprefix('shift-reload/'):z.read(p) for p in z.namelist()},root)
    driver=root/'labs/53-low-rank-adaptation/verify_boundaries.py'
    rows=[]
    for width in range(1,6):
        args=['--width',str(width)] if width<5 else ['--labs']
        obj=json.loads(subprocess.check_output([sys.executable,'-B','-X','utf8',str(driver),*args],cwd=root))
        assert obj['no_prompt']['before']==1 and obj['no_prompt']['after']==0
        assert obj['with_prompt']['after']==1 and obj['sequence']['after']==[0,0,1,2,2][width-1]
        rows.append(obj['sequence']['scored'])
    assert obj['fixtures']['targets']=={'single':52,'double':113} and obj['fixtures']['double_by_turn']==[57,56]
    return dict(path=SMALL,sha256=LABELS,bytes=len(raw)),rows


def examples():
    runs=[]
    for i in [0,2]:
        codes=re.findall(r'^```python\n(.*?)^```',PAGES[i].read_text('utf8'),re.M|re.S)
        for j,code in enumerate(codes):
            scope={}
            buf=StringIO()
            with contextlib.redirect_stdout(buf):
                exec(compile(code,PAGES[i].name,'exec'),scope)
            lines=buf.getvalue().splitlines()
            runs.append(dict(lesson=i+1001,block=j,source=SHA(code.encode()),stdout=lines))
            if i==0:
                assert lines==[['1/15 -1/10'],['0.36','0.34055','0.986735','0.20433'],['3600 14400 45']][j]
            elif j==0:
                assert scope['row']['assistant_only']==[-100]*12+[182,159,5,285]
            else:
                assert tuple(scope['inputs'].shape)==(4,18) and tuple(scope['logits'].shape)==(4,18,325)
                assert scope['indices']==[12,0,2,4]
                assert int(scope['count'])==20 and int((scope['inputs']!=0).sum())==65
                loss,norm=map(float,lines[1].split())
                assert abs(loss-5.248025509390634)<1e-12 and abs(norm-7.377941496826857)<1e-12
                state=scope['trainer'].model.state_dict()
                actual=scope['lab'].Trainer('assistant_only')
                actual.start()
                actual.train_until(1)
                assert all(torch.equal(v,actual.model.state_dict()[k]) for k,v in state.items())
    assert len(runs)==5
    return runs


def reductions():
    w=torch.tensor(math.log(2/3),dtype=torch.float64,requires_grad=True)
    def ce(target,count):
        return torch.nn.functional.binary_cross_entropy_with_logits(
            w.expand(count),torch.full((count,),float(target),dtype=w.dtype))
    results=[]
    for size in [2,4]:
        a,b=ce(1,2),ce(0,size)
        d=[torch.autograd.grad(loss,w,retain_graph=True)[0].item()
           for loss in [(2*a+size*b)/(2+size),(a+b)/2]]
        assert abs(d[0]-(.4-2/(2+size)))<1e-14 and abs(d[1]+.1)<1e-14
        results.append(d)
    return results


def audit_training(lab):
    history={}
    traces={}
    for name,k in [('full',100),('assistant',40)]:
        data=json.loads((lab.HERE/f'outputs/{name}-v1/report.json').read_bytes())
        hist=data['history']
        assert len(hist)==240
        history[name]=[r['sample_indices'] for r in hist]
        for epoch in range(40):
            assert sorted(sum(history[name][epoch*6:epoch*6+6],[]))==list(range(24))
        traces[name]=[[x['step'],x['train']['mean_nll'],x['validation']['mean_nll']]
                      for x in data['evaluations_common_assistant']]
        assert [r[0] for r in traces[name]]==list(range(0,241,20))
        assert min(traces[name],key=lambda x:x[-1])[0]==k
    assert history['full']==history['assistant']
    page=PAGES[2].read_text('utf8')
    for x,y in zip(*traces.values(),strict=True):
        values=['%.6f'%n for n in x[1:]+y[1:]]
        assert f"| {x[0]} | "+' | '.join(values)+' |' in page.replace('**','')
    return dict(points=traces,steps83to85=history['full'][82:85])


def board():
    import train as lab
    import verify_saved as check
    base=lab.HERE/'outputs/comparison-v2'
    raw=(base/'report.json').read_bytes()
    report=json.loads(raw)
    assert report['selected_steps']==dict(zip(NAMES,[0,100,40]))
    data=json.loads((lab.HERE/'data/dialogues.json').read_bytes())
    vocab=json.loads((lab.HERE/'vocabulary.json').read_bytes())
    rows=check.reconstruct(data,vocab)
    messages={r['id']:r['messages'] for r in data['examples']}
    states=[lab.load_pt(base/(name+'.pt')) for name in NAMES]
    start=lab.load_pt(lab.BASE)
    for k,t in start['model'].items():
        assert torch.equal(t,states[0]['model'][k][:len(t)])
    assert sum(t.numel() for t in states[0]['model'].values())==47296
    forward,_=check.load_inherited_forward()
    examples=[]
    for split,counts in [('train',[24,36,526,165]),('validation',[8,12,182,62]),('test',[8,12,160,45])]:
        chosen=[r for r in rows if r['split']==split]
        assert [len(chosen),*[sum(len(r[key]) for r in chosen) for key in ('answers','inputs','scored')]]==counts
    for row in chosen:
        inputs=torch.tensor([row['inputs']])
        logits=[forward(inputs,s['model'],s['model_config'])[0] for s in states]
        for a in row['answers']:
            results=[]
            m=a['message_index']
            question=messages[row['id']][m-1]['content']
            for i,name in enumerate(NAMES):
                actual=report['new_task'][name]['test']['generation']['records'][len(examples)]
                assert (actual['conversation'],actual['message_index'])==(row['id'],m)
                assert a['prompt']==actual['prompt_ids'] and a['gold']==actual['reference_mapped_ids']
                assert a['raw']==actual['reference_original_string'] and not actual['raw_string_exact_match']
                values=[]
                for j,token in enumerate(a['gold'],len(a['prompt'])-1):
                    assert (j,token) in row['scored']
                    values.append(check.nll(logits[i][j].tolist(),token))
                assert logits[i][len(a['prompt'])-1].argmax().item()==actual['new_token_ids'][0]
                results.append(dict(text=actual['decoded_content'],stop=actual['stopped_on_EOT'],
                                    invalid=actual['invalid_protocol_or_UNK_content'],nll=values))
            examples.append(dict(question=question,reference=a['raw'],targets=a['gold'],
                                 turn='单轮' if len(row['answers'])==1 else ('双轮第一问' if m==1 else '双轮第二问'),
                                 missing=''.join(c for c in a['raw'] if c not in vocab),models=results))
    assert len(examples)==12
    for i,name in enumerate(NAMES):
        scores=report['new_task'][name]['test']['assistant_NLL']
        for field,part in [('content',slice(-1)),('eot',slice(-1,None))]:
            ns=[v for r in examples for v in r['models'][i]['nll'][part]]
            assert len(ns)==scores[field+'_targets']
            assert abs(math.fsum(ns)-scores[field+'_nll_sum'])<1e-11
    for r in examples:
        outputs=['〈空〉' if not s['text'] else s['text'] for s in r['models'][1:]]
        assert '| '+r['reference']+' | '+' | '.join(outputs)+' |' in PAGES[2].read_text('utf8').replace(chr(96),'')
    cases=[]
    for group in ['all','known','missing']:
        subset=[r for r in examples if group=='all' or bool(r['missing'])==(group=='missing')]
        assert len(subset)==(12 if group=='all' else 6)
        for label,part in [('all',slice(None)),('content',slice(-1)),('end',slice(-1,None))]:
            values=[]
            for i in range(3):
                terms=[v for r in subset for v in r['models'][i]['nll'][part]]
                values.append(f'{math.fsum(terms)/len(terms):.6f}')
            cases.append([group,label,len(terms),values])
    return dict(answers=examples,report=SHA(raw)),dict(scores=cases,training=audit_training(lab))


def main():
    assert __debug__ and sys.version_info[:3]==(3,12,10) and torch.__version__=='2.8.0+cpu'
    torch.set_num_threads(1)
    old,files=replay.frozen()
    replay.verify(replay.json.loads(replay.OUT.read_bytes()),old)
    tok=SELF.with_name(SELF.name.replace('-labs.py','-tokens.json'))
    pages={p.relative_to(ROOT).as_posix():SHA(p.read_bytes()) for p in PAGES}
    assert SHA(PAGES[1].read_bytes())==json.loads(tok.read_bytes())['page']
    with TemporaryDirectory(prefix='sft10-') as tmp:
        base=Path(tmp).resolve()
        other,positions=boundaries(base)
        root=base/'package'
        expand(files,root)
        with contextlib.chdir(root):
            runs=examples()
            with torch.no_grad():
                data,checks=board()
    assert not base.exists()
    archive=dict(path=replay.BUNDLE,sha256=replay.LOCK,bytes=len(replay.git('show','HEAD:'+replay.BUNDLE)))
    result=dict(pages=pages,driver=SHA(SELF.read_bytes()),python=sys.version.split()[0],torch=str(torch.__version__),
                archive=archive,extra=other,listings=runs,positions=positions,tokenizer=SHA(tok.read_bytes()),
                reductions=reductions(),released=True,cases=data,**checks)
    print(checks['scores'],checks['training']['steps83to85'])
    if '--record' in sys.argv:
        for path,obj in [(WIDGET,data),(OUT,result)]:
            with path.open('x',encoding='utf8',newline='\n') as f:
                f.write(json.dumps(obj,ensure_ascii=False,indent=2)+'\n')
    assert result==json.loads(OUT.read_bytes()) and data==json.loads(WIDGET.read_bytes())


if __name__=='__main__':
    main()
