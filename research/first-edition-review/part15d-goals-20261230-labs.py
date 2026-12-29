from importlib import import_module
from pathlib import Path
from fractions import Fraction as F
import json,re
from part11_proof import ROOT,HERE,sha,digest,read,save,run

SELF=Path(__file__).resolve()
PAGE='docs/zh-cn/course/15-applications/limited-tools.md'
if not __debug__:raise ValueError('Enable assertions')
page=(ROOT/PAGE).read_text('utf8')

from io import BytesIO
from zipfile import ZipFile
from tempfile import TemporaryDirectory
import sys,subprocess
PIN='b188025af478ba7c356998bcc3593b544b9c4dd8'
NAME='application-retrieval'
PATH=f'docs/public/labs/{NAME}/{NAME}.zip'
from part11_proof import git
raw=git(PIN,PATH)
archive=dict(path=PATH,sha256=sha(raw),bytes=len(raw))
assert archive['sha256']+'  '+PATH[12:] in git(PIN,'docs/public/labs/archive-checksums.txt').decode().splitlines()
with ZipFile(BytesIO(raw)) as z:
    names=z.namelist()
    assert len(raw)==6212021 and len(names)==len(set(names))==1238 and z.testzip() is None
    assert all(n.startswith(NAME+'/') and '..' not in n and re.fullmatch('[A-Za-z0-9_./-]+',n) and '//' not in n for n in names)
    files={n[len(NAME)+1:]:z.read(n) for n in names if n.startswith(NAME+'/labs/86-limited-tools/')}
sources={k:sha(b) for k,b in files.items()}
def checked(top,*args):
    p=subprocess.run([sys.executable,'-B','-X','utf8',*args],cwd=top,capture_output=True,encoding='utf8',timeout=120)
    if p.returncode:raise RuntimeError((p.stdout+p.stderr)[-1200:])
    return p.stdout,p.stderr
def write(top):
    for k,b in files.items():
        p=top/k
        assert p.resolve().is_relative_to(top)
        p.parent.mkdir(parents=True,exist_ok=True)
        with p.open('xb') as f:f.write(b)

def display(root):
    out=[]
    descriptions={it['scenario_id']:it['description'] for it in map(json.loads,(root/'sources/fixtures.jsonl').read_text('utf8').splitlines())}
    for summary in read(root/'report.json')['summaries']:
        ident=summary['run_id']
        c=read(root/'cases'/(ident+'.json'))
        events=[]
        for ev in c['events']:
            data=(root/ev['raw']['path']).read_bytes()
            assert digest(root/ev['raw']['path'])==ev['raw']['sha256'] and len(data)==ev['raw']['bytes']
            def numbers(when):
                return [ev[when][k] for k in ['proposals_processed','adaptation_attempts_started','tool_body_calls',
                      'tool_body_returns','successful_observations','replays','logical_ms']]
            events.append(dict(raw=data.decode('utf8'),call=ev['call_id'],admission=ev['admission']['status'],
                execution=ev['execution']['status'],identity=ev['execution']['execution_id'],
                code=ev['code'],reuse=ev['reused_proposal_index'],before=numbers('before'),after=numbers('after')))
        out.append(dict(id=ident,title=descriptions[c['scenario_id']],status=c['run_status'],events=events))
    return out

from copy import deepcopy
from collections import Counter
from importlib.metadata import version

chapter='labs/86-limited-tools'
page_data=ROOT/'docs/.vitepress/theme/data'
traces=read(page_data/'tool-history.json')
cards=read(page_data/'card-inputs.json')
blocks=list(map(json.loads,re.findall(r'\x60{3}json\n(.*?)\x60{3}',page,re.S)))
assert len(blocks)==24
assert blocks[0]['arguments']==blocks[14]==blocks[15]
assert blocks[10]['call_id']==blocks[11]['call_id']!=blocks[10]['id']
assert blocks[12]['id']==blocks[13]['content'][0]['tool_use_id']
assert json.loads(blocks[10]['arguments'])==blocks[12]['input']==blocks[14]
assert json.loads(blocks[11]['output'])==json.loads(blocks[13]['content'][0]['content'])=={'ok':True,'card':blocks[2]}
assert blocks[13]['role']=='user' and blocks[13]['content'][0]['type']=='tool_result'
assert len(sources)==161 and version('jsonschema')=='4.26.0'
with TemporaryDirectory(prefix='proposal-') as tmp:
    top=Path(tmp).resolve()
    write(top)
    lab=top/chapter
    assert cards['runner_sha256']==digest(lab/'replay.py')
    assert blocks[4]==read(lab/'parameters.json')
    assert all(read(lab/'task.json')[k]==v for k,v in blocks[1].items())
    _,log=checked(top,'-m','unittest','discover','-s',chapter,'-p','test_replay.py','-v')
    assert 'Ran 6 tests ' in log and log.strip().endswith('OK')
    out=lab/'results/my-first-run'
    previous=lab/'results/reference-v1'
    checked(top,chapter+'/replay.py','--out',str(out.relative_to(top)))
    report=read(out/'report.json')
    old=read(previous/'report.json')
    assert report.keys()==old.keys()
    for k in report:
        if k not in ('created_utc','artifacts','platform'):assert report[k]==old[k],k
    assert report['runs']==35 and report['scenarios']==34 and len(report['artifacts'])==150
    categories=Counter()
    assert [a['path'] for a in report['artifacts']]==[a['path'] for a in old['artifacts']]
    for item in report['artifacts']:
        rel=item['path']
        part=rel.split('/')[0]
        categories[part]+=1
        p=out/rel
        assert digest(p)==item['sha256'] and p.stat().st_size==item['bytes']
        if part=='cases':
            a,b=read(p),read(previous/rel)
            assert a.pop('measured_wall_ms')>=0 and b.pop('measured_wall_ms')>=0
            assert a==b and not a['deliverable'] and a['human_review']=='not_checked'
        elif rel=='sources/replay.py':
            newer,older=p.read_bytes(),(previous/rel).read_bytes()
            assert newer==(lab/'replay.py').read_bytes() and newer!=older
            assert older.count(b'.splitlines() if line.strip()')==1
            assert older.replace(b'.splitlines() if line.strip()',b'.split("\\n") if line.strip()')==newer
            versions=[sha(older),sha(newer)]
        else:assert p.read_bytes()==(previous/rel).read_bytes(),rel
    assert categories==dict(sources=7,cases=35,raw=73,fault_diagnostics=35)
    assert display(previous)==display(out)==traces
    assert [sum(r['events'][-1]['after'][i] for r in traces) for i in range(6)]==[60,32,31,29,26,2]
    replay=read(out/'cases/T14-run-1.json')['events']
    assert all(replay[1][k]==v for k,v in blocks[16].items())
    assert replay[1]['observation']==replay[0]['observation']==dict(ok=True,result=blocks[2])
    assert replay[2]['observation']['result']==blocks[6]
    late=read(out/'cases/T24-run-1.json')['events'][1]
    assert late['before']['logical_ms']==100 and late['after']['logical_ms']==5050
    assert not late['observation']['ok'] and 'result' not in late['observation']
    diagnostic=read(out/'fault_diagnostics/T24-run-1.json')['diagnostics'][1]
    assert diagnostic['not_visible_to_application'] and diagnostic['hidden_actual_return']==blocks[6]
    assert diagnostic['control']==dict(before_step_advance_ms=4850,simulated_call_duration_ms=100)
    snippet,formula=re.findall(r'\x60{3}python\n(.*?)\x60{3}',page,re.S)
    (lab/'try_cards.py').write_text(snippet,'utf8')
    text,_=checked(top,chapter+'/try_cards.py')
    assert text.splitlines()==[' '.join([d['card_id'],d['version'],d['code'],str(d['calls'])]) for d in cards['rows']]
    env=deepcopy(blocks[3]['arguments'])
    exec(compile(formula,'step','exec'),env)
    assert env['gradient']==env['updated_w']==4
    sys.path.insert(0,str(lab))
    import replay as mod
    assert Path(mod.__file__).parent==lab
    cfg,samples=mod.load_inputs()
    def run_case(item):
        runner=mod.Runner(cfg['task.json'],cfg['cards.json'],cfg['parameters.json'],cfg['answer.schema.json'],item,'boundary')
        return runner.run(lambda i,b:'memory/'+str(i))
    from importlib.util import spec_from_file_location,module_from_spec
    spec=spec_from_file_location('earlier_replay',previous/'sources/replay.py')
    legacy=module_from_spec(spec)
    spec.loader.exec_module(legacy)
    assert legacy.load_inputs(lab)==(cfg,samples)
    sample,=[row for row in samples if row['scenario_id']=='T01']
    special=top/'unicode'
    special.mkdir()
    for k in mod.PINNED:(special/k).write_bytes((lab/k).read_bytes())
    result=[]
    for sep in (' ',chr(0x2028)):
        record=deepcopy(sample)
        record['description']='第一步'+sep+'第二步'
        raw=json.dumps(record,ensure_ascii=False)+'\n'
        (special/'fixtures.jsonl').write_bytes(raw.encode())
        assert mod.load_inputs(special)[1]==[record]
        try:
            assert legacy.load_inputs(special)[1]==[record]
            reason='read'
        except ValueError as exc:
            reason=type(exc).__name__
        result.append([ord(sep),len(raw.splitlines()),reason])
    assert result==[[32,1,'read'],[8232,2,'JSONDecodeError']],result
    bounds={}
    for duration in (999,1000,1001):
        candidate=deepcopy(sample)
        candidate['steps'][0]['control']={'simulated_call_duration_ms':duration}
        observed=run_case(candidate)['events'][0]
        bounds[str(duration)]=[observed['execution']['status'],observed['after']['successful_observations']]
        assert bounds[str(duration)]==(['succeeded',1] if duration<1000 else ['unknown',0])
    for d in cards['rows']:
        candidate=deepcopy(sample)
        lookup=deepcopy(blocks[0])
        lookup['arguments']=dict(card_id=d['card_id'],version=d['version'])
        sent=json.dumps(lookup,separators=(',',':'))
        assert sha(sent.encode())==d['proposal_sha256']
        candidate['steps'][0]['raw_proposal']=sent
        row=run_case(candidate)['events'][0]
        assert row['execution']['status']==d['status'] and row['source_id']==d['source']
        assert row['code']==d['code'] and row['after']['tool_body_calls']==d['calls']
assert not top.exists()
base=min(F('2.4'),F('1.5'))
assert [base-F(x) for x in ('1.3','0.9')]==[F('.2'),F('.6')]
assert [base-F(x)>=F('.4') for x in ('1.3','0.9')]==[False,True]
cases={r['id']:r for r in traces}
extras=dict(archive=archive,pin=PIN,sources=sources,tests=6,categories=categories,
    reader_versions=versions,separator_check=result,
    counts=report['counts'],statuses=report['status_counts'],bounds=bounds,python=report['python'],
    jsonschema=report['jsonschema'],scores=cards['rows'],snippets=[sha(s.encode()) for s in (snippet,formula)])
save(SELF,dict(pages={PAGE:digest(ROOT/PAGE)},cases=cases,**extras))
