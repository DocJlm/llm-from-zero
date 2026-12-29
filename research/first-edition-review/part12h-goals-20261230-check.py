"""Match 1208 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part10_audit import sha,verify

REV='09c06d825c5be883851b1824cc165caf411c5abf'
STEM='research/first-edition-review/part12h-goals-20261230'
TESTS=["tests/attention-steps.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert all(sha(z.read('training-systems/'+path))==value for path,value in lab['sources'].items())
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    proof='research/first-edition-review/part12-replay-67-70-20261229'
    assert lab['replay']==sha(files[proof+'.json']) and lab['bundle']==sha(files['research/first-edition-review/part12_bundle.py'])
    replay=json.loads(files[proof+'.json'])
    assert replay['driver']==sha(files[proof+'.py']) and replay['bundle']==lab['bundle'] and replay['released']
    assert lab['archive']==replay['archive'] and lab['pin']==replay['pin']
    assert all(replay['sources'][k]==v for k,v in lab['sources'].items())
    run=replay['runs']['70']
    report=json.loads(z.read('training-systems/labs/70-attention-tiles/results/reference-v1/report.json'))
    assert run['reference']==sha(json.dumps(report,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode())
    assert run['checks']==10 and run['counts']==report['actual']
    assert [report['actual'][k]['completed'] for k in ('dense_forward','tiled_forward','jacobian_backward','rebuild_backward')]==[8,6,1,1]
    assert lab['gradients']['compared']==38 and max(lab['gradients']['errors'])<5e-12
    assert lab['budget']==dict(designOnly=True,forward=438,backward=234,timedSamples=240,measured=False)
    assert all(sha(files[n])==v for n,v in lab['designs'].items())
    assert lab['cases']['wide'][4][-1]['scales']==[math.exp(-1/math.sqrt(2)),1]
    assert lab['cases']['wide'][2][-1]['output'] is None
    assert len(site['states'])==204 and len(site['links'])==2
    def fmt(n):
        return '—' if n is None else f'{n:.6f}'
    def pair(u):
        return '—' if u is None else '['+', '.join(map(fmt,u))+']'
    targets={'wide':('tiled_bc3','宽 3'),'reverse':('tiled_reverse','宽 3 倒序'),'narrow':('tiled_bc2','宽 2')}
    expected=[]
    for width in (320,1280):
        for size in (17,22):
            base=[width,size,1208]
            expected.append(base+['exercise',size==17])
            for mode,(name,label) in targets.items():
                case=report['cases'][name]
                for i in range(5):
                    steps=lab['cases'][mode][i]
                    src=[e for e in case['events'] if e['query']==i]
                    assert len(src)==len(steps)
                    for k,(r,e) in enumerate(zip(steps,src)):
                        assert (r['keys'],r['use'])==(e['key_indices'],e['legal_keys'])
                        final=k==len(steps)-1
                        m,ell,u=r['state'] or [None]*3
                        keys='键 '+'、'.join(map(str,r['keys']))
                        values=['、'.join(map(str,r['use'])) or '无',*map(fmt,r['scales']),fmt(m),fmt(ell),pair(u)]
                        if r['output']:
                            result=('全行输出' if final else '只看已读部分，u 除以 ℓ')+pair(r['output'])
                        else:
                            result='整行没有可见键。按约定输出 [0, 0]，没有概率分布。' if final else '还没有读到可见键，保留空状态，继续看下一块。'
                        expected.append(base+[mode,i,k,[[str(i),label,keys],values,result]])
    assert site['states']==expected


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1208],TESTS,check)
