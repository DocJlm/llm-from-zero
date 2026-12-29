"""Reproduce both Part VIII downloads from Git and check all six pages in temporary directories."""
from hashlib import sha256
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from collections import Counter
import argparse
import json
import re
import math
import subprocess
import sys
import unicodedata
import torch
from part17_reader_zip import ROOT, HERE, read, digest, write

SELF=Path(__file__).resolve()
base=import_module('part08-replay')
main=read(HERE/'part08-bundle.json')
extra='docs/public/labs/parallel-pairs/parallel-pairs.zip'
texts=ROOT/'docs/.vitepress/theme/data/dedup-pair-texts.json'
mixture=ROOT/'docs/.vitepress/theme/data/mixture-draws.json'

from itertools import groupby
def subset(z,d,b):
    pairs={r['id']:r['text'] for r in d['cleaned'] if r['id'] in ('r07','r08','r01','r09','r05','r06')}
    assert len(pairs)==6
    documents={r['id']:{'domain':r['domain'],'text':r['text']} for r in b['documents']}
    streams={}
    data={'documents':documents,'draws':{}}
    for sample in b['sampling']:
        key=sample['plan']['name']
        member,=[s for s in z.namelist() if s.endswith('/'+key+'-events.jsonl')]
        events=list(map(json.loads,z.read(member).splitlines()))
        assert [t['index'] for t in events]==list(range(256))
        streams[key]=events
        order=[]
        for draw,batch in groupby(events,key=lambda x:x['draw']):
            batch=list(batch)
            doc=batch[0]['id']
            assert draw==len(order)+1 and all(t['id']==doc for t in batch)
            assert [e['target_offset'] for e in batch]==list(range(len(batch)))
            limit=len(documents[doc]['text'])+1
            assert len(batch)==limit or (batch[-1]['index']==255 and len(batch)<limit)
            order.append(doc)
        data['draws'][key]=order
    return pairs,data,streams


def verify_files(tmp, name, expected):
    path=tmp/Path(name).name
    path.write_bytes(subprocess.check_output(['git','show','HEAD:'+name],cwd=ROOT))
    assert digest(path)==expected
    with ZipFile(path) as z:
        assert len(set(z.namelist()))==len(z.namelist()) and z.testzip() is None
        assert all((tmp/p).resolve().is_relative_to(tmp) for p in z.namelist())
        if name==main['path']:
            base.verify_files(main,path)
        for item in z.namelist():
            source=item.removeprefix('data-pretraining/')
            if source!='START.txt':
                assert z.read(item)==subprocess.check_output(['git','show','HEAD:'+source],cwd=ROOT),source
        z.extractall(tmp)
        return dict(path=name,sha256=expected,bytes=path.stat().st_size,members=len(z.namelist()))


def version_check(folder,other):
    lab=folder/'labs/34-data-pipeline'
    old=lab/'outputs/formal-20260920'
    new=folder/'different-ucd'
    base.run(other,lab/'pipeline.py',folder,'--output',new)
    same=['details.json','train.jsonl','validation.jsonl','test.jsonl']
    for name in same:
        assert (old/name).read_bytes()==(new/name).read_bytes()
    changes={}
    for name,expected in [('report.json',{'python','unicode_version'}),('sha256.json',{'report.json'})]:
        r,s=read(old/name),read(new/name)
        assert r.keys()==s.keys()
        changes[name]={k:[r[k],s[k]] for k in r if r[k]!=s[k]}
        assert changes[name].keys()==expected
    assert changes['report.json']['unicode_version']==['15.0.0','15.1.0']
    assert changes['sha256.json']['report.json']==[digest(p/'report.json') for p in (old,new)]
    rejected=subprocess.run([other,'-B','-X','utf8',lab/'verify_saved.py'],cwd=folder,
                            capture_output=True,encoding='utf8',timeout=120)
    assert rejected.returncode and 'AssertionError: report.json' in rejected.stderr
    return dict(identical=same,changes=changes,rejected='report.json')


def pairs(tmp,other):
    lab=tmp/'labs/34-data-pipeline/parallel'
    demo=json.loads(base.run(other,lab/'pairs.py',tmp).stdout)
    assert demo==read(lab/'results.json')['cards']
    assert base.run(other,lab/'pairs.py',tmp,'--check').stdout.startswith('OK:')
    test=base.run(other,Path('-m'),tmp,'unittest','discover','-s',lab)
    assert test.stderr.strip().endswith('OK')
    scores=[[row[k] for k in ('word','label','id')] for row in
            [demo['position'],*demo['same_words'],demo['by_id']]]
    assert scores[3]==[6,6,4] and scores[5]==scores[-1]==[6,6,6]
    return dict(tests=int(re.search(r'Ran (\d+) tests?',test.stderr)[1]),scores=scores)


def provenance(d):
    audit={row['id']:row for row in d['audit']}
    assert len(audit)==22 and len(d['comparisons'])==105
    for key in ['r01','r02']:
        r=audit[key]
        assert r['raw_sha256'].startswith('aeab91fe') and r['clean_sha256'].startswith('e4a42bed')
        assert r['representative']=='r01' and [s['operation'] for s in r['steps']]==['normalize_newlines','drop_exact_line']
    assert audit['r01']['split_component']==['r01','r02'] and audit['r01']['split']=='validation'
    split=[[k,audit[k]['bucket'],audit[k]['split']] for k in ('r05','r06','r17','r18')]
    assert [x[1] for x in split]==[5,8,8,8] and [x[2] for x in split]==['train']+['validation']*3
    assert audit['r17']['source_group']==audit['r18']['source_group']=='notebook-A'
    counts=[]
    for a,b in [('r07','r08'),('r01','r09'),('r05','r06')]:
        item,=[x for x in d['comparisons'] if x['left']==a and x['right']==b]
        counts.append([item['intersection'],item['union']])
    assert counts==[[43,48],[31,39],[1,75]]
    return dict(split=split,counts=counts)


def budgets(b,streams):
    assert all(r['resume_exact'] for r in b['sampling'])
    spans={}
    for key,events in streams.items():
        seen=set()
        counts=Counter()
        rows=[]
        for n,r in enumerate(events,1):
            slot=(r['id'],r['target_offset'])
            fresh=slot not in seen
            seen.add(slot)
            counts[r['domain']]+=1
            if n in (1,77,78,194,256):
                rows.append([n,*slot,fresh,len(seen),*[counts[k] for k in ('concept','code','qa')]])
        spans[key]=rows
    assert [x[4] for x in spans['desired_tokens']]==[1,64,65,99,124]
    assert spans['power_tokens'][2][1:5]==['c02',2,False,75]
    assert spans['desired_tokens'][2][1:5]==['c01',5,True,65]
    return spans


def mask_check(pages):
    page=ROOT/'docs/zh-cn/course/08-data-pretraining/sequence-packing.md'
    code=re.findall(r'^`{3}python\n(.*?)^`{3}',page.read_text('utf8'),re.M|re.S)[1]
    assert pages[3]['runs'][1]['stdout'].splitlines()[3]=='[3]'
    rows=[]
    for labels in ([0,0,0,1,1],[0,0,0,0,0]):
        variant=code.replace('0, 0, 0, 1, 1, 1, -1, -1',', '.join(map(str,labels)))
        assert variant!=code
        output=base.run(sys.executable,Path('-c'),ROOT,variant).stdout.splitlines()
        rows.append(json.loads(output[3]))
    assert rows==[[3],[0,1,2,3]]
    return rows


def update_check(c):
    moves=[]
    for g in (4.,2.):
        w=torch.nn.Parameter(torch.tensor(0.,dtype=torch.float64))
        opt=torch.optim.AdamW([w],lr=.1,weight_decay=0.,eps=1e-8,foreach=False)
        w.grad=torch.tensor(g,dtype=torch.float64)
        opt.step()
        moves.append(abs(w.item()))
        assert abs(moves[-1]-.1*g/(g+1e-8))<1e-14
    count=0
    for run in c['runs']:
        for step,row in enumerate(run['history'],1):
            count+=1
            assert row['step']==step and row['valid_targets']==32 and row['micro_counts']==[7,7,7,7,4]
            assert math.isclose(row['relative_update_norm'],row['update_norm']/row['parameter_norm_before'],rel_tol=1e-6)
            if run['stage']=='stability':
                factor=step/5 if step<=5 else (1 if step<=20 else 1-.9*(step-20)/20)
                assert math.isclose(row['learning_rate'],run['peak_lr']*factor)
    assert count==560
    for offset in [0,5]:
        ref,stress,start,new,replay=c['runs'][offset:offset+5]
        assert new['parent']==replay['parent'] and new['parent']['model_tensor_sha256']==start['final_model_tensor_sha256']
        assert new['resume_exact'] and replay['resume_exact']
        for j,k in zip(ref['history'],stress['history'],strict=True):
            assert j['selected']==k['selected']
        for j,k in zip(new['history'],replay['history'],strict=True):
            assert j['candidate_indices']==k['candidate_indices']
            for r,new_count in [(j,32),(k,16)]:
                for kind,n in [('new',new_count),('old',32-new_count)]:
                    assert [v['index'] for v in r['selected'] if v['domain']==kind]==r['candidate_indices'][kind][:n]
    pressure=c['runs'][1]['history'][1]
    assert round(pressure['relative_update_norm'],6)==.609075
    old=c['runs'][3]['last_evaluation']['old_development']
    lost=old['nll_sum']-old['known_nll_sum']
    assert old['unknown_targets']==1 and round(lost,6)==5.738027
    return dict(adam=moves,steps=count,resumeBranches=4,second=pressure['relative_update_norm'],unknown=lost)


def verify(tmp,patch,other):
    files=[verify_files(tmp,main['path'],main['sha256']),
           verify_files(tmp,extra,'b0734a95f37bc2e552b6e5493b71966e58052137b9d17811c2d8d601a303500b')]
    folder=tmp/'data-pretraining'
    p=folder/'labs'
    d=read(p/'34-data-pipeline/outputs/formal-20260920/details.json')
    b=read(p/'37-data-mixture-packing/outputs/cpu-float64-20260920/report.json')
    c=read(p/'39-pretraining-stability/outputs/cpu-two-backends-20260920/report.json')
    with ZipFile(tmp/'data-pretraining.zip') as z:
        rows,orders,streams=subset(z,d,b)
    assert rows==read(texts) and orders==read(mixture)
    updates=update_check(c)
    cards=pairs(tmp,other)
    checks=provenance(d)
    table=budgets(b,streams)
    cross=version_check(folder,other)
    print('additional checks',updates,cards['tests'],cross['changes']['report.json'],flush=True)
    old=read(HERE/'part08-replay.json')
    pages=base.listings(folder)
    assert [len(r['runs']) for r in pages]==[2,3,2,3,2,2]
    for row,prior in zip(pages,old['pages'],strict=True):
        assert row['number']==prior['number']
        assert [s['stdout'] for s in row['runs']]==[s['stdout'] for s in prior['runs']]
        assert all(not s['stderr'] for s in row['runs'])
    masks=mask_check(pages)
    print('examples and alternate masks',masks,flush=True)
    labs=base.replay(folder,patch)
    comparison=labs[0]['python_comparison']
    assert comparison['status']=='passed'
    version=comparison['python_versions']['replay']
    for row,prior in zip(labs,old['labs'],strict=True):
        if row['lab'].startswith('34'):
            # Require all the same checks, including the patch-version comparison.
            before=prior['python_comparison']
            assert before['python_versions']['archive']==comparison['python_versions']['archive']
            before['python_versions']['replay']=version
        assert row==prior
    deps=[SELF,texts,mixture,HERE/'part08-bundle.json',HERE/'part08-replay.json',Path(base.__file__),
          HERE/'part17_reader_zip.py',*sorted((ROOT/'docs/zh-cn/course/08-data-pretraining').glob('*.md'))]
    return dict(inputs={p.relative_to(ROOT).as_posix():digest(p) for p in deps},archives=files,
                python=sys.version.split()[0],patch=version,unicode=unicodedata.unidata_version,
                torch=str(torch.__version__),reportsEqual=True,tests=[r['tests'] for r in labs],
                listings=[len(r['runs']) for r in pages],cards=cards,versions=cross,
                provenance=checks,table=table,masks=masks,updates=updates)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--patch',type=Path,required=True,help='Second Python 3.12 interpreter')
    parser.add_argument('--other',type=Path,required=True,help='Python 3.13 interpreter')
    parser.add_argument('--record',action='store_true')
    args=parser.parse_args()
    if not __debug__ or sys.version_info[:3]!=(3,12,10) or torch.__version__!='2.8.0+cpu':
        raise RuntimeError('Use Lab39 archive environment and enable assertions')
    with TemporaryDirectory(prefix='inputs08-') as directory:
        report=verify(Path(directory).resolve(),args.patch.resolve(strict=True),args.other.resolve(strict=True))
    assert not Path(directory).exists()
    print(report['tests'],report['listings'],'released')
    if args.record:
        write(SELF.with_suffix('.json'),dict(**report,released=True))
