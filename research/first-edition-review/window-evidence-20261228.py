"""Run two reader archives and check indistinguishable suffixes and hidden citation errors."""
from collections import Counter, defaultdict
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from part17_reader_zip import ROOT, read, write, digest

SELF=Path(__file__).resolve()
PIN='b3be711c3a2be9f7feb7880771914dba13cdc197'
SLUGS=('papers/mistral-7b','labs/label-window','papers/mistral-general','labs/revision-ledger')


def blob(key):
    return subprocess.check_output(['git','--no-replace-objects','show',PIN+':'+key],cwd=ROOT)


def lines(folder,key):
    with (folder/(key+'.jsonl')).open(encoding='utf8') as stream:
        for row in stream:yield json.loads(row)


def windows(folder):
    seq={r['id']:r['tokens'] for r in lines(folder,'problems')}
    gold={r['id']:r for r in lines(folder,'answers')}
    assert len(seq)==len(gold)==4224
    pairs=list(lines(folder,'worlds'))
    assert len(pairs)==2112
    out={}
    for window,blocked in [(8,1408),(16,704),(32,64)]:
        span=1+2*(window-1)
        same=Counter()
        suffixes=defaultdict(Counter)
        for r in pairs:
            a,b=r['ids']
            assert len(seq[a])==len(seq[b]) and gold[a]['answer']!=gold[b]['answer']
            changes=[j for j,(u,v) in enumerate(zip(seq[a],seq[b])) if u!=v]
            assert changes==[gold[a]['evidence_position']]==[gold[b]['evidence_position']]
            distance=len(seq[a])-1-changes[0]
            assert distance==3*r['age']+1==gold[a]['distance']
            invisible=seq[a][-span:]==seq[b][-span:]
            assert invisible==(distance>=span)
            if invisible:same[r['split']]+=1
            for i in a,b:
                # Preserve the absolute end position as well as all visible tokens.
                suffixes[len(seq[i]),tuple(seq[i][-span:])][gold[i]['answer']]+=1
        n=sum(same.values())
        assert n==blocked
        maximum=sum(max(counts.values()) for counts in suffixes.values())
        assert maximum<=len(seq)-n
        out[str(window)]=dict(length=span,samePairBySplit=dict(same),pairs=n,
            distinctInputs=len(suffixes),maxRightWithoutLearning=maximum,
            pairBoundCorrect=len(seq)-n,pairBoundBoth=len(pairs)-n)
    return out


def ledger(folder):
    # Use a backwards-independent dictionary of valid revisions. Do not read slices to obtain answers.
    truth={}
    views=defaultdict(dict)
    for case in lines(folder,'cases'):
        tokens=case['input_ids']
        target=tokens[-2]
        assert tokens[0]==1 and tokens[-3]==5 and tokens[-1]==8
        rows=bytes(tokens[1:-3]).split(b'\x08')
        assert rows.pop()==b''
        current={}
        for e in rows:
            if e[0]==3 and e[1]==target:
                current[e[2]]=e[3]
            elif e[0]==4 and e[1]==target:
                del current[e[2]]
            else:
                assert e[0] in (3,4,11)
        best=max(current,default=10)
        answer=[6,current.get(best,9),7,best,2]
        assert answer==case['answer_ids']
        key=case['case_id']
        truth[key]=answer
        world,view,entity=key.split(':')
        views[world,entity][view]=key
    assert len(truth)==32768 and len(views)==8192
    assert all(set(group)=={'V0','V1','V2','V3'} and len({tuple(truth[k]) for k in group.values()})==1
               for group in views.values())
    responses=defaultdict(dict)
    for item in lines(folder,'predictions'):
        table=responses[item['rule']]
        key=item['case_id']
        output=item['answer_ids']
        assert key not in table
        table[key]=tuple(output)
        assert (output==truth[key])==item['exact']
        assert (output[1]==truth[key][1])==item['value_correct']
        assert (output[3]==truth[key][3])==item['reference_correct']
    result={}
    for name,table in responses.items():
        assert table.keys()==truth.keys()
        cm=Counter((answer[1]==truth[k][1],answer[3]==truth[k][3]) for k,answer in table.items())
        stable=wrong=0
        for group in views.values():
            if len({table[k] for k in group.values()})==1:
                stable+=1
                k=group['V0']
                wrong+=int(table[k]!=tuple(truth[k]))
        result[name]=dict(both=cm[True,True],valueOnly=cm[True,False],referenceOnly=cm[False,True],
            neither=cm[False,False],stable=stable,stableWrong=wrong)
    assert result['replay']['both']==32768 and result['last_arrival']['valueOnly']==2670
    assert result['ignore_cancel']['stableWrong']==4053 and result['right_value_last_reference']['valueOnly']==22887
    return result


def check(folder,i,slug):
    url=f'labs/{slug}/{slug}-v1.zip'
    raw=blob('docs/public/'+url)
    h=sha256(raw).hexdigest()
    assert (h+'  '+url) in blob('docs/public/labs/archive-checksums.txt').decode().splitlines()
    with ZipFile(BytesIO(raw)) as z:
        names=z.namelist()
        assert z.testzip() is None and len(names)==len(set(names))
        for member in names:
            name=(folder/member).resolve()
            assert name.is_relative_to(folder)
            body=z.read(member)
            if member.endswith('.py'):
                assert body==(ROOT/f'labs/{i}-{slug}'/name.name).read_bytes()
            name.parent.mkdir(exist_ok=True,parents=True)
            with name.open('xb') as f:f.write(body)
    home=folder if i==160 else folder/(slug+'-v1')
    out='outputs/my-run' if i==160 else 'my-run'
    if i==160:
        commands=[['verify_saved.py','reference-run'],['run.py','--out',out],['verify_saved.py',out],
                  ['-m','unittest','-v','test_contracts']]
    else:
        commands=[['verify_saved.py','reference-run'],['run.py','--output',out],['verify_saved.py',out],['test_contracts.py']]
    calls=[]
    env={k:v for k,v in os.environ.items() if k not in ('PYTHONPATH','PYTHONHOME')}
    for command in commands:
        cp=subprocess.run([sys.executable,'-B','-X','utf8',*command],env=env,cwd=home,
                          timeout=600,capture_output=True)
        print(i,command,cp.returncode,cp.stdout.decode()[-140:],cp.stderr.decode()[-180:],flush=True)
        assert cp.returncode==0
        calls.append(dict(args=command,exit=cp.returncode,stdout=sha256(cp.stdout).hexdigest()))
    reports=cp.stdout.decode()+cp.stderr.decode()
    count=int(re.search(r'Ran (\d+) tests?',reports)[1])
    assert 'OK' in reports and 'FAILED' not in reports
    def snapshot(where):return {p.name:digest(p) for p in where.iterdir() if p.is_file()}
    hashes=snapshot(home/out)
    assert hashes==snapshot(home/'reference-run')
    result=(windows if i==160 else ledger)(home/out)
    print(i,result,flush=True)
    return dict(archive=h,bytes=len(raw),members=len(names),files=hashes,calls=calls,tests=count,checks=result)


if __name__=='__main__':
    if not __debug__:raise ValueError('enable assertions')
    result=dict(source=PIN,program=digest(SELF),python=sys.version.split()[0],
                pages={'docs/zh-cn/'+s+'.md':sha256(blob('docs/zh-cn/'+s+'.md')).hexdigest() for s in SLUGS})
    for i,name in [(160,'label-window'),(162,'revision-ledger')]:
        with TemporaryDirectory(prefix='lab-window-') as path:
            result[name]=check(Path(path).resolve(),i,name)
        assert not Path(path).exists()
    result['released']=True
    output=SELF.with_suffix('.json')
    if output.exists():assert read(output)==result
    else:write(output,result)
