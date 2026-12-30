"""Match 1613 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part16_packages import sha,verify

REV='3ea17d237d0799e2692c15d0ce00b0569d79234e'
STEM='research/first-edition-review/part16m-goals-20261230'
TESTS=["tests/vq-positions.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs","tests/latent-image.test.mjs","tests/diffusion-previews.test.mjs","tests/repeat-trials.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    from collections import Counter
    from pathlib import Path
    entries=[47,125,62,3909,1318,1673,104]
    assert [obj['entries'] for obj in z]==entries and len(site['links'])==14
    assert len(lab['assets'])==926 and lab['recon']==2688
    root='research/first-edition-review/part16-latent-'
    for name,receipt in lab['prior'].items():
        group='eval' if name=='noise' else 'replay' if name in ['first','conditional','gates'] else 'measures'
        base=root+group+'-20261230'
        data=files[base+'-'+name+'.json']
        r=json.loads(data)
        assert sha(data)==receipt['digest'] and r['released'] and r['driver']==sha(files[base+'.py'])
        assert any(all(p[k]==v for k,v in r['archive'].items()) for p in z)
    assert len(lab['prior'])==7 and len(lab['answer_checks'])==6
    assert all(row['passed'] for row in lab['answer_checks'])
    case=lab['case']
    assert [case[key] for key in ('gaussian_moment_distance','paired_feature_mse','conditional_success')]==[0,4,0]
    d=lab['cases']
    s=lab['scores']
    assert d==json.loads(files['docs/.vitepress/theme/data/latent-image-examples.json'])
    assert s['vq']==json.loads(files['docs/.vitepress/theme/data/vq-positions.json'])
    for row in d['sources']:assert sha(files[row['path']])==row['sha256']
    assert s['frequencies'][55]==[30,8,8,18]
    assert s['vq']['trials'][0]['mae']==0 and abs(s['vq']['trials'][1]['mae']-.01646)<.000001
    def data(name):
        return json.loads(files['docs/public/labs/'+name+'.json'])
    rows=data('first-reconstruction/lesson')
    stats=data('training-repeats/denoising')
    diag=json.loads(files['docs/.vitepress/theme/data/denoising-diagnostics.json'])
    methods=data('conditional-ddim/lesson')['routes']
    pairs={(g['route'],g['guidance'],g['sampling_seed']):g for g in data('conditional-ddim/steps')['pairs']}
    assert len(pairs)==16
    expected={"exercise":1,"command":1,"copy":6,"size":4,"collision":15,"scale":12,"attention":24,"guidance":21,"cost":16,"code":5,"cursor":4,"swap":2,"script":2,"reconstruction":75,"repeat":216,"diagnostic":96,"condition":192,"transition":432,"tile":12}
    counts=Counter()
    seen=set()
    def close(x,y):assert math.isclose(x,y,rel_tol=0,abs_tol=1e-9),(x,y)
    for w,px,n,key,*args in site['states']:
        assert n==1613 and key in expected
        counts[w,px,key]+=1
        tag=args[0]
        if key=='exercise':assert tag==(px==17)
        elif key=='command':assert tag==0 and args[1] in files[next(iter(lab['pages']))].decode()
        elif key=='copy':assert tag in ('size','collision','scale','attention','guidance','cost')
        elif key=='size':
            h,f,c,p,b,x,y=args
            assert x==h*h*3*p and y==(h//f)**2*c*b
        elif key=='collision':
            p,x,r=args
            close(r,p*(x-1)**2+(1-p)*(x+1)**2)
            tag=p,x
        elif key=='scale':
            v,a,snr=args
            close(snr,a*v*v/(1-a))
            tag=v,a
        elif key=='attention':
            v,mask,permuted,out=args
            count={'all':3,'first-two':2,'first':1,'none':0}[mask]
            if not count:assert out is None
            else:
                for i,y in enumerate(out):
                    scores=[2**v if j==i else 1 for j in range(count)]
                    for values,t in zip([[1,0,-1],[0,1,1]],y,strict=True):
                        close(t,sum(c*w for c,w in zip(values,scores))/sum(scores))
            tag=v,mask,permuted
        elif key=='guidance':
            close(args[1][0],.8-tag*.6)
            close(args[1][1],.1-tag*.5)
        elif key=='cost':
            route,steps,scale,batch,world,micro,a=args
            assert a==(None if 24%(world*micro) else 24//(world*micro))
            tag=tuple(args[:-1])
        elif key=='code':assert s['frequencies'][tag]==args[1]
        elif key=='cursor':
            y,x=divmod(args[1],8)
            assert [g[y][x] for g in s['vq']['grids']]==args[2:]
        elif key=='swap':
            row=s['vq']['trials'][tag]
            assert [row['changes'],row['mae']]==args[1:]
        elif key=='script':
            assert args[1]==sha(files['labs/109-latent-image-generation/'+tag])==s['supplement' if tag=='b_vq_positions.py' else 'diagnostics']
        elif key=='reconstruction':
            split,variant,i,item=args
            assert rows[split]['rows'][i]==item and 'KL-'+variant in rows[split]['images']
            tag=split,variant,i
        elif key=='repeat':
            model,split,t,weight,gain=args
            x=stats['results'][model][split][t][weight+'_gain']['mean']
            assert abs(x-float(gain))<=.5001e-6
            tag=model,split,t,weight
        elif key=='diagnostic':
            model,split,t,delta=args
            g=diag[split][model]
            row=g['rows'][g['times'].index(int(t))]
            assert abs(float(delta)-(row['ema_null']-row['ema_given']))<.5001e-7
            tag=model,split,t
        elif key=='condition':
            route,seed,condition,matches=args
            names=['untrained','long','short','guided'] if seed=='11' else ['short22','guided22']
            assert matches==[methods[route][k]['cells'][condition]['matched'] for k in names]
            tag=route,seed,condition
        elif key=='transition':
            route,scale,seed,condition,scope,total,vals=args
            pair=pairs[route,scale,seed]
            item=(pair['conditions'][condition]['transitions'] if scope=='condition' else
                  pair['transitions'] if scope=='all' else pair['split_totals'][scope])
            assert vals==[item['matched'][k] for k in ['neither','lost','gained','both']]
            assert sum(vals)==total==dict(all=3072,condition=128,seen=2304,holdout=768)[scope]
            tag=tuple(args[:5])
        elif key=='tile':
            j,i,values=args
            assert all(abs(float(x)-v[1])<5.001e-9 for x,v in zip(values,s['selectors'][j]['rows'][i],strict=True))
            tag=j,i
        else:raise ValueError(key)
        seen.add((w,px,key,tag))
    assert counts=={(w,px,key):total for w in (320,1280) for px in (17,22) for key,total in expected.items()}
    assert len(seen)==len(site['states'])==4544


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1613],TESTS,check)
