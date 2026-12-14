"""Match lesson commands to isolated executions and regrade the two hand-worked cases."""
from hashlib import sha256
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import re
import subprocess
import sys
from part17_reader_zip import HERE,ROOT,read,write,digest

runner=import_module('reader-156-157-20261215')
A=ROOT/'docs/zh-cn/labs/reservation-translation.md'
B=ROOT/'docs/zh-cn/labs/warehouse-route.md'
TASKS=[
    (A,'controls','fix_quantity.py','744bde26260ac8122cb7a7ef5bfd80ecbf05136fb5500ae62ffa8fcef0d646b3',
     [[1],[0,0],[9,10],[2,12,13,14]]),
    (B,'grader','pick_routes.py','9a3b06dd9718a5b3f2c3da5b7a66a64013e0c434fc4402738c2278b9114a50f7',
     [[0,3],[0,0,0,0],[15,16],[17,18,20],[7,8,21,22,23,24]])]


def rows(file):
    return [json.loads(s) for s in file.read_bytes().splitlines()]


def blocks(page):
    text=page.read_text('utf8')
    program,=re.findall(r'~~~python\n(.*?)\n~~~',text,re.S)
    groups=[s.splitlines() for s in re.findall(r'~~~powershell\n(.*?)\n~~~',text,re.S)]
    return (program+'\n').encode(),groups


def regrade(work,exe,first):
    with TemporaryDirectory(dir=work) as tmp:
        temp=Path(tmp)
        # Reading the originals from their ZIP prevents a previous run's local edits becoming fixtures.
        receipt,files=runner.extract(temp)
        assert first['packages']==receipt and len(files)==first['unchanged']==548
        assert all(digest(work/f.relative_to(temp))==h for f,h in files.items())
        lab=temp/'routes/labs'/runner.B
        for src,name in [(runner.DATA,'inputs.jsonl'),(runner.PLAN,'planner-responses.jsonl'),
                         ('data-v1/full/test/inputs.jsonl','full-test.jsonl')]:
            (temp/'grader'/name).write_bytes((lab/src).read_bytes())
        log={}
        for page,key,script,pin,indices in TASKS:
            program,groups=blocks(page)
            assert sha256(program).hexdigest()==pin
            folder=temp/key
            (folder/script).write_bytes(program)
            executed=[]
            for commands,ids in zip(groups,indices,strict=True):
                for cmd,index in zip(commands,ids,strict=True):
                    assert cmd.startswith('python -B ')
                    args=cmd.split()[1:]
                    short=cmd.removeprefix('python -B ').removeprefix('-X utf8 ')
                    if index:
                        old=first['calls'][index-1]
                        assert old['command']==short and old['exit']==0
                    if not index or index in (1,3):
                        assert short.split()[0] in (script,'score_cli.py','audit_entry.py')
                        assert all(re.fullmatch('[a-zA-Z0-9_.-]+',t) and '..' not in t for t in args)
                        proc=subprocess.run([str(exe),'-S',*args],cwd=folder,capture_output=True,timeout=45)
                        assert proc.returncode==0,(cmd,proc.stderr[-200:])
                        executed.append(cmd)
            log[key]=dict(page=digest(page),program=pin,command_count=sum(map(len,groups)),prior_calls=indices,
                          without_site_packages=executed)
        a,b=temp/'controls',temp/'grader'
        assert (a/'scored-controls/summary.json').read_bytes()==(work/'controls/scored-controls/summary.json').read_bytes()
        expected=rows(a/'controls.jsonl')
        changed=rows(a/'fixed.jsonl')
        assert len(expected)==len(changed)==7 and expected[:6]==changed[:6]
        before=expected[-1].pop('response')
        after=changed[-1].pop('response')
        assert expected[-1]==changed[-1] and json.loads(before)['qty']==12
        assert json.loads(after)==dict(json.loads(before),qty=11)
        marks=[]
        for key in ('scored-controls','scored-fixed'):
            report=read(a/key/'summary.json')
            x=report['summary']
            records=rows(a/key/'details.jsonl')
            assert x['total']==len(records)==8 and x['missing']==1 and x['recognized']==7
            assert x['semantic_strict_rate']==7/8 and report['bootstrap']['groups']==1
            assert report['bootstrap']['interval'] is None and records[-1]['status']=='missing_output'
            assert records[6]['semantic_pass'] and records[6]['parsed']['quantity']==11
            assert x['constraint_rate']==x['joint_rate']==sum(r['joint_pass'] for r in records)/8
            marks.append(dict(semantic=x['semantic_strict_rate'],joint=x['joint_rate'],row7=records[6]['errors']))
        assert [r['joint'] for r in marks]==[6/8,7/8] and marks[1]['row7']==[]
        assert marks[0]['row7']==[[['qty'],'immutable_value']]
        grades={}
        for name,want in [('full',(256,256,1,True)),('plan',(8,8,None,False)),('chosen',(8,8,1,True)),
                          ('short',(8,7,7/8,True)),('twice',(8,7,None,False))]:
            record=read(b/(name+'.json'))
            actual={k:record[k] for k in ('denominator','successes','success_rate','submission_valid')}
            assert tuple(actual.values())==want,(name,actual)
            assert sum(d['success'] for d in record['details'])==want[1]
            grades[name]=dict(**actual,reasons=record['reasons'],unknown=len(record['unknown_ids']))
        assert grades['plan']['unknown']==248 and grades['short']['reasons']['missing_response']==1
        assert grades['twice']['reasons']['duplicate_response']==1
        assert rows(b/'inputs.jsonl')==rows(b/'full-test.jsonl')[:8]
        mismatch=read(b/'plan.json')
        assert mismatch==read(work/'grader/plan.json')
        assert read(work/'grader/reversed.json')==dict(mismatch,unknown_ids=mismatch['unknown_ids'][::-1])
        assert len(read(work/'grader/omitted.json')['unknown_ids'])==247
        assert read(work/'grader/repeated.json')['reasons']['duplicate_response']==1
        assert all(digest(f)==h for f,h in files.items())
        return dict(code=log,quantity=marks,submissions=grades,full_test=digest(b/'full-test.jsonl'))
def queue(directory,field):
    reports=[read(p) for p in sorted((directory/'invocations').glob('*.json'))]
    assert len(reports)==3 and reports[-1]['summary']==reports[-2]['summary']==read(directory/'summary.json')
    assert reports[-1]['summary']['complete']
    assert not reports[-1][field]
    return reports


def check(work,exe):
    first=read(work/'run.json')
    assert first['script']==digest(Path(runner.__file__))
    assert len(first['calls'])==24 and all(x['exit']==0 for x in first['calls'])
    inline=regrade(work,exe,first)
    for name,r in first['transfers'].items():
        assert digest(work/name)==digest(work/r['source'])==r['sha256']
    t=work/'translation'
    q=work/'quantized/my-queue'
    for n in ['summary.json','details.jsonl']:
        assert digest(work/'controls/scored-controls'/n)==digest(t/'scored-controls'/n)
    qrows=queue(q,'model_loaded')
    assert [x['new_rows'] for x in qrows]==[4,12,0] and not qrows[-1]['new_calls']
    assert qrows[0]['summary']['pending_rows']==12
    assert [x['new_batches'] for x in qrows]==[1,3,0]
    responses=digest(q/'responses.jsonl')
    assert responses==digest(t/'runs/new-reader-F/responses.jsonl')==digest(t/'runs/ptq-probes-v1/fusion-int4/queue/responses.jsonl')
    summary=read(q/'summary.json')
    assert summary==read(t/'runs/new-reader-F/summary.json')
    assert summary['execution_dtype']=='float32' and summary['statuses']==dict(budget_exhausted=11,eos=5)
    result=read(t/'runs/new-reader-F/report.json')['summary']
    assert (result['total'],result['missing'],result['unknown_grammar'],result['joint_rate'])==(16,11,5,0)
    assert len(rows(q/'responses.jsonl'))==16
    r=work/'routes/labs'/runner.B
    model=read(work/'actor/predictions/inference.json')
    route=read(work/'actor/score.json')
    assert model==read(r/'results/my-sft/inference.json')
    assert route==read(r/'results/my-score.json')
    assert digest(work/'actor/predictions/responses.jsonl')==digest(r/'results/my-sft/responses.jsonl')
    assert [read(work/n)['step'] for n in ('21-routes.log','22-routes.log')]==[5,12]
    assert model['model_hash']==read(work/'22-routes.log')['actor_hash']
    assert len(read(r/'runs/my-sft/history.json')['updates'])==12
    fixed=read(r/'plans/full-cpu-v1.json')
    assert fixed['total_jobs']==21 and fixed['total_commands']==147 and not fixed['training_executed']
    worker=work/'queue/queue'
    inv=queue(worker,'models_loaded')
    assert [item['new_events'] for item in inv]==[1,55,0] and not inv[-1]['new_model_calls']
    assert inv[0]['summary']['pending_tokens']==1 and inv[0]['summary']['completed_rows']==0
    queue_score=read(work/'queue/score.json')
    for s in (queue_score,route):
        assert s['denominator']==8 and s['successes']==0 and s['success_rate']==0 and s['submission_valid']
    assert route['reasons']['stop_contract']==5 and queue_score['reasons']['stop_contract']==4
    ledger=inv[-1]['summary']
    assert ledger['cost_committed']['generated_tokens']==56 and ledger['eligible_final_tokens']==48
    assert ledger['discarded_prefix_tokens']==8 and ledger['completed_rows']==8
    proof=dict(check=digest(Path(__file__)),first=first,lesson=inline,translation=dict(new_rows=[4,12,0],
        responses=responses,statuses=summary['statuses'],input_rows=16,unknown_grammar=5,joint_rate=result['joint_rate']),
        warehouse=dict(steps=[5,12],model=model['model_hash'],responses=digest(r/'results/my-sft/responses.jsonl'),
        sft_reasons=route['reasons'],queue_reasons=queue_score['reasons'],new_events=[1,55,0],ledger=ledger))
    write(Path(__file__).with_suffix('.json'),proof)
    print(inline['quantity'],inline['submissions'])


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    check(*(Path(s).resolve(strict=True) for s in sys.argv[1:]))
