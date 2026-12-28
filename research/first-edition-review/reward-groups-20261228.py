"""Revisit GLM-V §5.3.1, GLM-5 Table 9 and Bebop Proposition 4 with teaching fixtures."""
from collections import Counter
from fractions import Fraction as F
from itertools import product
from math import comb
from pathlib import Path
from tempfile import TemporaryDirectory
import fitz
from paper_inputs_20261228 import ROOT,read,verified,digest,blob,save
import lab_archive_20261228 as z

PIN='9a0e4f5af623a92479fefea140f25a0c6911f855'
ARTICLES=['glmv','glm5','bebop']
SELF=Path(__file__).resolve()


def references():
    hashes={}
    for kind,version in [('glmv','paper-v6'),('glm5','paper-v2'),('glm-next','bebop-v1')]:
        records=read(ROOT/('research/manifests/'+kind+'-primary-v1.json'))['sources']
        entry,=[r for r in records if r.get('path','').endswith('/'+version+'/paper.pdf')]
        p=verified(entry['path'],entry['sha256'])
        hashes[entry['url']]=digest(p)
        with fitz.open(p) as d:
            def page(n):return ' '.join(d[n-1].get_text().split())
            if kind=='glmv':
                assert '3.1 Pre-training Data' in page(5)
                assert '5.2 Reward System' in page(10)
                assert '5.3 Reinforcement Learning with Curriculum Sampling' in page(12)
                assert '5.3.1 Improving Effectiveness' in page(13)
                assert 'numbers of correct and incorrect responses as close as possible' in page(13)
            if kind=='glm5':
                assert 'GLM-5 42.1% 1.21% 50.0% GLM-4.7 41.3% 2.12% 56.3%' in page(27)
                assert 'calibration function' in page(17)
            if kind=='glm-next':
                assert 'Proposition 4' in page(8) and '(15)' in page(8)
                assert 'constant' in page(27) and '(42)' in page(27)
    return hashes


def groups():
    def law(n,p):
        count=Counter()
        for row in product([0,1],repeat=n):
            k=sum(row)
            count[k]+=p**k*(1-p)**(n-k)
        assert sum(count.values())==1
        q=sum(v for k,v in count.items() if 0<k<n)
        assert q==1-p**n-(1-p)**n
        return q,count[n//2]
    a=law(4,F(1,2))
    b=law(4,F(1,4))
    assert b==law(4,F(3,4))
    assert a==(F(7,8),F(3,8)) and b==(F(87,128),F(27,128))
    assert a[1]/a[0]==F(3,7) and b[1]/b[0]==F(9,29)
    for n in (2,4,6,8):
        for i in range(21):
            p=F(i,20)
            valid,balanced=law(n,p)
            assert valid<=1-F(2,2**n)
            assert balanced==comb(n,n//2)*(p*(1-p))**(n//2)
    return dict(homogeneous=list(map(str,a)),mixed=list(map(str,b)),grid=84)


def tasks():
    # Each value counts successful attempts out of five on a single fixed task.
    def stats(counts):
        ok=sum(counts)
        covered=sum(v>0 for v in counts)
        assert all(0<=v<=5 for v in counts)
        return [str(F(ok,len(counts)*5)),str(F(covered,len(counts)))]
    a=stats([5,4,0,0])
    b=stats([3,2,2,1])
    assert a==['9/20','1/2'] and b==['2/5','1']
    support={}
    for counts in product(range(6),repeat=4):
        support.setdefault(sum(counts),set()).add(sum(v>0 for v in counts))
    for s,values in support.items():assert values==set(range((s+4)//5,min(s,4)+1))
    return dict(a=a,b=b,outcomes=6**4,coverageForNine=sorted(support[9]))


def tails():
    count=tight=0
    laws=[v for v in product(range(7),repeat=4) if sum(v)==6]
    for p,q in product(laws,repeat=2):
        delta=max((F(abs(p[i]-q[i]),p[i]) for i in (0,1) if p[i]),default=F(0))
        if any(not p[i] and q[i] for i in (0,1)):continue
        tv=F(sum(abs(a-b) for a,b in zip(p,q)),12)
        upper=(delta*sum(p[:2])+sum(p[2:])+sum(q[2:]))/12
        assert tv<=upper and 1-tv==F(sum(min(a,b) for a,b in zip(p,q)),6)
        count+=1
        tight+=int(tv==upper)
    p=[6,3,1,0]
    q=[6,3,0,1]
    assert F(sum(min(i,j) for i,j in zip(p,q)),10)==F(9,10)
    return dict(laws=len(laws),finiteHeadRatio=count,equal=tight,accept='9/10')


def packages():
    out={}
    for n,stem,ref in [(130,'glmv-curriculum-sampling','results/reference-v1.json'),
                       (131,'glm5-async-credit','cpu-run-v2/results.json'),
                       (132,'bebop-rejection','cpu-run-v1/results.json')]:
        lab=f'{n}-{stem}'
        key='labs/'+lab+'/'
        with TemporaryDirectory(prefix='rewards-') as tmp:
            w=Path(tmp).resolve()
            archive=z.extract(w,lab,lab+'/'+stem+'-v2.zip',prefix=key,keep=lambda k:k.startswith(key))
            assert archive['archive']==z.sha(blob(PIN,'docs/public/'+archive['path']))
            target='teaching.json' if n==130 else 'teaching'
            z.call(w,'run.py','--out',target,stdlib=n==130)
            f=w/target if n==130 else w/target/'results.json'
            row=read(f)
            if n==130:
                stats=row['checks']
                assert stats['enumerated_binary_outcomes']==1390 and stats['all_exact_checks_passed']
            elif n==131:
                stats=row['counts']
                assert stats['scalar_backward']==160 and stats['finite_differences']==120
            else:
                stats={k:row['gradients'][k] for k in ('backward_calls','finite_difference_components')}
                stats['pairs']=row['exact_grid_pairs']
                assert stats==dict(backward_calls=195,finite_difference_components=576,pairs=2025)
            if n!=130:
                meta=read(w/target/'provenance.json')
                assert meta['results_sha256']==digest(f) and meta['device']=='cpu'
            saved=read(w/ref)
            if n==132:
                assert row['gradients'].pop('torch_version')==meta['torch']
                saved['gradients'].pop('torch_version')
            assert row==saved,n
            out[lab]=dict(archive=archive,stats=stats,saved=digest(w/ref),replay=digest(f),
                          byteMatch=digest(w/ref)==digest(f),torch=meta['torch'] if n!=130 else None)
        assert not Path(tmp).exists()
        print(lab,stats,out[lab]['byteMatch'],flush=True)
    return out


if __name__=='__main__':
    if not __debug__:raise ValueError('enable assertions')
    values=dict(papers=references(),groups=groups(),tasks=tasks(),tail=tails())
    print(values['tail'],flush=True)
    values.update(packages=packages(),archiveReader=digest(Path(z.__file__)),released=True)
    save(SELF,PIN,ARTICLES,values)
