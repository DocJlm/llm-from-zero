"""Check the reader bundle from Git in disposable folders. No training output is retained."""
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from hashlib import sha256
import subprocess
import sys
import json
import math
import re
from part17_reader_zip import ROOT, HERE, digest, read, write

SELF=Path(__file__).resolve()
DATA=ROOT/'docs/.vitepress/theme/data/first-evaluations.json'
manifest=read(HERE/'part07-bundle.json')
original=read(HERE/'part07-reader-replay.json')


def extract(z, suffix):
    name,=[n for n in z.namelist() if n.endswith(suffix)]
    return json.loads(z.read(name))


def review(z):
    a=extract(z,'formal-20260920/report.json')
    arms=[extract(z,f'formal-20260920/context{k}/report.json') for k in (8,32)]
    docs=[json.loads(row) for row in z.read('first-training/labs/30-first-lm-training/data/notes.jsonl').splitlines()]
    train=[d for d in docs if d['split']=='train']
    fragments=[(d['id'],s,min(len(d['text'])+1-s,32)) for d in train for s in range(0,len(d['text'])+1,32)]
    assert len(train)==16 and len(fragments)==32 and sum(f[2] for f in fragments)==782
    assert all(32<len(d['text'])+1<=64 for d in train)
    first=a['history'][0]
    ids=first['sample_indices']
    assert ids==[10,13,5,6] and [fragments[i][2] for i in ids]==[32,16,14,32]
    for i,row in enumerate(a['history']):
        assert row['step']==i+1 and row['epoch']==i//8
        assert sum(fragments[j][2] for j in row['sample_indices'])==row['valid_targets']
    for start in range(0,200,8):
        assert sorted(j for r in a['history'][start:start+8] for j in r['sample_indices'])==list(range(32))
    next_row=a['history'][77]
    assert (next_row['sample_indices'],next_row['valid_targets'])==([2,30,31,0],118)
    curve=read(DATA)
    assert curve==[dict(step=e['step'],training=e['train']['mean_nll'],validation=e['validation']['mean_nll'])
                   for e in a['evaluations']]
    assert [r['step'] for r in curve]==list(range(0,201,20))
    for e in a['evaluations']:
        for field in ('train','validation'):
            v=e[field]
            assert math.isclose(v['nll_sum']/v['targets'],v['mean_nll']) and math.isclose(math.exp(v['mean_nll']),v['perplexity'])
    choices=[]
    for gap in [20,40,100]:
        subset=[p for p in curve if p['step']%gap==0]
        choices.append(dict(interval=gap,steps=[p['step'] for p in subset],
                            winner=min(subset,key=lambda p:p['validation'])['step']))
    assert [r['winner'] for r in choices]==[a['selected']['step'],80,100]
    page=(ROOT/'docs/zh-cn/course/07-first-training/reading-training-results.md').read_text('utf8')
    shown=re.findall(r'^`{3}text\n(.*?)^`{3}',page,re.S|re.M)
    samples=[s['text'] for pair in (a['initial_generation'],a['selected']['generation'],a['last_generation']) for s in pair]
    assert [s.strip() for s in shown]==samples and len(samples)==6
    greedy=a['last_generation'][0]
    assert greedy['cropped_steps']==19 and greedy['text'].startswith(train[1]['text'].split('访问前')[0])
    assert not greedy['text'].startswith(train[1]['text'])
    prior=original['saved_context']['independent_float64_recomputation']
    short,long=[prior[str(k)]['last_development'] for k in (8,32)]
    parts=[count*(long[key]-short[key]) for count,key in [(338,'known_mean_nll'),(54,'unknown_mean_nll')]]
    assert parts[0]<0<sum(parts)
    assert math.isclose(sum(parts)/392,long['mean_nll']-short['mean_nll'])
    for r,ref in zip(arms,(short,long),strict=True):
        assert abs(r['evaluations'][-1]['development']['mean_nll']-ref['mean_nll'])<1e-6
        assert r['cuda_peak_allocated_bytes'] is None and r['cuda_peak_reserved_bytes'] is None
        assert sum(p['valid_targets'] for p in r['history'])==3192
        assert [p['step'] for p in r['history'] if p['valid_targets']!=16]==[49,98,147,196]
        for p in r['history']:
            assert p['micro_counts']==[4,4,4,2 if p['step']%49==0 else 4]
            assert math.isclose(p['nll_sum_before_update']/sum(p['micro_counts']),p['mean_nll_before_update'])
    end=arms[1]['history'][48]
    assert round(end['mean_nll_before_update'],6)==5.099203
    return dict(first=[fragments[i] for i in ids],resumed=next_row['sample_indices'],choices=choices,
                matched_samples=len(samples),long_minus_short=parts,last_micro=end['micro_counts'],
                last_sum=end['nll_sum_before_update'],last_mean=end['mean_nll_before_update'])


def verify():
    assert __debug__
    replay=import_module('part07-reader-replay')
    with TemporaryDirectory(prefix='reader07-') as tmp:
        path=Path(tmp)/'first-training.zip'
        path.write_bytes(subprocess.check_output(['git','show','HEAD:'+manifest['archive']],cwd=ROOT))
        replay.runner.verify_files(manifest,path)
        for rel,h in manifest['members'].items():
            if rel=='START.txt':continue
            raw=subprocess.check_output(['git','show','HEAD:'+rel],cwd=ROOT)
            assert sha256(raw).hexdigest()==h,rel
        with ZipFile(path) as z:
            measured=review(z)
        result=replay.replay(path)
    assert not Path(tmp).exists()
    assert result.keys()==original.keys()
    for key in result:
        if key!='listings':
            assert result[key]==original[key],key
    for current,old in zip(result['listings'],original['listings'],strict=True):
        assert current['number']==old['number']
        for a,b in zip(current['runs'],old['runs'],strict=True):
            assert a['stdout']==b['stdout']
    inputs=[SELF,DATA,HERE/'part07-bundle.json',HERE/'part07-reader-replay.json',HERE/'part07-reader-replay.py',
            HERE/'part08-replay.py',HERE/'parts05-06-replay.py',HERE/'part17_reader_zip.py',
            *sorted((ROOT/'docs/zh-cn/course/07-first-training').glob('*.md'))]
    return dict(inputs={p.relative_to(ROOT).as_posix():digest(p) for p in inputs},released=True,package=manifest['sha256'],
                bytes=manifest['bytes'],members=len(manifest['members']),python=result['python'],torch=result['torch'],
                tests=result['tests'],runs=[len(p['runs']) for p in result['listings']],sameNonListingFields=True,
                sameStdout=True,numpyWarnings=sum("Failed to initialize NumPy" in r['stderr'] for p in result['listings']
                                                  for r in p['runs']),cuda=False,**measured)


if __name__=='__main__':
    if not __debug__:raise ValueError('Assertions required')
    result=verify()
    print(result['tests'],result['runs'],result['numpyWarnings'],'released')
    if '--record' in sys.argv:
        write(SELF.with_suffix('.json'),result)
