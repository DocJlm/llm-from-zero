"""Reproduce the paired-count bounds and run the three downloaded exercises from Git."""
from fractions import Fraction as F
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import json
import os
import subprocess
import sys

from part17_reader_zip import HERE, ROOT, digest, read, write

SELF=Path(__file__).resolve()
BASE='66fe0817a8171560c966abfb2c9eeaac3c7dba3b'
PAGES=[
    "docs/zh-cn/papers/phi-textbooks.md",
    "docs/zh-cn/labs/catalog-neighbors.md",
    "docs/zh-cn/papers/granite-early.md",
    "docs/zh-cn/labs/label-mixture.md",
    "docs/zh-cn/papers/minitron.md",
    "docs/zh-cn/labs/label-channel-pruning.md"
]
ARCHIVES={182:('catalog-neighbors','cards.json'),177:('label-mixture','counts.json'),
          178:('label-channel-pruning','labels.json')}


def blob(path):
    return subprocess.check_output(['git','--no-replace-objects','show',BASE+':'+path],cwd=ROOT)


def sources():
    base=ROOT/'research/manifests'
    g=read(base/'granite-early-20261114.json')
    n=read(base/'nemotron-minitron-20261114.json')
    selected=[(ROOT/r['snapshot'],r) for r in read(base/'microsoft-phi-textbooks-20261114.json')]
    selected.extend((ROOT/g['snapshot']/r['file'],r) for r in g['files'] if r['file'].endswith('.pdf'))
    selected.append((ROOT/n['snapshot']/n['paper']['file'],n['paper']))
    for path,entry in selected:
        assert path.stat().st_size==entry['bytes'] and digest(path)==entry['sha256']
    return {path.name:entry['sha256'] for path,entry in selected}


def paired():
    results={}
    for trial in read(ROOT/'research/phi-family-v1/pruning-table.json')['groups']:
        outcomes=[]
        for row in trial['rows']:
            n=row['n']
            original,retrained=[row['scores'][key] for key in ('original','retrained_pruned')]
            for score in (original,retrained):
                rate=F(score['percent'][:-1])
                fits=[k for k in range(n+1) if abs(F(100*k,n)-rate)<=F(1,20)]
                assert fits==[score['consistent_count']]
            a,b=original['consistent_count'],retrained['consistent_count']
            choices=[]
            for lost in range(a+1):
                for gained in range(n-a+1):
                    if a-lost+gained==b:
                        choices.append(lost+gained)
            outcomes.append(dict(n=n,original=a,retrained=b,possible=choices))
        left,right,total=outcomes
        changes=sorted({a+b for a in left['possible'] for b in right['possible']})
        for key in ('n','original','retrained'):
            assert left[key]+right[key]==total[key]
        assert set(changes)<=set(total['possible'])
        results[trial['threshold']]=dict(groups=outcomes[:2],range=[min(changes),max(changes)],
            pairs=len(left['possible'])*len(right['possible']),distinct=len(changes))
        assert changes==list(range(min(changes),max(changes)+1,2))
    assert results['0.95']['range']==[10,86] and len(results)==4
    return results


def code_share():
    rows={}
    for name,t in [('dense',10),('moe',8)]:
        first=t*F(19,100)
        last=2*F(10,100)
        rows[name]=dict(firstT=float(first),lastT=float(last),percent=float(100*(first+last)/(t+2)))
    assert [r['percent'] for r in rows.values()]==[17.5,17.2]
    return rows


def run_one(tmp,number):
    name,data=ARCHIVES[number]
    rel=f'labs/{name}/{name}.zip'
    body=blob('docs/public/'+rel)
    h=sha256(body).hexdigest()
    assert (h+'  '+rel) in blob('docs/public/labs/archive-checksums.txt').decode().splitlines()
    folder=tmp/name
    folder.mkdir()
    lab=ROOT/'labs'/f'{number}-{name}'
    origin=ROOT/'research/nemotron-minitron-v1'
    with ZipFile(BytesIO(body)) as z:
        assert z.testzip() is None and len(set(z.namelist()))==len(z.namelist())
        for member in z.namelist():
            f=member.split('/')
            assert len(f)==2 and f[0]==name and Path(f[1]).name==f[1]
            assert (folder/f[1]).resolve().parent==folder
            with (folder/f[1]).open('xb') as out:
                out.write(z.read(member))
        for file in ['run.py','check.py',data]:
            assert (folder/file).read_bytes()==(lab/file).read_bytes()
        if number==178:
            assert (folder/'check-autograd.py').read_bytes()==(origin/'check-autograd.py').read_bytes().replace(
                b"HERE.parents[1]/'labs/178-label-channel-pruning'",b'HERE')
    calls={}
    env={k:v for k,v in os.environ.items() if k not in ('PYTHONPATH','PYTHONHOME')}
    def call(*args):
        cmd=[sys.executable,'-B','-X','utf8']
        if args[0]!='check-autograd.py':
            cmd+=['-S']
        result=subprocess.run(cmd+list(args),cwd=folder,env=env,capture_output=True,check=True,timeout=120)
        calls[' '.join(args)]=sha256(result.stdout).hexdigest()
        return result.stdout.decode('utf8').strip()
    checks=call('check.py')
    entry=dict(archive=h,bytes=len(body),calls=calls)
    if number==182:
        points=json.loads(checks)
        assert len(points)==15
        transitions={}
        for p in points:
            q=p['threshold']
            r=json.loads(call('run.py','--threshold',q))
            assert p['groups']==r['groups'] and len(r['removed'])==p['removed']
            changed=[c['id'] for c in r['cards'] if c['before_correct']!=c['after_correct']]
            transitions[q]=changed
            if q=='3/5':
                assert changed==['E04','E06','E08']
                assert r['groups']['all']=={'total':8,'before':7,'after':4}
                card=r['cards'][6]
                assert card['id']=='E07' and card['before']==card['after']=='地图架' and not card['after_correct']
                # Independently reconstruct the winning card and the deterministic tie.
                deck=read(folder/data)
                words=set(deck['evaluation'][6]['words'])
                scores={t['id']:F(len(words&set(t['words'])),len(words|set(t['words'])))
                        for t in deck['training'] if t['id'] not in r['removed']}
                winners=sorted(k for k in scores if scores[k]==max(scores.values()))
                assert winners==['T07','T09'] and scores[winners[0]]==F(1,6)
                entry['tie']=winners
                entry['example']=r['groups']
        entry['flips']=transitions
    elif number==177:
        entry['check']=checks
        winners={}
        for key,expected in [('macro',[1,1,2]),('micro',[2,1,1]),('worst',[1,2,1])]:
            r=json.loads(call('run.py','--metric',key))
            assert r['best']['quarters']==expected
            winners[key]={k:r['best'][k] for k in ('quarters','domain_nll','relative_nll')}
        assert winners['macro']['domain_nll'][0]==max(winners['macro']['domain_nll'])
        assert winners['macro']['relative_nll'][1]==max(winners['macro']['relative_nll'])
        assert max(winners['macro']['domain_nll'])<max(winners['worst']['domain_nll'])
        assert max(winners['macro']['relative_nll'])>max(winners['worst']['relative_nll'])
        entry.update(winners=winners,references=r['reference_nll'])
    else:
        entry['check']=checks
        rows=json.loads(call('run.py'))['candidates']
        for key,pair in [('horizontal',[0,1]),('vertical',[2,3])]:
            r=json.loads(call('run.py','--calibration',key))
            assert r['selected'] in rows and r['selected']['keep']==pair
        assert len(rows)==6
        for key,pair in [('validation',[1,2]),('recovery',[0,3])]:
            for moment in ('before','after'):
                assert min(rows,key=lambda r:r[key+'_kl_'+moment])['keep']==pair
        entry['autograd']=call('check-autograd.py')
        replay=read(folder/'torch-replay.json')
        assert replay['compared_losses']==24
        for row,observed in zip(rows,replay['rows'],strict=True):
            assert row['keep']==observed['keep']
            assert all(abs(row[k]-observed[k])<1e-12 for k in row if k!='keep')
        entry['crossed']=[r for r in rows if r['keep'] in ([1,2],[0,3])]
    return entry


if __name__=='__main__':
    if not __debug__:raise ValueError('enable assertions')
    old={p:sha256(blob(p)).hexdigest() for p in PAGES}
    new={p:digest(ROOT/p) for p in PAGES}
    assert all(old[k]!=new[k] for k in old)
    result=dict(program=digest(SELF),source=BASE,pages=old,revised=new,materials=sources(),
                phi=paired(),granite=code_share())
    with TemporaryDirectory(prefix='three-exercises-') as work:
        result['archives']={str(k):run_one(Path(work),k) for k in ARCHIVES}
    assert not Path(work).exists()
    result['released']=True
    report=SELF.with_suffix('.json')
    if report.exists():
        assert read(report)==result
    else:
        write(report,result)
    print({t:(v['range'],v['pairs']) for t,v in result['phi'].items()})
    print(result['archives']['178']['autograd'],digest(report))
