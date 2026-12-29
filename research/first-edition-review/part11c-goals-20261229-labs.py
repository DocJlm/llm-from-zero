"""Run Lab59 from the distribution ZIP and recompute its root gradient in fractions."""
from fractions import Fraction as F
from io import BytesIO
from itertools import product
from pathlib import Path
from zipfile import ZipFile
import json
import math
import subprocess
import sys
import torch
from part11_proof import COURSE,ROOT,PREFIX,digest,git,lab_files,listings,pack,read,run,save,sha

SELF=Path(__file__).resolve()
PAGE=COURSE+'baselines-values-advantages.md'
PIN='2965857655d92bd249affacf159916fe142193f7'
LAB='labs/59-advantage-estimators'
EPISODES='docs/.vitepress/theme/data/episode-stop.json'
PROVENANCE=['research/reading/gae-course-lab59-'+k+'.md' for k in ('design','approval')]
VARIANTS={'exact':(0,0,0),'common-child-error':(F(3,10),2,2),'asymmetric-error':(F(3,10),2,-1)}
MASS=[F(1,4),F(1,12),F(1,6),F(1,2)]
SCORE=[F(2,3),F(2,3),F(-1,3),F(-1,3)]


def mean(values):
    return sum(q*x for q,x in zip(MASS,values,strict=True))


def near(a,b):
    assert abs(a-b)<1e-12,(a,b)


def baselines(rows):
    rewards=[4,0,2,0]
    assert mean(SCORE)==0
    weights=[z*z for z in SCORE]
    assert mean([x*y for x,y in zip(weights,rewards)])/mean(weights)==F(13,6)
    for row,b in zip(rows['rows'],[0,F(4,3),F(13,6),10],strict=True):
        g=[z*(r-b) for z,r in zip(SCORE,rewards)]
        assert F(row['baseline'])==b and list(map(F,row['samples']))==g
        assert mean(g)==F(row['mean'])==F(5,9)
        assert mean([v*v for v in g])-mean(g)**2==F(row['variance'])
    ids=['AA','AB','BA','BB']
    total=loo=F(0)
    assert len(rows['pairs'])==len({tuple(r['paths']) for r in rows['pairs']})==16
    for row in rows['pairs']:
        i,j=map(ids.index,row['paths'])
        prob=MASS[i]*MASS[j]
        other=(SCORE[i]-SCORE[j])*(rewards[i]-rewards[j])/2
        assert prob==F(row['probability']) and other==F(row['leave_one_out'])
        assert other/2==F(row['self_mean'])
        total+=prob*other/2
        loo+=prob*other
    assert total==F(5,18) and loo==F(5,9)
    return dict(variances=[r['variance'] for r in rows['rows']],batch=str(total),other=str(loo))


def tree(table):
    cases=[]
    keyed={(F(r['gamma']),F(r['lambda']),r['critic']):r for r in table}
    assert len(table)==len(keyed)==18
    for gamma,lam,name in product([F(9,10),F(1)],[F(0),F(4,5),F(1)],VARIANTS):
        data=keyed[gamma,lam,name]
        e0,ea,eb=VARIANTS[name]
        v=F(1,3)+gamma+e0
        grad=[]
        for i,(r0,r1) in enumerate([(1,3),(1,-1),(0,2),(0,0)]):
            child=2+ea if i<2 else F(1,2)+eb
            short=r0+gamma*child-v
            long=r0+gamma*r1-v
            a=(1-lam)*short+lam*long
            near(data['advantage'][i][0],a)
            near(data['advantage'][i][1],r1-child)
            grad.append(a*SCORE[i])
            near(grad[i],data['gradient_samples'][i][0])
        target=F(2,9)*(1+gamma*F(3,2))
        bias=F(2,9)*gamma*(1-lam)*(ea-eb)
        avg=mean(grad)
        var=mean([(g-avg)**2 for g in grad])
        assert avg==target+bias
        near(avg,data['mean_no_time_weight'][0])
        near(avg,data['mean_start_discounted'][0])
        near(var,data['root_variance'])
        for j in (1,2):
            near(data['mean_start_discounted'][j],gamma/4)
            near(data['mean_no_time_weight'][j],F(1,4))
        cases.append(dict(gamma=float(gamma),lam=float(lam),critic=name,ea=ea,eb=eb,mean=float(avg),
                          variance=float(var),bias=float(bias),target=float(target),exactBias=str(bias)))
    return cases


def boundary(data,script):
    (a,first),(b,second)=list(listings(PAGE,2))
    adv=a['advantage'].tolist()
    assert adv==[r[:2] for r in data['boundary']['padding']['advantage']]
    assert data['boundary']['padding']['valid_count']==4
    for r in data['boundary']['rows']:
        last=F(3,2) if r['kind']=='terminal' else F(51,10)
        start=F(-1,20)+F(9,10)*F(r['lambda'])*last
        near(r['advantage'][0],start)
        near(r['lambda_target'][0],start+F(3,2))
    near(data['boundary']['joined']['wrong_trace']['advantage'][0],F('51.8332'))
    near(data['boundary']['wrong_finite_mixture'],F('0.198'))
    near((b['g_attached']-b['g_stopped']).item(),math.log(.25))
    near(data['shared']['difference'],math.log(.25))
    near(data['actor']['loss'],.418970560604444)
    for left,right in zip(data['actor']['loss_gradient'],[-.449861111111111,-.309375,-.2953125],strict=True):
        near(left,right)
    rows=[]
    for order in [[1,0],[1],[0,1]]:
        matrix=[]
        for delta in a['delta'].tolist():
            out=[0.,0.]
            carry=0
            for j in order:
                carry=delta[j]+.72*(j==0)*carry
                out[j]=round(carry,6)
            matrix.append(out)
        rows.append(matrix)
    assert rows==[[[1.03,1.5],[3.622,5.1]],[[0,1.5],[0,5.1]],[[-.05,1.5],[-.05,5.1]]]
    assert 'range(reward.shape[1] - 1, -1, -1)' in script
    return [first,second],rows


def verify():
    with lab_files(PIN,LAB,11) as (top,info,paths):
        folder=top/LAB
        with ZipFile(BytesIO(pack(PIN)[1])) as z:
            assert not any('/59-advantage-estimators/outputs/cpu-formal-v1/' in n for n in z.namelist())
            for name in PROVENANCE:
                raw=z.read(PREFIX+name)
                assert raw==git(PIN,name)
                paths[name]=sha(raw)
                (top/name).parent.mkdir(exist_ok=True,parents=True)
                (top/name).write_bytes(raw)
        old=LAB+'/outputs/cpu-formal-v2'
        new=LAB+'/outputs/my-run'
        for key in (old,new):
            if key==new:
                stats=json.loads(run(top,LAB+'/run_lab.py','--output-dir',new))
                assert stats['check_count']==44
            log=json.loads(run(top,'-S',LAB+'/verify_saved.py',key))
            assert log['check_count']==44 and log['report_sha256']==digest(top/key/'report.json')
        reference,current=[read(top/key/'report.json') for key in (old,new)]
        differences={k for k in reference if reference[k]!=current[k]}
        assert set(reference)==set(current) and differences<={'python','started_utc','finished_utc','command'}
        assert current['torch']=='2.8.0+cpu'
        data=current['results']
        assert len(data['tree'])==18 and data['actor']['optimizer_steps']==0
        check=current['verification']
        assert check['complete_tree_paths']==72 and check['iid_ordered_path_pairs']==16
        assert check['max_difference_error']<2e-8
        runs=json.loads(run(top,LAB+'/episode_stop.py','--all'))
        assert runs==read(ROOT/EPISODES)==json.loads(git(PIN,EPISODES)) and len(runs)==18
        for separate in (False,True):
            got=json.loads(run(top,LAB+'/episode_stop.py',*(['--separate'] if separate else [])))
            assert got in runs and got['collected']['score']==7 and got['replay']['score']==3
            assert got['same_next']==separate
        result=subprocess.run([sys.executable,'-B','-X','utf8',LAB+'/test_episode_stop.py'],cwd=top,
                              capture_output=True,encoding='utf-8',check=True)
        assert 'Ran 6 tests' in result.stderr and result.stderr.strip().endswith('OK')
        script=(ROOT/PAGE).read_text('utf8')
        listings_data,orders=boundary(data,script)
        rows=tree(data['tree'])
        for row in rows:
            if row['gamma']==.9:
                assert f"| {row['mean']:.6f} | {row['variance']:.6f} |" in script
        assert 'cpu-formal-v2' in script and 'verify_saved.py '+new in script
        baseline=baselines(data['baseline'])
        original=git(PIN,LAB+'/outputs/cpu-formal-v1/sources/mechanisms.py')
        assert b'child = torch.where(' in original and b'child = tensor([' in (folder/'mechanisms.py').read_bytes()
        assert 'Fraction(47, 30)' in json.loads(git(PIN,LAB+'/outputs/cpu-formal-v1/failure.json'))['traceback']
        lower=torch.where(torch.tensor([True,False]),2.,.5)
        assert lower.dtype==torch.float32
    return dict(pin=PIN,archive=info,sources=paths,pages={PAGE:digest(ROOT/PAGE)},cases=dict(gaes=rows,episodes=runs),
                python=current['python'],torch=current['torch'],oldPython=reference['python'],differences=sorted(differences),
                verification=check,episodesTested=6,listings=listings_data,reverse=orders,baseline=baseline,
                resultsSHA=sha(json.dumps(data,sort_keys=True).encode()),whereDtype=str(lower.dtype))


if __name__=='__main__':
    if not __debug__: raise ValueError('Enable assertions')
    torch.set_num_threads(1)
    save(SELF,verify())
