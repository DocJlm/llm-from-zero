"""Actual legacy/shared-database lifecycle, access and process-failure checks."""
from pathlib import Path
import argparse,base64,copy,json,shutil,sqlite3,subprocess,sys,time,traceback
from legacy_bridge_v1 import Runtime,Store,AppError,obj
from evidence_v1 import EvidenceError,sha,canonical
from packet_v3 import FileBundle,full_selector
from workspace_v1 import Workspace,SQLiteBundle
from build_bundle_v1 import LAB,ROOT,new_output

CATALOG='703d527116d3e3abe834d97eac55f72f0971e6020651b940fdb8fa9fa2e66df2'
def read(p):return json.loads(Path(p).read_text(encoding='utf-8'))
def dump(p,v):Path(p).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

def run(output):
    output=new_output(output);started=time.perf_counter();checks=[];complete=False;fatal=None
    source=output/'import-source';shutil.copytree(LAB/'results/bundle-v1',source)
    workspace=output/'workspace';plan=read(LAB/'examples/packet-plan-v1.json');derivations=read(LAB/'examples/derivations-v1.json')
    for name in ['WORKSPACE_CONTRACT_V1.md','legacy_bridge_v1.py','workspace_v1.py','workspace_cli_v1.py','packet_v3.py','workspace_fault_actor_v1.py','probe_workspace_v1.py']:
        shutil.copyfile(LAB/name,output/name)
    dump(output/'inputs.json',{'catalog_sha256':CATALOG,'plan':plan,'derivations':derivations,'task_id':'task-mm','author_review':True,'fault_exits':{'before_commit':73,'after_commit':74}})
    def record(name,ok,actual,expected=None):checks.append({'id':name,'passed':bool(ok),'actual':actual,'expected':expected})
    def reject(name,fn,code):
        try:value=fn();record(name,False,value,{'error':code})
        except (AppError,EvidenceError) as e:record(name,e.code==code,{'error':e.code,'outcome':getattr(e,'outcome',None)},{'error':code})
    def child(name,path,phase,request=None):
        cmd=[sys.executable,'-X','utf8',str(LAB/'workspace_fault_actor_v1.py'),'--workspace',str(path),'--phase',phase]
        if request:cmd+=['--request',str(request)]
        r=subprocess.run(cmd,cwd=ROOT,capture_output=True,text=True,encoding='utf-8',timeout=30)
        (output/(name+'.stdout.txt')).write_text(r.stdout,encoding='utf-8');(output/(name+'.stderr.txt')).write_text(r.stderr,encoding='utf-8')
        return r
    def authored(pid):
        a=read(LAB/'results/packet-first-v1/candidate-authored.json');a['packet_sha256']=pid;return canonical(a)
    try:
        with Runtime(workspace,initialize=True) as legacy:
            task=legacy.create_task(obj('task_create',operation_id='create-mm',task_id='task-mm',title='图像和声音回看'))
        with Workspace(workspace,enable=True) as app:
            record('enable-existing-legacy-task',app.status()['state']['revision']==0,{'task':task,'status':app.status()})
            adopted=app.adopt_bundle(source,CATALOG,0,'adopt-1');record('adopt-real-media',adopted['result']['assets']==4,adopted)
            same=app.adopt_bundle(source,CATALOG,0,'adopt-1');record('adopt-retry-same-receipt',same==adopted,same)
            prepared=app.prepare('task-mm',CATALOG,plan,derivations,'prepare-1');aid=prepared['result']['attempt_id'];pid=prepared['result']['packet_sha256']
            again=app.prepare('task-mm',CATALOG,plan,derivations,'prepare-1');record('prepare-idempotent',again==prepared,{'first':prepared,'retry':again})
            reject('prepare-unknown-task',lambda:app.prepare('missing-task',CATALOG,plan,derivations,'bad-task'),'record_missing')
            with app.store.snapshot() as con:
                state=app._context(con)[2];db=SQLiteBundle(app,con,CATALOG,state);files=FileBundle(source,CATALOG,state['allowed_assets'],state['current_heads']);equal=[]
                for vid,v in files.views.items():
                    c={'view_id':vid,'expected_source_sha256':v['source_sha256'],'selector':full_selector(v)}
                    equal.append({'view':vid,'location_equal':db.resolve(c)==files.resolve(c),'bytes_equal':db.read_view_bytes(vid)==files.read_view_bytes(vid)})
            record('ten-views-file-db-equivalent',all(x['location_equal'] and x['bytes_equal'] for x in equal),equal)
            candidate=authored(pid);submitted=app.submit_candidate(aid,candidate,'submit-1');record('persist-candidate',submitted['result']['mechanical_status']=='passed',submitted)
            record('candidate-retry',app.submit_candidate(aid,candidate,'submit-1')==submitted,app.operation('submit-1'))
            reject('one-candidate-per-attempt',lambda:app.submit_candidate(aid,candidate,'submit-2'),'attempt_already_answered')
            saved1=app.save_note(aid,'study-note',0,'第一次笔记','读者自己的备注','save-1');record('save-unreviewed',saved1['result']['saved_review_state']=='unreviewed',saved1)
            reviews=[{'claim_index':0,'verdict':'supported','reason':'作者检查整页的A1 VALUE为18。'},{'claim_index':1,'verdict':'supported','reason':'这里只引用操作者备注，不声称听到语音。'}]
            reject('review-coverage',lambda:app.review(aid,sha(candidate),0,reviews[:1],None,'bad-review-coverage'),'review_coverage')
            reject('review-candidate-binding',lambda:app.review(aid,'0'*64,0,reviews,None,'bad-review-sha'),'candidate_binding')
            reviewed=app.review(aid,sha(candidate),0,reviews,None,'review-1');record('explicit-author-review',reviewed['result']['overall']=='supported',reviewed)
            note1=app.read_note('study-note');record('later-review-does-not-rewrite-note',note1['note']['review_snapshot']=={'overall':'unreviewed'},note1['note']['review_snapshot'])
            saved2=app.save_note(aid,'study-note',1,'审核后的笔记','第二版读者备注','save-2');record('note-new-revision',saved2['result']['revision']==2 and saved2['result']['saved_review_state']=='supported',saved2)
            oldnote=app.read_note('study-note',saved1['result']['revision_id']);record('old-note-revision-readable',oldnote['note']['revision']==1 and oldnote['note']['review_snapshot']['overall']=='unreviewed',{'revision':oldnote['note']['revision'],'review':oldnote['note']['review_snapshot']})
            reject('note-revision-conflict',lambda:app.save_note(aid,'study-note',0,'wrong','', 'bad-note-rev'),'note_revision_conflict')
            reject('same-operation-different-body',lambda:app.save_note(aid,'study-note',0,'changed','读者自己的备注','save-1'),'operation_conflict')
            record('same-operation-original-revision',app.save_note(aid,'study-note',0,'第一次笔记','读者自己的备注','save-1')==saved1,app.read_note('study-note')['note']['revision'])
            # A second explicit human verdict is a controlled input, not an automatic judge.
            adverse=copy.deepcopy(reviews);adverse[0]['verdict']='unsupported';adverse[0]['reason']='作者控制：测试明确不支持的审核状态如何保存，不用它评价该原问题。'
            app.review(aid,sha(candidate),1,adverse,None,'review-2')
            adverse_note=app.save_note(aid,'adverse-note',0,'保留一个不支持记录','用于学习错误状态','save-adverse')
            record('unsupported-can-be-saved-honestly',adverse_note['result']['saved_review_state']=='unsupported',adverse_note)
            writer=child('legacy-writer-blocked',workspace,'legacy_writer');writer_result=json.loads(writer.stdout)
            reader=child('legacy-reader-allowed',workspace,'legacy_reader');reader_result=json.loads(reader.stdout)
            record('legacy-writer-lock-shared',writer.returncode==0 and writer_result=={'opened':False,'code':'workspace_busy'},writer_result)
            record('legacy-reader-with-mm-writer',reader.returncode==0 and reader_result['opened'] and 'task-mm' in reader_result['tasks'],reader_result)
            # A real app database reader makes DELETE-journal COMMIT busy, followed by rollback.
            blocker=sqlite3.connect(app.store.path,autocommit=True);blocker.execute('BEGIN');blocker.execute('SELECT COUNT(*) FROM mm_records').fetchone()
            try:reject('commit-busy-rollback',lambda:app.save_note(aid,'busy-note',0,'busy','', 'save-busy'),'transaction_not_committed')
            finally:blocker.execute('ROLLBACK');blocker.close()
            record('busy-note-and-receipt-absent',app.operation('save-busy')['outcome']=='not_found',app.operation('save-busy'))
        # Copy only after all handles closed: actual crash actor writes its own database copy.
        fault_request={'attempt_id':aid,'note_id':'fault-note','expected_note_revision':0,'title':'故障点笔记','annotation':'','operation_id':'save-fault'}
        fault_json=output/'fault-request.json';dump(fault_json,fault_request)
        for phase,expected_exit in [('before_commit',73),('after_commit',74)]:
            dest=output/('fault-'+phase);shutil.copytree(workspace,dest)
            r=child('fault-'+phase,dest,phase,fault_json)
            journal_before=(dest/'app.sqlite3-journal').exists()
            with Workspace(dest,writable=True) as recovery:
                receipt=recovery.operation('save-fault')
                if phase=='before_commit':
                    visible=recovery.store.connection.execute("SELECT COUNT(*) FROM mm_heads WHERE kind='note' AND id='fault-note'").fetchone()[0]
                    ok=r.returncode==expected_exit and receipt['outcome']=='not_found' and visible==0
                    result={'exit':r.returncode,'journal_before_reopen':journal_before,'receipt':receipt,'note_count':visible}
                else:
                    first=recovery.read_note('fault-note');retry=recovery.save_note(**fault_request);after=recovery.read_note('fault-note')
                    ok=r.returncode==expected_exit and receipt['outcome']=='committed' and first==after and after['note']['revision']==1 and retry==receipt
                    result={'exit':r.returncode,'journal_before_reopen':journal_before,'receipt':receipt,'retry':retry,'note_revision':after['note']['revision']}
                record('actual-process-'+phase,ok,result)
        # Demonstrate evidence is in SQLite, not dependent on the adopted external path.
        (source/'assets/page-01.png').write_bytes(b'outside file changed after adoption')
        with Workspace(workspace,writable=True) as app:
            media=app.read_media(CATALOG,'page-01-full')
            record('media-survives-external-path-change',sha(media['bytes'])=='90acec4dd7491be06cf08c55740beb9351b9c49ac699f8a454675c288d6e5c33',{'bytes':len(media['bytes']),'sha256':sha(media['bytes'])})
            all_ids=app.status()['state']['allowed_assets'];app.set_access(['page-01','page-02'],1,'access-revoke')
            hidden=app.read_note('study-note');hidden_attempt=app.read_attempt(aid);receipt=app.operation('save-2')
            record('revoke-redacts-content-and-digests',set(hidden)=={'note_id','visibility'} and set(hidden_attempt)=={'attempt_id','visibility'} and set(receipt)=={'namespace','operation_id','outcome','visibility'}, {'note':hidden,'attempt':hidden_attempt,'receipt':receipt})
            reject('save-revoked',lambda:app.save_note(aid,'revoked-note',0,'revoked','', 'save-revoked'),'source_forbidden')
            reject('review-revoked',lambda:app.review(aid,sha(candidate),2,reviews,None,'review-revoked'),'source_forbidden')
            # Re-adoption does not silently re-grant a previously revoked ID.
            app.adopt_bundle(LAB/'results/bundle-v1',CATALOG,2,'adopt-again')
            record('readopt-keeps-revocation',app.status()['state']['allowed_assets']==['page-01','page-02'],app.status()['state'])
            app.set_access(all_ids,3,'access-restore')
        # Make a separate declared version by replacing page01 assets/views with page02 equivalents.
        variant=output/'variant-bundle';shutil.copytree(LAB/'results/bundle-v1',variant)
        catalog=read(variant/'catalog.json');assets={a['asset_id']:a for a in catalog['assets']};views={v['view_id']:v for v in catalog['views']}
        assets['page-01']['identity']=copy.deepcopy(assets['page-02']['identity'])
        shutil.copyfile(variant/'assets/page-02.png',variant/'assets/page-01.png')
        for suffix in ['full','context','number']:
            left=views['page-01-'+suffix];right=views['page-02-'+suffix]
            left['identity']=copy.deepcopy(right['identity']);left['source_sha256']=assets['page-02']['identity']['sha256']
            if suffix!='full':shutil.copyfile(variant/right['path'],variant/left['path'])
        dump(variant/'catalog.json',catalog);variant_sha=sha((variant/'catalog.json').read_bytes())
        with Workspace(workspace,writable=True) as app:
            app.adopt_bundle(variant,variant_sha,4,'adopt-version2');historical=app.read_note('study-note')
            record('historical-readable-not-current',historical['visibility']=='historical' and historical['note']['revision']==2,{'visibility':historical['visibility'],'note_revision':historical['note']['revision']})
            reject('save-stale',lambda:app.save_note(aid,'stale-note',0,'stale','', 'save-stale'),'source_stale')
            record('old-media-remains-exact',sha(app.read_media(CATALOG,'page-01-full')['bytes'])==media['location']['source_sha256'],app.read_media(CATALOG,'page-01-full')['location'])
            second=app.prepare('task-mm',variant_sha,plan,derivations,'prepare-bad');bad_aid=second['result']['attempt_id']
            bad=app.submit_candidate(bad_aid,b'{"x":1,"x":2}','submit-bad')
            record('bad-candidate-recorded-not-approved',bad['outcome']=='committed' and bad['result']['mechanical_status']=='rejected',bad)
            reject('bad-candidate-not-saveable',lambda:app.save_note(bad_aid,'bad-note',0,'bad','', 'save-bad'),'candidate_not_passed')
            good=app.prepare('task-mm',variant_sha,plan,derivations,'prepare-current');current_aid=good['result']['attempt_id'];current_raw=authored(good['result']['packet_sha256'])
            app.submit_candidate(current_aid,current_raw,'submit-current')
        with Runtime(workspace,writable=True) as legacy:
            legacy.update_policy(obj('policy_update',operation_id='disable-mm-flags',expected_revision=1,allowed_collections=['course'],denied_documents=[],allow_note_write=False,allow_review=False))
        with Workspace(workspace,writable=True) as app:
            reject('legacy-write-policy-applies',lambda:app.save_note(current_aid,'flag-note',0,'flags','', 'save-flags'),'note_write_forbidden')
            reject('legacy-review-policy-applies',lambda:app.review(current_aid,sha(current_raw),0,reviews,None,'review-flags'),'review_forbidden')
        # Corruption tests affect separate closed copies only.
        damaged=output/'damaged-blob';shutil.copytree(workspace,damaged)
        con=sqlite3.connect(damaged/'app.sqlite3');con.execute('UPDATE mm_blobs SET body=? WHERE sha256=?',(b'broken','90acec4dd7491be06cf08c55740beb9351b9c49ac699f8a454675c288d6e5c33'));con.commit();con.close()
        with Workspace(damaged) as app:reject('blob-corruption-detected',lambda:app.read_media(CATALOG,'page-01-full'),'blob_digest')
        damaged_record=output/'damaged-record';shutil.copytree(workspace,damaged_record)
        con=sqlite3.connect(damaged_record/'app.sqlite3');con.execute("UPDATE mm_records SET payload=? WHERE kind='note' AND id=?",(b'{}',saved2['result']['revision_id']));con.commit();con.close()
        with Workspace(damaged_record) as app:reject('record-corruption-detected',lambda:app.read_note('study-note'),'record_digest')
        with Runtime(workspace) as legacy:record('legacy-still-reads-tasks',legacy.tasks()['items'][0]['task_id']=='task-mm',legacy.tasks())
        # A real read-only CLI must not mutate the business database.
        before=sha((workspace/'app.sqlite3').read_bytes());cmd=[sys.executable,'-X','utf8',str(LAB/'workspace_cli_v1.py'),'status','--workspace',str(workspace)]
        r=subprocess.run(cmd,cwd=ROOT,capture_output=True,text=True,encoding='utf-8',timeout=30)
        (output/'status-cli.stdout.txt').write_text(r.stdout,encoding='utf-8');(output/'status-cli.stderr.txt').write_text(r.stderr,encoding='utf-8')
        record('read-only-cli-no-write',r.returncode==0 and sha((workspace/'app.sqlite3').read_bytes())==before,{'exit':r.returncode,'stdout':r.stdout})
        complete=True
    except BaseException as exc:
        fatal={'type':type(exc).__name__,'error':str(exc),'traceback':traceback.format_exc()}
    report={'passed':complete and all(x['passed'] for x in checks),'matrix_completed':complete,'count':len(checks),'checks':checks,'fatal':fatal,
            'python':sys.version,'sqlite':sqlite3.sqlite_version,'elapsed_seconds':time.perf_counter()-started,'model_runs':0,'optimizer_calls':0,'GPU_used':False,'scope':'real local SQLite integration and controlled process exits; not power-loss durability'}
    dump(output/'report.json',report)
    files=[{'path':p.relative_to(output).as_posix(),'bytes':len(p.read_bytes()),'sha256':sha(p.read_bytes())} for p in sorted(output.rglob('*')) if p.is_file()]
    dump(output/'manifest.json',{'files':files})
    return {'passed':report['passed'],'matrix_completed':complete,'checks':len(checks),'failed':[x['id'] for x in checks if not x['passed']],'fatal':fatal,'output':output.relative_to(ROOT).as_posix()}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True);args=p.parse_args();result=run(args.output);print(json.dumps(result,ensure_ascii=False));raise SystemExit(0 if result['passed'] else 1)
