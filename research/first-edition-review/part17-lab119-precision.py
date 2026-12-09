"""Independent decimal checks for the specific Lab119 normal-location exercises.
No calls to the implementation's normal CDF, inverse CDF or erfc in the oracle.
"""
from decimal import Decimal as D, localcontext
from functools import lru_cache
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from part17_reader_zip import HERE,ROOT,digest,read,write,refuse_overwrite

LAB=Path('labs/119-failure-evidence')
PUBLIC=ROOT/'docs/public'/LAB
ENTRY=LAB/'interpret_v2.py'
BOUNDARY=LAB/'boundary-scenarios-v2.json'
CORE=LAB/'interpret_v1.py'
NORMAL=LAB/'normal-scenarios-v1.json'
CLI=[sys.executable,'-B','-I','-S','-X','utf8']
HALF=D('0.5')


def atan_inverse(n):
    x=1/D(n)
    term=total=x
    for i in range(1,500):
        term*=-x*x
        updated=total+term/(2*i+1)
        if updated==total:
            return updated
        total=updated
    raise ArithmeticError('arctangent series')


@lru_cache(None)
def normalizer(precision):
    # Machin identity, so the normalization is not limited to binary64 pi.
    pi=16*atan_inverse(5)-4*atan_inverse(239)
    return 1/(2*pi).sqrt()


def cdf(x,precision):
    assert abs(x)<=12
    # For g(x)=x+x^3/3+x^5/(3*5)+..., g'-xg=1.
    # Thus the derivative of exp(-x*x/2)*g is exp(-x*x/2).
    term=total=x
    square=x*x
    for i in range(1,1200):
        term*=square/(2*i+1)
        updated=total+term
        if updated==total:
            return HALF+normalizer(precision)*(-square/2).exp()*updated
        total=updated
    raise ArithmeticError('normal integral')


@lru_cache(None)
def quantile(p,precision):
    lo,hi=D(0),D(4)
    assert HALF<p<cdf(hi,precision)
    for _ in range(205):
        mid=(lo+hi)/2
        if cdf(mid,precision)<p:
            lo=mid
        else:
            hi=mid
    assert hi-lo<D('1e-60')
    return (lo+hi)/2


def oracle(row,data,precision):
    with localcontext() as ctx:
        ctx.prec=precision
        # Treat the author-supplied decimal literals as the intended inputs.
        mean,se,a=map(lambda v:D(str(v)),[row['estimate'],row['known_se'],data['alpha']])
        lower,upper=[D(str(v)) for v in data['equivalence_bounds']]
        z0,ze=quantile(1-a/2,precision),quantile(1-a,precision)
        endpoints=(mean-z0*se,mean+z0*se,mean-ze*se,mean+ze*se)
        tails=(2*cdf(-abs(mean/se),precision),cdf((lower-mean)/se,precision),cdf((mean-upper)/se,precision))
        return (z0,ze,*endpoints,*tails)


def check(data,report,summary):
    rows=[]
    for original,case,shown in zip(data['cases'],report['cases'],summary['cases'],strict=True):
        assert case['id']==shown['id']==original['id']
        z=case['zero_test']
        e=case['equivalence_test']
        a=data['alpha']
        assert z['interval_level']==1-a and e['interval_level']==1-2*a
        assert shown['alpha']==a and shown['bounds']==data['equivalence_bounds']
        assert shown['zero_difference']==dict(interval_level=1-a,interval=z['interval'],reject=z['reject'])
        assert shown['equivalence']==dict(interval_level=1-2*a,interval=e['interval'],reject=e['reject_union_null'])
        assert shown['quadrant']==case['quadrant'] and shown['near_numeric_boundary']==case['near_numeric_boundary']
        low=oracle(original,data,88)
        high=oracle(original,data,112)
        assert all(v>0 for v in high[-3:])
        assert all(abs(x-y)<=D('1e-45')*max(abs(y),D('1e-32')) for x,y in zip(low,high))
        observed=[z['critical'],e['critical'],*z['interval'],*e['interval'],z['p'],e['p_lower'],e['p_upper']]
        errors=[abs(D.from_float(x)-y) for x,y in zip(observed,high)]
        absolute=max(errors[:6])
        relative=max(x/y for x,y in zip(errors[-3:],high[-3:]))
        assert absolute<D('3e-15') and relative<D('1e-12'),(case['id'],absolute,relative)
        p0,pl,pu=high[-3:]
        expected=[p0<D(str(a)),max(pl,pu)<D(str(a))]
        if a==0.05 and original['id']=='zero_guard':
            expected[0]=None
        if a==0.05 and original['id']=='equivalence_guard':
            expected[1]=None
        assert [z['reject'],e['reject_union_null']]==expected
        assert case['near_numeric_boundary']==(None in expected)
        rows.append(dict(id=case['id'],decisions=expected,intervals=[z['interval'],e['interval']],
                         p_zero_lower_upper=[str(t) for t in high[-3:]],
                         max_absolute_critical_or_endpoint=str(absolute),max_relative_probability=str(relative)))
    return rows


def unpack_v1(root):
    meta=read(ROOT/'research/failure-evidence-formal-v1/downloads.json')[0]
    archive=PUBLIC/'failure-evidence-v1.zip'
    for line in (PUBLIC/'SHA256SUMS.txt').read_text().splitlines():
        h,name=line.split()
        assert Path(name).name==name and digest(PUBLIC/name)==h
    assert digest(archive)==meta['sha256']
    with ZipFile(archive) as z:
        assert sorted(z.namelist())==sorted(meta['members']) and z.testzip() is None
        for name in z.namelist():
            f=(root/name).resolve()
            assert f.is_relative_to(root)
            raw=z.read(name)
            if name not in ('START.txt','SOURCES.txt'):
                assert (ROOT/name).read_bytes()==raw
            f.parent.mkdir(exist_ok=True,parents=True)
            with f.open('xb') as stream:
                stream.write(raw)
    tests=subprocess.run([sys.executable,'-B','-S','-X','utf8',LAB/'test_interpret_v1.py'],
                         cwd=root,capture_output=True,check=True,timeout=30)
    assert b'Ran 8 tests' in tests.stderr and tests.stderr.strip().endswith(b'OK')
    return dict(archive=digest(archive),members=len(meta['members']),tests=8)


def examine(root):
    runs={}
    for name,value in [('original',0.05),('alpha10',0.1),('alpha01',0.01),
                       ('boundary',0.05),('boundary10',0.1),('boundary01',0.01)]:
        src=root/(BOUNDARY if name.startswith('boundary') else NORMAL)
        if value!=0.05:
            copy=read(src)
            copy['alpha']=value
            src=root/(name+'.json')
            write(src,copy)
        out=root/name
        old=root/('old-'+name)
        prior=CLI+[CORE,'--input',src,'--output',old]
        old_labels=json.loads(subprocess.check_output(prior,cwd=root,timeout=30))
        cmd=CLI+[ENTRY,'--input',src,'--output',out]
        printed=json.loads(subprocess.check_output(cmd,cwd=root,timeout=30))
        report=read(out/'report.json')
        assert report==read(old/'report.json')
        assert all(set(c)=={'id','quadrant','interval_95','interval_90'} for c in old_labels)
        if name=='original':
            reference=read(root/LAB/'results/reference-v1/execution/report.json')
            for k in ['cases','sources','assumption']:
                assert reference[k]==report[k]
        assert not any(report[k] for k in ['model_executed','archived_experiments_rerun','observations_collected'])
        assert printed==read(out/'summary.json')
        assert printed['report_sha256']==digest(out/'report.json')
        assert digest(out/'input.json')==digest(src)==report['sources']['input_sha256']
        assert digest(out/ENTRY.name)==digest(root/ENTRY)==printed['entry_sha256']
        assert digest(out/CORE.name)==digest(root/CORE)==printed['core_sha256']==report['sources']['script_sha256']
        assert refuse_overwrite(cmd,root,out) and refuse_overwrite(prior,root,old)
        data=read(src)
        runs[name]=dict(alpha=data['alpha'],levels=[1-data['alpha'],1-2*data['alpha']],
                        cases=report['cases'],report_sha256=printed['report_sha256'],
                        old_keys=list(old_labels[0]),old_key_mismatch=data['alpha']!=0.05,
                        source_sha256=digest(src),summary_sha256=digest(out/'summary.json'),
                        numerical_report_unchanged=True,refusals=2,rows=check(data,report,printed))
    boundary=runs['boundary']['rows']
    for i in (0,2):
        assert [r['decisions'] for r in boundary[i:i+2]]==[[True,True],[True,False]]
        assert all(format(abs(r['intervals'][1][1 if i==0 else 0]),'.4f')=='0.2000' for r in boundary[i:i+2])
    return runs


if __name__=='__main__':
    assert __debug__
    with TemporaryDirectory(prefix='interval-') as tmp:
        root=Path(tmp).resolve()
        original=unpack_v1(root)
        for f in (ENTRY,BOUNDARY):
            (root/f).write_bytes((ROOT/f).read_bytes())
        runs=examine(root)
        proof=dict(plan=digest(HERE/'part17-lab119-plan.md'),script=digest(Path(__file__)),
                   entry=digest(ROOT/ENTRY),original=original,precisions=[88,112],runs=runs)
        write(HERE/'part17-lab119-precision.json',proof)
        print([(k,len(v['rows']),v['levels']) for k,v in runs.items()])
