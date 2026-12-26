"""Compare the saved Lab81 plan and actual replies with the historical and current Lab80 readers."""
from collections import Counter
from contextlib import redirect_stdout
from hashlib import sha256
from io import BytesIO, StringIO
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import ModuleType
from zipfile import ZipFile


SELF = Path(__file__).resolve()
ROOT = SELF.parents[2]
PUBLIC = ROOT/'docs/public/labs'
RECORD = PUBLIC/'inference-cpu-record/inference-cpu-record.zip'
CURRENT = PUBLIC/'inference-experiments/inference-experiments.zip'
OLD_REV = '72e1ed025b8abef27ee357f384e30f6b5805c7ce'
BASE = '9c30f7456b4be720f6488e1029834ab50fa8cf15'
CLIENT = 'labs/80-model-service/client.py'
BUNDLE = 'inference-experiments/'
PREFIX = 'inference-cpu-record/'


def sha(data):
    return sha256(data).hexdigest()


def identity(data):
    return dict(bytes=len(data), sha256=sha(data))


def git(*args):
    return subprocess.check_output(['git','--no-replace-objects',*args], cwd=ROOT)


def get(z, name):
    return json.loads(z.read(PREFIX+name))


def sources(raw, old, now):
    saved = json.loads(SELF.with_name('part13-model-run.json').read_bytes())
    proof = get(raw, 'provenance.json')
    assert sha(RECORD.read_bytes()) == saved['artifact_sha256']
    assert saved['source_revision'] == proof['source']
    assert saved['answer_sha256'] == sha(raw.read(PREFIX+'cli/answer.txt'))
    assert (saved['gguf_sha256'], saved['gguf_bytes']) == (proof['artifact']['sha256'],proof['artifact']['size_bytes'])
    assert proof['artifact'] == json.loads((ROOT/'labs/79-local-deployment/artifact.json').read_bytes())
    plan = get(raw, 'attempt/plan.json')
    assert plan['environment_input'] == identity(raw.read(PREFIX+'attempt/environment.json'))
    assert plan['stream_cli_override'] and plan['planned_attempts'] == 24
    assert get(raw,'summary.json')['plan_sha256'] == sha(raw.read(PREFIX+'attempt/plan.json'))
    assert proof['original_plan_sha256'] != sha(raw.read(PREFIX+'attempt/plan.json'))
    records = {}
    for path,item in plan['sources'].items():
        p = path.replace('\\','/')
        before, after = old.read(BUNDLE+p), now.read(BUNDLE+p)
        assert item == identity(before)
        assert after == (ROOT/p).read_bytes()
        assert (p==CLIENT) == (before!=after)
        if p==CLIENT:
            assert before == git('show', OLD_REV+':'+CLIENT)
        records[p] = dict(planned=item, current=identity(after))
    assert len(records)==5 and CLIENT in records
    cases = json.loads(now.read(BUNDLE+'labs/81-inference-benchmark/cases.json'))
    assert cases.pop('description') and get(raw,'attempt/cases.json') == cases
    assert len(cases['cases'])==6
    return dict(entries=records, originalPlan=proof['original_plan_sha256'], exportedPlan=get(raw,'summary.json')['plan_sha256'],
                weightsIdentifiedOnly=saved['gguf_sha256'], engineRevision=proof['source'], questions=6)


def compare_tasks(z, folder, current):
    summary = get(z,'summary.json')
    tasks = get(z,'attempt/plan.json')['tasks']
    questions = {r['id']:r for r in get(z,'attempt/cases.json')['cases']}
    grades = {r['task_id']:r for r in get(z,'attempt/grades.json')['rows']}
    results = {r['id']:r for r in summary['tasks']}
    ids = {f'R{i:02d}/Q{j:02d}' for i in range(1,5) for j in range(1,7)}
    assert len(results)==len(tasks)==len(grades)==24 and ids==set(results)==set(grades)=={t['id'] for t in tasks}
    for t in tasks:
        k = t['id']
        saved = results[k]
        assert all(saved[name] == v for name,v in t.items())
        base = 'attempt/'+t['path']+'/'
        case = questions[t['question_id']]
        payload = get(z,base+'payload.json')
        assert payload['stream'] is False and payload['messages'][-1]['content'] == case['question']
        assert get(z,base+'client/request.json') == dict(payload,stream=True,stream_options={'include_usage':True})
        assert get(z,base+'launch.json')['task_id'] == k
        original = z.read(PREFIX+base+'client/result.json')
        assert get(z,base+'outer-result.json')['inner_result_identity']==identity(original)
        assert saved['answer_text']==json.loads(original)['text']
        assert saved['protocol_complete'] and saved['grade']==grades[k]
        assert len(grades[k]['criteria'])==3 and saved['quality_pass']==all(grades[k]['criteria'])
    # Use only the current archive's summary script and reconstruct a clean directory.
    entries = [s for s in z.namelist() if s.startswith(PREFIX+'attempt/')]
    assert len(entries)==253
    for member in entries:
        path = folder/member
        assert path.resolve().is_relative_to(folder.resolve())
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(z.read(member))
    filename = 'labs/81-inference-benchmark/summary.py'
    code = current.read(BUNDLE+filename)
    assert code == (ROOT/filename).read_bytes()
    tool = folder/BUNDLE/filename
    tool.parent.mkdir(parents=True)
    tool.write_bytes(code)
    out=folder/'my-cpu-summary.json'
    subprocess.run([sys.executable,'-I','-B','-S','-X','utf8',BUNDLE+filename,'--run',
                    PREFIX+'attempt','--out',out.name],cwd=folder,timeout=45,check=True)
    fresh = json.loads(out.read_bytes())
    different = sorted(k for k in set(fresh)|set(summary) if fresh.get(k)!=summary.get(k))
    assert set(different) <= {'attempt','created_utc'}, different
    good = [r['effective_passes_final'] for r in fresh['rounds']]
    assert good==[1,2,1,2] and sum(r['protocol_completed'] for r in fresh['rounds'])==24
    return dict(taskFiles=len(entries), completed=24, quality=good, differed=different)


def rewind(raw, old, now, folder, current):
    # The library used to build loopback responses is the current, reviewed test code.
    for leaf in ('client.py','test_client.py','test_loopback.py','probe.py'):
        path = (ROOT/CLIENT).with_name(leaf)
        assert current.read(BUNDLE+'labs/80-model-service/'+leaf)==path.read_bytes()
    sys.path.insert(0,str((ROOT/CLIENT).parent))
    from test_loopback import fixture
    key=('POST','/v1/chat/completions')
    pairs=Counter()
    status=Counter()
    fingerprints=[]
    bodies=sorted(n[len(PREFIX):] for n in raw.namelist() if n.endswith('/response.body'))
    assert len(bodies)==27
    for name in bodies:
        path=name.removesuffix('response.body')
        data=raw.read(PREFIX+name)
        saved=get(raw,path+'result.json')
        request=get(raw,path+'request.json')
        assert (saved['saved_body_bytes'],saved['saved_body_sha256'])==(len(data),sha(data))
        assert raw.read(PREFIX+path+'answer.txt').decode().replace('\r\n','\n')==saved['text'].replace('\r\n','\n')
        stop=2 if path=='cancel/' else 0
        stream=request['stream']
        headers={k.lower():v for k,v in get(raw,path+'response-headers.json')}
        if stream:
            assert headers['transfer-encoding']=='chunked'
        else:
            assert int(headers['content-length'])==len(data)
        modes=['chunked' if stream else 'length']
        if not stop:
            modes.append('missing-zero' if stream else 'short')
        for index,mode in enumerate(modes):
            row=[]
            for label, client in [('recorded',old), ('current',now)]:
                location=folder/'observed'/label/mode/path
                reply=200,headers['content-type'],data,mode
                with fixture({key:reply}) as (port, seen), redirect_stdout(StringIO()):
                    exit_code=client.run(dict(request),location,port=port,timeout=4,stop_after_content_events=stop)
                info=json.loads((location/'result.json').read_bytes())
                assert seen==[key] and info['http_status']==200 and not info['server_cleanup_observed']
                assert (location/'response.body').read_bytes()==data
                if index and (label=='current' or not stream):
                    assert exit_code==1 and info['status']=='client_error'
                    assert info['error_type']==('IncompleteRead' if stream else 'ProtocolError')
                else:
                    assert exit_code==int(bool(stop)) and info['status']==saved['status'], (label,name,mode,info['status'],saved['status'],info.get('error_type'))
                if not index or stream:
                    for field in ('text','finish_reason','usage','done','content_events','response_id','model'):
                        assert info.get(field)==saved.get(field),(path,field)
                row.append(info['status'])
                status[label+' / '+mode+' / '+info['status']]+=1
            pairs[mode+' / '+('equal' if row[0]==row[1] else 'different')]+=1
        fingerprints.append([name,len(data),sha(data)])
    assert pairs=={'chunked / equal':26,'length / equal':1,'missing-zero / different':25,'short / equal':1}
    return dict(pairs=dict(pairs), status=dict(status), responses=fingerprints, exchanges=sum(status.values()))


def reader(z,h):
    # Only the fixed, original teaching client. Do not run a script from a supplied download.
    data=z.read(BUNDLE+CLIENT)
    if sha(data)!=h:
        raise ValueError('unexpected client')
    module=ModuleType('saved_client')
    exec(compile(data,'<Lab80>','exec'),module.__dict__)
    return module


def run():
    past=git('show',BASE+':'+CURRENT.relative_to(ROOT).as_posix())
    expected='22f3fcbd5bb6385c123c66981e5bd785f928b7947f98a3805c11dcdb50670d01'
    if sha(past)!=expected or sha(CURRENT.read_bytes())!=json.loads(SELF.with_name('part13-bundle.json').read_bytes())['sha256']:
        raise ValueError('unexpected experiment package')
    with ZipFile(RECORD) as z, ZipFile(BytesIO(past)) as old, ZipFile(CURRENT) as new:
        provenance=sources(z,old,new)
        with TemporaryDirectory(prefix='two-readers-') as tmp:
            folder=Path(tmp)
            scores=compare_tasks(z,folder,new)
            clients=rewind(z,reader(old,'dfd38d34eb6473bb0a9ce759c5032ba83617315ca00c96b32c95b8c540a8e45a'),
                           reader(new,'49a9eb354ff47e0ed02a4ff8ab6e9114bba7b142dccd615990d10b5e7448ec5d'),folder,new)
        assert not folder.exists()
    return dict(program=sha(SELF.read_bytes()),python=sys.version.split()[0],archive=identity(RECORD.read_bytes()),
                historicalClient=OLD_REV,formerArchive=BASE,oldZip=expected,currentZip=sha(CURRENT.read_bytes()),
                sources=provenance,summary=scores,replay=clients,temporaryRemoved=True,modelRuns=0,newGrades=0)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    result=run()
    dst=SELF.with_suffix('.json')
    if dst.exists():
        assert json.loads(dst.read_bytes())==result
    else:
        with dst.open('x',encoding='utf8',newline='\n') as f:
            json.dump(result,f,indent=2)
            f.write('\n')
    print(result['summary'],result['replay']['pairs'])
