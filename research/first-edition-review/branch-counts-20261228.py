"""Cross-check local, pinned inputs. No inference, network, or generated code execution."""
import ast
from collections import Counter
from fractions import Fraction
from hashlib import sha256
from importlib import import_module
from io import BytesIO
import math
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from part17_reader_zip import ROOT, HERE, read, write, digest

ticket=import_module('ticket-replay-20261228')
SELF=Path(__file__).resolve()
SLUGS=('papers/numina-aimo','papers/magistral','papers/maxproof')


def flt():
    receipts={}
    for repo in read(ROOT/'research/manifests/leanstral-20261108.json')['packages']:
        name=repo['repo'].split('/')[-1]
        entries=repo['fixed_files']
        for e in entries:
            path=ticket.BASE/name/'source'/e['path']
            assert path.stat().st_size==e['bytes'] and digest(path)==e['sha256']
        receipts[name]=dict(revision=repo['revision'],checked=len(entries))
    folder=ticket.BASE/'FLTEval/source'
    def indexed(name):
        import json
        rows=list(map(json.loads,(folder/name).read_bytes().splitlines()))
        result={r['instance_id']:r for r in rows}
        assert len(result)==len(rows)==162
        return result
    tasks=indexed('data/flt_sample/test.jsonl')
    answers=indexed('submissions/leanstral_sweagent_sample_0.jsonl')
    scores=read(folder/'evaluation_results/sweagent_sample_0.leanstral_sweagent_sample_0.json')
    solved,failed,error=[scores[k+'_ids'] for k in ('resolved','unresolved','error')]
    assert Counter(solved+failed+error)==Counter(tasks.keys())==Counter(answers.keys())
    assert Counter(solved+failed)==Counter(scores['completed_ids'])
    totals={}
    for key,ids in [('solved',solved),('unresolved',failed),('errors',error)]:
        row={'tasks':len(ids)}
        for field in ('FAIL_TO_PASS','PASS_TO_PASS'):
            values=[tasks[i][field] for i in ids]
            row[field]=dict(listed=sum(map(len,values)),withinTaskUnique=sum(len(set(x)) for x in values),
                            empty=sum(not x for x in values),duplicateTasks=sum(len(x)!=len(set(x)) for x in values),
                            max=max(map(len,values)))
        totals[key]=row
    assert [len(solved),len(failed),len(error)]==[49,111,2]
    assert [v['FAIL_TO_PASS']['listed'] for v in totals.values()]==[247,2420,124]
    assert [v['FAIL_TO_PASS']['withinTaskUnique'] for v in totals.values()]==[247,2410,124]
    assert [v['PASS_TO_PASS']['empty'] for v in totals.values()]==[32,54,0]
    pairs=[]
    for lost in range(574):
        counts=[573-lost,lost,14+lost,672-587-lost]
        if min(counts)>=0:
            assert sum(counts)==672 and counts[0]+counts[2]==587
            pairs.append(counts)
    assert len(pairs)==86
    return dict(checked=receipts,byTask=totals,putnam=dict(feasibleTables=len(pairs),order=['both','lost','new','neither'],
                extremes=[pairs[0],pairs[-1]]))


def vote():
    notebook=ROOT/'.references/numina-aimo-20261108/kaggle-solution.ipynb'
    assert digest(notebook)=='3dfc73251729eeeb3c4920526cbd62832df3ab6c05392abad38516f31ab29904'
    cells=read(notebook)['cells']
    code=lambda n:''.join(cells[n]['source'])
    # Only evaluate two inspected pure functions from the fixed notebook.
    tree=ast.parse(code(18))
    assert all(isinstance(x,ast.FunctionDef) for x in tree.body)
    assert [x.name for x in tree.body]==['filter_answers','get_majority_vote']
    functions={'Counter':Counter}
    exec(compile(tree,'vote-cell','exec'),functions)
    examples=[]
    for raw in [['1007','7','3'],['2.49','2.51'],['7','3'],['3','7'],['0'],['bad','-1'],['-0.4'],['2.5','3.5']]:
        ballots=functions['filter_answers'](raw)
        examples.append(dict(raw=raw,filtered=ballots,winner=functions['get_majority_vote'](ballots)))
    assert [x['winner'] for x in examples]==[7,2,7,3,0,0,0,2]
    assert [x['filtered'] for x in examples]==[[7,7,3],[2,3],[7,3],[3,7],[0],[],[0],[2,4]]
    cfg=dict((k.arg,k.value.value) for k in ast.parse(code(22)).body[0].value.keywords)
    assert code(16).count('postprocess_completion(')==1 and code(16).index('if last_step:')<code(16).index('postprocess_completion(')
    assert 'step == (config.num_generations - 1)' in code(20)
    w,h,t=[cfg[k] for k in ('num_samples','num_generations','max_new_tokens')]
    assert (w,h,t)==(48,4,2048)
    src=ticket.blob('docs/zh-cn/papers/numina-aimo.md').decode().split('~~~python\n')[1].split('~~~')[0]
    namespace={'print':lambda *args:None}
    exec(compile(src,'pairings','exec'),namespace)
    counts=[namespace['pairings'](tuple(range(1,n+1))) for n in [0,4,14]]
    assert counts==[1,1,144]
    return dict(notebook=digest(notebook),pairings=counts,cases=examples,
                rounds=w*h,newTokens=w*h*t,feedbackCallsAtMost=w*(h-1))


def paths(state,history=(),probability=Fraction(1)):
    if len(state)==1:
        yield dict(positions=history,final=state[0],probability=str(probability))
        return
    scores=[max(x,y) for x,y in zip(state,state[1:])]
    moves=[i for i,x in enumerate(scores) if x==min(scores)]
    for i in moves:
        yield from paths(state[:i]+[2*scores[i]]+state[i+2:],history+(i+1,),probability/len(moves))


def ties():
    start=[1,4,1,8,1]
    choices=list(paths(start))
    assert len(choices)==8 and len({x['positions'] for x in choices})==8
    assert Counter(v['final'] for v in choices)=={32:4,64:4}
    assert sum(Fraction(v['probability']) for v in choices)==1
    win=sum(Fraction(v['probability']) for v in choices if v['final']<4*sum(start))
    assert win==Fraction(2,3)
    return dict(histories=[{**x,'positions':list(x['positions'])} for x in choices],uniformTies=str(win))

def order(work):
    import json
    rel='labs/operation-order/operation-order-v1.zip'
    raw=ticket.blob('docs/public/'+rel)
    h=sha256(raw).hexdigest()
    assert h+'  '+rel in ticket.blob('docs/public/labs/archive-checksums.txt').decode().splitlines()
    folder=work/'operation-order-v1'
    with ZipFile(BytesIO(raw)) as z:
        assert z.testzip() is None and len(set(z.namelist()))==len(z.namelist())
        for name in z.namelist():
            dst=(work/name).resolve()
            assert dst.is_relative_to(folder)
            if name.endswith('/'):continue
            buf=z.read(name)
            if dst.suffix=='.py':
                assert buf==(ROOT/'labs/163-operation-order'/dst.relative_to(folder)).read_bytes()
            dst.parent.mkdir(parents=True,exist_ok=True)
            with dst.open('xb') as out:out.write(buf)
    def run(*args):
        print('running',args,flush=True)
        proc=subprocess.run([sys.executable,'-B','-S','-X','utf8',*args],capture_output=True,cwd=folder,timeout=300)
        if proc.returncode:raise ValueError(proc.stderr.decode()[-700:])
        return (proc.stdout+proc.stderr).decode()
    tests=run('test_contracts.py')
    assert tests.strip().endswith('OK')
    reference=json.loads(run('verify_saved.py','reference-run'))
    run('run.py','--output','new')
    result=json.loads(run('verify_saved.py','new'))
    assert reference==result and result['semantic_passed'] and result['identity_verified']
    artifacts={f.name:digest(f) for f in (folder/'new').iterdir()}
    assert len(artifacts)==8 and artifacts=={f.name:digest(f) for f in (folder/'reference-run').iterdir()}
    example=read(folder/'new/mechanisms.json')['normalization']
    contributions=[sum(row['clipped_terms'])/g['total_output_tokens']/len(example['groups'])
                   for g in example['groups'] for row in g['records']]
    assert len(contributions)==15
    width=example['microbatch_widths']
    sums=example['microbatch_contribution_sums']
    assert width==[4,4,4,3] and sums==[sum(contributions[i:i+4]) for i in range(0,15,4)]
    equal=sum(s*15/(4*n) for s,n in zip(sums,width))
    assert math.isclose(sum(contributions),example['objective'],abs_tol=1e-14,rel_tol=0)
    assert math.isclose(equal,example['wrong_equal_microbatch_scaled_estimate'],abs_tol=1e-14,rel_tol=0)
    return dict(archive=h,tests=int(re.search(r'Ran (\d+) tests?',tests).group(1)),checked=result,
                artifacts=artifacts,width=width,sums=sums,total=sum(sums),equal=equal)


if __name__=='__main__':
    if not __debug__:raise ValueError('assertions required')
    reports={'magistral-primary-v1/magistral-v1.pdf':'e4c6c5b21745cb16e64b3bd8add9fece9d14d97f0b76769f9ccc0c2d465914b3',
             'maxproof-primary-v1/paper/paper-v1.pdf':'0f852fefdb079af8faf1d8281bd1f7970f5cf5af5bf6a360114538c9209760b7'}
    for name,h in reports.items():assert digest(ROOT/'.references'/name)==h
    pages={'docs/zh-cn/'+p+'.md':sha256(ticket.blob('docs/zh-cn/'+p+'.md')).hexdigest() for p in SLUGS}
    data=dict(program=digest(SELF),author=ticket.PIN,reports=reports,pages=pages,flt=flt(),numina=vote(),maxproof=ties())
    with TemporaryDirectory(prefix='check-operation-') as w:data['operation']=order(Path(w).resolve())
    assert not Path(w).exists()
    out=SELF.with_suffix('.json')
    if out.exists():assert read(out)==data
    else:write(out,data)
    print('checked',data['operation']['tests'],data['operation']['total'],data['operation']['equal'])
