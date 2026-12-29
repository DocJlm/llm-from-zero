from importlib import import_module
from pathlib import Path
from fractions import Fraction as F
import json,re
from part11_proof import ROOT,HERE,sha,digest,read,save,run

SELF=Path(__file__).resolve()
PAGE='docs/zh-cn/course/15-applications/agent-control-loop.md'
if not __debug__:raise ValueError('Enable assertions')
page=(ROOT/PAGE).read_text('utf8')

from io import BytesIO
from zipfile import ZipFile
from tempfile import TemporaryDirectory
import sys,subprocess
PIN='98b85f7b64967f3dc44f05bf949aa3cee39cbe6e'
NAME='assistant-workbook'
PATH=f'docs/public/labs/{NAME}/{NAME}.zip'
from part11_proof import git
raw=git(PIN,PATH)
archive=dict(path=PATH,sha256=sha(raw),bytes=len(raw))
assert archive['sha256']+'  '+PATH[12:] in git(PIN,'docs/public/labs/archive-checksums.txt').decode().splitlines()
with ZipFile(BytesIO(raw)) as z:
    names=z.namelist()
    assert len(raw)==1799022 and len(names)==len(set(names))==1057 and z.testzip() is None
    assert all(n.startswith(NAME+'/') and '..' not in n and re.fullmatch('[A-Za-z0-9_./-]+',n) and '//' not in n for n in names)
    assert sum(i.file_size for i in z.infolist())==5371410
    files={n[len(NAME)+1:]:z.read(n) for n in names if n.startswith(NAME+'/labs/93-agent-control/')}
sources={k:sha(b) for k,b in files.items()}
def checked(top,*args):
    p=subprocess.run([sys.executable,'-B','-X','utf8',*args],cwd=top,capture_output=True,encoding='utf8',timeout=720)
    if p.returncode:raise RuntimeError((p.stdout+p.stderr)[-1200:])
    return p.stdout,p.stderr
def write(top):
    for k,b in files.items():
        p=top/k
        assert p.resolve().is_relative_to(top)
        p.parent.mkdir(parents=True,exist_ok=True)
        with p.open('xb') as f:f.write(b)

def content(k):return files[k].decode('utf8')
base='labs/93-agent-control/'
r=base+'results/reference-v1/'
def get(k):return json.loads(content(r+k+'.json'))
def runrow(sid):return get('runs/'+sid+'/run')
report=get('report')
fields=['decisions_started','tool_attempts_started','tool_body_calls','tool_body_returns','observations_accepted','retry_attempts_started','replays','consecutive_no_progress','logical_elapsed_ms']
def project():
    states={}
    for sid in ['S12','S13','S67','S48','S01','S07','S20','S22','S23','S24','S25','W02']:
        q=runrow(sid)
        steps=[]
        for e,f in zip(q['events'],q['raw_response_files'],strict=True):
            proposal=json.loads(content(r+f['path']))
            code=e['code']
            step=dict(code=code,reason=e.get('reason'),progress=e.get('progress'),processed=e['processed'],
                      call=proposal.get('call_id'),retry=proposal.get('retry_of'),tool=proposal.get('tool',proposal['kind']),
                      counts=[e['counters_after'][key] for key in fields])
            steps.append(step)
        review=q['author_review']
        states[sid]=dict(stop=q['stop_reason'],final=q['final_check'],task=review.get('task_accepted'),
                         reason=review['reason'] if review.get('task_accepted') is not None else None,steps=steps)
    return states

from collections import Counter
result=HERE/'part15-control-replay-20261230-93.json'
cpu=read(result)
assert cpu['released'] and cpu['archive']==archive and cpu['driver']==digest(HERE/'part15-control-replay-20261230.py')
assert cpu['result']['reference']==sources[r+'report.json'] and cpu['result']['groups']==report['groups']
data=project()
assert data==read(ROOT/'docs/.vitepress/theme/data/control-ledger.json')
cases={k+'/'+str(i):v['counts'] for k,row in data.items() for i,v in enumerate(row['steps'])}
assert len(cases)==40
for item in report['artifacts']:
    k=r+item['path']
    assert len(files[k])==item['bytes'] and sources[k]==item['sha256']
totals=Counter()
stops=Counter()
for entry in report['runs']:
    sid=entry['scenario_id']
    q=runrow(sid)
    assert q['scenario_id']==sid and entry['run']['sha256']==sources[r+entry['run']['path']]
    before=dict.fromkeys(q['counters'],0)
    decisions=[]
    for e,src in zip(q['events'],q['raw_response_files'],strict=True):
        assert e['counters_before']==before
        before=e['counters_after']
        assert sources[r+src['path']]==src['sha256']==e['raw_identity']['sha256']
        totals['events']+=1
        if e['processed']:decisions.append(e)
    assert before==q['counters']==entry['counters']
    assert q['stop_reason']==entry['stop_reason'] and q['final_check']==entry['final_check']
    assert not q['deliverable'] and before['model_requests_started']==0
    stops[q['stop_reason']]+=1
    assert len(q['requests'])==before['decisions_started']
    for request,src in zip(q['requests'],q['request_message_files'],strict=True):
        body=files[r+src['path']]
        assert len(body)==request['message_identity']['bytes']==src['bytes']
        assert sha(body)==request['message_identity']['sha256']==src['sha256']
        assert json.loads(body)==request['messages'] and request['source_scope_id']==q['source_scope_id']
        totals['messages']+=1
    for key,field in [('tool_body_calls','body_called'),('tool_body_returns','body_returned'),('observations_accepted','accepted')]:
        assert before[key]==sum(a[field] for a in q['tool_attempts']),(sid,key)
    assert before['tool_attempts_started']==len(q['tool_attempts'])
    for key in fields[:7]:totals[key]+=before[key]
assert totals['events']==157 and totals['messages']==totals['decisions_started']==147
assert [totals[k] for k in fields[1:7]]==[81,75,75,67,3,3]
lost=runrow('S67')
hidden=lost['tool_attempts'][0]['fault_diagnostics']['backend_return']['result']
assert [hidden[k] for k in ['cursor_before','cursor_after']]==[0,1]
assert not lost['evidence'] and len(lost['requests'])==1 and not lost['events'][1]['processed']
assert data['S48']['task'] is False and data['S01']['task'] is True
assert cases['S07/3'][7]==3 and cases['S13/3'][:7]==[4,2,1,1,1,1,1]
assert cases['S20/8']==cases['S20/7'] and cases['S22/6'][:2]==[7,6]
blocks=[json.loads(v) for v in re.findall(r'^\x60{3}json\n(.+?)\n\x60{3}',page,re.S|re.M)]
assert blocks==[json.loads(content(r+'runs/'+k+'.txt')) for k in ('S01/raw/d01','S12/raw/d02','S48/raw/d02')]
scripts=re.findall(r'^\x60{3}python\n(.+?)\n\x60{3}',page,re.S|re.M)
assert len(scripts)==2
extra=scripts[1].replace('found["revision"] = "v2"','found["doc_id"] = "T01"')
paths=[base+k for k in ('controller.py','protocol.py','workflow-policy.json')]+[
    r+'runs/'+k for k in ('S12/run.json','S48/run.json','S67/run.json','W02/requests/d02.json')]
with TemporaryDirectory(dir=ROOT,prefix='loop-') as tmp:
    top=Path(tmp).resolve(strict=True)
    for k in paths:
        dest=top/k
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(files[k])
    answers=[checked(top,'-c',src)[0].strip() for src in (*scripts,extra)]
    assert all(digest(top/k)==sources[k] for k in paths)
assert not top.exists()
for answer in answers[:2]:assert answer in page,answer
assert answers[2].splitlines()[1]=="改版 {'doc_id': 'T01', 'revision': 'v1'}"
costs=[400+i*60 for i in range(8)]
assert sum(costs)==4880 and 8*512==4096
# Compare the two proposed stopping predicates and an exhaustive bounded fallback count.
truth=[[ok,left,(not ok or left),(not ok and left)] for ok in (False,True) for left in (False,True)]
assert sum(a!=b for _,_,a,b in truth)==2
assert max(n+fix for n in range(1,8) for fix in range(n+1))==14
extras=dict(pin=PIN,archive=archive,sources=sources,cpu=digest(result),scores=data,totals=dict(totals),
            stops=dict(stops),truth=truth,answers=answers,costs=costs)
save(SELF,dict(pages={PAGE:digest(ROOT/PAGE)},cases=cases,**extras))
