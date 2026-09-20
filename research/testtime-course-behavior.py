"""Seven bounded storage/CLI groups; incremental records survive later failures."""
from pathlib import Path
import hashlib,json,shutil,subprocess,sys,traceback
ROOT=Path(__file__).resolve().parents[1]
LAB=ROOT/'labs/64-test-time-selection'
BASE=ROOT/'research/reading/testtime-course-behavior-v1'
FORMAL=LAB/'outputs/formal-v1'
BASE.mkdir(exist_ok=False)
state={'status':'running','completed_groups':[],'operations':[],
       'preexisting_formal_run':{'path':FORMAL.relative_to(ROOT).as_posix(),
                               'execution':json.loads((FORMAL/'execution.json').read_text(encoding='utf-8'))}}
def save():
    (BASE/'summary.json').write_text(json.dumps(state,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def need(c,message):
    if not c:raise AssertionError(message)
def invoke(name,script,args,expected=0,cwd=ROOT,optimized=False,record=None):
    cmd=[sys.executable,'-B','-X','utf8']+(['-O'] if optimized else [])+[str(LAB/script)]+[str(a) for a in args]
    op={'name':name,'command':cmd,'cwd':str(cwd),'status':'started'};state['operations'].append(op);save()
    result=subprocess.run(cmd,cwd=cwd,capture_output=True,text=True,encoding='utf-8')
    (BASE/(name+'-stdout.txt')).write_text(result.stdout,encoding='utf-8')
    (BASE/(name+'-stderr.txt')).write_text(result.stderr,encoding='utf-8')
    op.update(status='finished',returncode=result.returncode)
    if record is not None and record.exists():
        data=json.loads(record.read_text(encoding='utf-8'));op['verification_counts']={k:data.get(k,0) for k in ('report_replays_started','check_suites_started')}
    save()
    need(result.returncode==0 if expected==0 else result.returncode!=0,name+' unexpected exit')
    return result
def group(number,name):
    state['completed_groups'].append({'index':number,'name':name,'status':'pass'});save()
def verify(name,directory,expected=0):
    record=BASE/(name+'-verification.json')
    return invoke(name,'verify_saved.py',['--run-dir',directory,'--record',record],expected=expected,record=record)
def hashes(directory):
    return {p.relative_to(directory).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in directory.rglob('*') if p.is_file()}
def mutated_copy(name):
    destination=BASE/name;shutil.copytree(FORMAL,destination);return destination
save()
try:
    verify('01-normal',FORMAL)
    no_out=BASE/'must-not-exist'
    invoke('01-run-optimized','run.py',['--out',no_out],expected=1,optimized=True)
    no_record=BASE/'must-not-exist.json'
    invoke('01-verify-optimized','verify_saved.py',['--run-dir',FORMAL,'--record',no_record],expected=1,optimized=True)
    need(not no_out.exists() and not no_record.exists(),'optimized guard ran body')
    group(1,'normal saved replay and both non-assert optimized guards')
    foreign_cwd=BASE/'foreign-cwd';foreign_cwd.mkdir()
    foreign=LAB/'outputs/foreign-v1'
    invoke('02-foreign-run','run.py',['--out',foreign],cwd=foreign_cwd)
    for name in ('report.json','pending-report.json','events.jsonl','checks.json','identity.json','fixture.json'):
        need((FORMAL/name).read_bytes()==(foreign/name).read_bytes(),'foreign payload differs: '+name)
    verify('02-foreign-verify',foreign)
    group(2,'foreign cwd same deterministic payload and replay')
    original_hashes=hashes(FORMAL)
    invoke('03-refuse-overwrite','run.py',['--out',FORMAL],expected=1)
    need(hashes(FORMAL)==original_hashes,'existing run modified')
    group(3,'refuse existing output without modifying bytes')
    bad=mutated_copy('04-bad-fixture');p=bad/'fixture.json';d=json.loads(p.read_text(encoding='utf-8'))
    d['pools'][0]['candidates'][0]['answer']['value'][0]=44
    p.write_text(json.dumps(d,ensure_ascii=False),encoding='utf-8')
    verify('04-reject-fixture',bad,1);group(4,'reject changed saved fixture')
    bad=mutated_copy('05-bad-choice');p=bad/'report.json';d=json.loads(p.read_text(encoding='utf-8'))
    d['pools']['study-time']['rows'][0]['choices']['max_outcome']['id']='a4'
    p.write_text(json.dumps(d,ensure_ascii=False),encoding='utf-8')
    verify('05-reject-choice',bad,1);group(5,'reject wrong saved choice after trusted replay')
    bad=mutated_copy('06-bad-source');p=bad/'sources/mechanisms.py'
    p.write_bytes(p.read_bytes()+b'\n# deliberately altered snapshot; never imported\n')
    verify('06-reject-source',bad,1);group(6,'reject changed snapshot without executing it')
    failed=LAB/'outputs/injected-failure-v1'
    invoke('07-inject-failure','run.py',['--out',failed,'--inject-failure-after-first-pool'],expected=1)
    failure=json.loads((failed/'failure.json').read_text(encoding='utf-8'))
    events=[json.loads(line) for line in (failed/'events.jsonl').read_text(encoding='utf-8').splitlines()]
    need(failure['completed_events']==len(events)==34,'completed pool events missing')
    need(events[-1]['kind']=='pool_complete' and events[-1]['pool']=='study-time','pool boundary lost')
    need(len(events[-1]['result']['rows'])==33 and len(state['completed_groups'])==6,'earlier completed records lost')
    need(not (failed/'report.json').exists(),'failure marked complete')
    verify('07-reject-incomplete',failed,1)
    group(7,'injected failure keeps completed pool and prior storage checks')
    state['execution_counts']={
        'cli_subprocesses_in_this_driver':len(state['operations']),
        'preexisting_formal_runs':1,'new_successful_runs':1,'injected_partial_runs':1,
        'verification_report_replays':sum(x.get('verification_counts',{}).get('report_replays_started',0) for x in state['operations']),
        'verification_check_suites':sum(x.get('verification_counts',{}).get('check_suites_started',0) for x in state['operations']),
        'successful_run_check_suites':2,'model_runs':0,'random_samples':0}
    state['status']='complete';save();print(json.dumps({'status':'complete','groups':7,'counts':state['execution_counts']}))
except BaseException as error:
    state.update(status='failed',error={'type':type(error).__name__,'message':str(error),'traceback':traceback.format_exc()});save();raise
