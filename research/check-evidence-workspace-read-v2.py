from pathlib import Path
import json,subprocess,sys
ROOT=Path(__file__).resolve().parents[1];LAB=ROOT/'labs/114-multimodal-evidence';sys.path.insert(0,str(LAB))
from workspace_v1 import Workspace as Old
from workspace_v2 import Workspace as New
from evidence_v1 import EvidenceError,sha
from legacy_bridge_v1 import AppError

out=LAB/'results/workspace-read-v2';out.mkdir(parents=True,exist_ok=False)
source=LAB/'results/workspace-first-v1/workspace';before=sha((source/'app.sqlite3').read_bytes());checks=[]
def record(name,ok,actual):checks.append({'id':name,'passed':bool(ok),'actual':actual})
with Old(source) as old,New(source) as new:
    with old.store.snapshot() as con:attempts=[old._get(con,'attempt',row[0]) for row in con.execute("SELECT id FROM mm_records WHERE kind='attempt' ORDER BY id")]
    for a in attempts:
        v1=old.read_attempt(a['attempt_id']);v2=new.read_attempt(a['attempt_id'])
        if v1['visibility']=='redacted':record('redacted-shape',v1==v2,{'visibility':v2['visibility']});continue
        c=v1['candidate'];expected='prepared' if c is None else 'candidate_passed' if c['check']['mechanical_status']=='passed' else 'candidate_rejected'
        record('state-'+a['attempt_id'],v2['state']==expected and {k:v for k,v in v2.items() if k!='state'}==v1,{'expected':expected,'actual':v2['state'],'immutable_initial_state':v2['attempt']['state']})
    for name,fn,code in [('note-list',lambda:new.read_note([]),'invalid_id'),('revision-object',lambda:new.read_note('study-note',{}),'invalid_id'),
                         ('bundle-list',lambda:new.read_media([], 'page-01-full'),'invalid_bundle_id'),('view-list',lambda:new.read_media('703d527116d3e3abe834d97eac55f72f0971e6020651b940fdb8fa9fa2e66df2',[]),'unknown_view')]:
        try:fn();record(name,False,{'accepted':True})
        except (EvidenceError,AppError) as e:record(name,e.code==code,{'code':e.code})
    try:old.read_note([]);record('reproduce-v1-invalid-key',False,{})
    except Exception as e:record('reproduce-v1-invalid-key',type(e).__name__=='ProgrammingError',{'type':type(e).__name__,'message':str(e)})
request=out/'bad-note.json';request.write_text('{"note_id":[],"revision_id":null}',encoding='utf-8')
cmd=[sys.executable,'-X','utf8',str(LAB/'workspace_cli_v2.py'),'note','--workspace',str(source),'--request',str(request)]
r=subprocess.run(cmd,cwd=ROOT,capture_output=True,text=True,encoding='utf-8',timeout=30)
(out/'stdout.txt').write_text(r.stdout,encoding='utf-8');(out/'stderr.txt').write_text(r.stderr,encoding='utf-8')
record('actual-v2-cli-invalid-id',r.returncode==2 and json.loads(r.stdout)['code']=='invalid_id' and not r.stderr,{'exit':r.returncode,'stdout':r.stdout})
record('original-database-unchanged',sha((source/'app.sqlite3').read_bytes())==before,{'sha256':before})
report={'passed':all(c['passed'] for c in checks),'count':len(checks),'checks':checks,'scope':'read projection/type boundaries only; no lifecycle rerun','model_runs':0}
(out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'passed':report['passed'],'checks':len(checks),'failed':[c['id'] for c in checks if not c['passed']]}));raise SystemExit(0 if report['passed'] else 1)
