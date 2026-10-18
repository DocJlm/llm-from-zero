"""Supplement explicit contract edges without repeating the first lifecycle/crash matrix."""
from pathlib import Path
import argparse,base64,copy,json,sqlite3,time
from build_bundle_v1 import LAB,ROOT,new_output
from legacy_bridge_v1 import Runtime,AppError,obj
from evidence_v1 import EvidenceError,sha,canonical
from workspace_v1 import Workspace

CATALOG='703d527116d3e3abe834d97eac55f72f0971e6020651b940fdb8fa9fa2e66df2'
def read(p):return json.loads(Path(p).read_text(encoding='utf-8'))
def old_records(path):
    con=sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro',uri=True)
    try:
        tables=[r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'mm_%' ORDER BY name")]
        result={}
        for table in tables:
            # Names come only from this test's freshly-created legacy schema.
            rows=[[{'bytes_hex':bytes(v).hex()} if isinstance(v,bytes) else v for v in row] for row in con.execute('SELECT * FROM "'+table+'" ORDER BY rowid')]
            result[table]={'rows':len(rows),'sha256':sha(canonical(rows))}
        return result
    finally:con.close()

def run(output):
    output=new_output(output);checks=[];workspace=output/'workspace'
    def record(name,ok,actual,expected=None):checks.append({'id':name,'passed':bool(ok),'actual':actual,'expected':expected})
    def reject(name,fn,code):
        try:actual=fn();record(name,False,actual,code)
        except (AppError,EvidenceError) as e:record(name,e.code==code,{'code':e.code,'outcome':getattr(e,'outcome',None)},code)
    with Runtime(workspace,initialize=True) as old:old.create_task(obj('task_create',operation_id='create-edge',task_id='edge-task',title='限定边界'))
    baseline=old_records(workspace/'app.sqlite3')
    plan=read(LAB/'examples/packet-plan-v1.json');notes=read(LAB/'examples/derivations-v1.json')
    with Workspace(workspace,enable=True) as app:
        app.adopt_bundle(LAB/'results/bundle-v1',CATALOG,0,'adopt')
        reject('state-version-conflict',lambda:app.set_access(['page-01'],0,'bad-state'),'state_revision_conflict')
        prepared=app.prepare('edge-task',CATALOG,plan,notes,'prepare');aid=prepared['result']['attempt_id'];pid=prepared['result']['packet_sha256']
        candidate=read(LAB/'results/packet-first-v1/candidate-authored.json');candidate['packet_sha256']=pid;raw=canonical(candidate)
        app.submit_candidate(aid,raw,'submit')
        review=[{'claim_index':0,'verdict':'supported','reason':'作者按原图核对。'},{'claim_index':1,'verdict':'unknown','reason':'作者控制：保留未知判读以测试存储。'}]
        duplicate=copy.deepcopy(review);duplicate[1]['claim_index']=0
        reject('duplicate-review-index',lambda:app.review(aid,sha(raw),0,duplicate,None,'review-duplicate'),'review_coverage')
        boolean=copy.deepcopy(review);boolean[0]['claim_index']=False
        reject('boolean-review-index',lambda:app.review(aid,sha(raw),0,boolean,None,'review-boolean'),'review_coverage')
        done=app.review(aid,sha(raw),0,review,None,'review')
        record('unknown-review-preserved',done['result']['overall']=='unknown',done)
        reject('review-revision-conflict',lambda:app.review(aid,sha(raw),0,review,None,'review-old-revision'),'review_revision_conflict')
        saved=app.save_note(aid,'edge-note',0,'未知记录','读者注释','save');record('unknown-note-snapshot',saved['result']['saved_review_state']=='unknown',saved)
        # Zero claims has a distinct not_applicable review; a reason is still mandatory.
        p=app.prepare('edge-task',CATALOG,plan,notes,'prepare-insufficient');a=p['result']['attempt_id'];raw0=canonical({'packet_sha256':p['result']['packet_sha256'],'answer_type':'insufficient','claims':[],'follow_up':'当前没有语音转写。'})
        app.submit_candidate(a,raw0,'submit-insufficient')
        reject('no-claims-needs-reason',lambda:app.review(a,sha(raw0),0,[],None,'review-empty-reason'),'invalid_reason')
        r=app.review(a,sha(raw0),0,[],'没有待判读主张，不能据此算全对。','review-no-claims')
        record('no-claims-not-applicable',r['result']['overall']=='not_applicable',r)
        # Invalid UTF-8 is retained exactly and is never exposed as a fake raw string.
        p=app.prepare('edge-task',CATALOG,plan,notes,'prepare-invalid-bytes');a=p['result']['attempt_id'];app.submit_candidate(a,b'\xff','submit-invalid-bytes')
        seen=app.read_attempt(a)
        record('invalid-bytes-exact-base64',base64.b64decode(seen['candidate_body_base64'])==b'\xff' and seen['candidate_text_preview'] is None and seen['candidate']['check']['mechanical_status']=='rejected',{'body_base64':seen['candidate_body_base64'],'preview':seen['candidate_text_preview'],'check':seen['candidate']['check']})
        before_file=sha((workspace/'app.sqlite3').read_bytes());app.read_note('edge-note');app.operation('save');app.read_media(CATALOG,'page-01-full')
        record('read-only-operations-do-not-write',sha((workspace/'app.sqlite3').read_bytes())==before_file,{'before_sha256':before_file,'after_sha256':sha((workspace/'app.sqlite3').read_bytes())})
        after=old_records(workspace/'app.sqlite3');record('all-legacy-table-records-unchanged',after==baseline,{'before':baseline,'after':after})
        app.set_access(['page-02','audio-01','audio-02'],1,'revoke-page')
        reject('media-read-revoked',lambda:app.read_media(CATALOG,'page-01-full'),'source_forbidden')
        # Test-only other-owner task, created through the old store in this disposable DB.
        with app.store.transaction() as con:
            foreign=copy.deepcopy(app.store.get(con,'tasks','edge-task'));foreign['task_id']='foreign-task';foreign['owner_id']='other-reader';app.store.put(con,'tasks','foreign-task',foreign)
        reject('legacy-task-owner-enforced',lambda:app.prepare('foreign-task',CATALOG,plan,notes,'foreign-prepare'),'task_scope')
    first=LAB/'results/workspace-first-v1/workspace/app.sqlite3';before=sha(first.read_bytes())
    con=sqlite3.connect(first.resolve().as_uri()+'?mode=ro',uri=True)
    try:
        count=con.execute("SELECT COUNT(*) FROM mm_heads WHERE kind='note' AND id='busy-note'").fetchone()[0]
        operations=con.execute("SELECT COUNT(*) FROM mm_records WHERE kind='operation' AND id='save-busy'").fetchone()[0]
    finally:con.close()
    record('first-busy-rollback-note-and-receipt-absent',count==operations==0 and sha(first.read_bytes())==before,{'note_count':count,'operation_count':operations,'first_database_sha256':before})
    report={'passed':all(c['passed'] for c in checks),'count':len(checks),'checks':checks,'model_runs':0,'scope':'supplementary boundaries; no rerun of first42 lifecycle cases'}
    (output/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'passed':report['passed'],'checks':len(checks),'failed':[c['id'] for c in checks if not c['passed']]}));return 0 if report['passed'] else 1
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True);args=p.parse_args();raise SystemExit(run(args.output))
