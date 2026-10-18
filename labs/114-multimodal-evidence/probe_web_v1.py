"""Exercise the actual authenticated HTTP boundary and shared media/note operations."""
from pathlib import Path
import argparse,base64,http.client,json,shutil,sys,time,traceback
from build_bundle_v1 import LAB,ROOT,new_output
from web_service_v1 import WebService
from evidence_v1 import canonical,sha

def run(output):
    out=new_output(output);checks=[];calls=[];service=None;passed=False
    (out/'source').mkdir()
    for name in ['WEB_APPLICATION_CONTRACT_V1.md','web_workspace_v1.py','web_service_v1.py','web_cli_v1.py','web-assets-v1.json','probe_web_v1.py']:shutil.copyfile(LAB/name,out/'source'/name)
    def good(name,value,details=None):
        checks.append({'id':name,'passed':bool(value),'details':details});assert value,name
    def request(method,path,body=None,auth=True,headers=None):
        conn=http.client.HTTPConnection('127.0.0.1',service.port,timeout=10)
        send={} if not auth else {'Authorization':'Bearer '+service.capability}
        if body is not None:send['Content-Type']='application/json; charset=utf-8'
        send.update(headers or {});raw=canonical(body) if body is not None else None
        conn.request(method,path,body=raw,headers=send);response=conn.getresponse();data=response.read();metadata=dict(response.getheaders());status=response.status;conn.close()
        parsed=json.loads(data) if metadata.get('Content-Type','').startswith('application/json') else data
        calls.append({'method':method,'path':path,'request_bytes':len(raw or b''),'authenticated':auth,'status':status,'response_bytes':len(data),'response_sha256':sha(data)})
        return status,parsed,metadata
    try:
        w=out/'workspace';config={'qwen':{'python':str(ROOT/'.venv-resolution/Scripts/python.exe'),'model_dir':str(ROOT/'.references/multimodal-resolution/qwen2-vl-code-v1/model')}}
        service=WebService(w,initialize=True,configuration=config);service.start()
        status,body,headers=request('GET','/',auth=False)
        good('actual_static_build_served',status==200 and b'id="app"' in body and headers['Cache-Control']=='no-store')
        good('blob_media_CSP_and_frame_boundary',"media-src 'self' blob:" in headers['Content-Security-Policy'] and "frame-ancestors 'none'" in headers['Content-Security-Policy'])
        status,body,_=request('GET','/api/library',auth=False);good('missing_capability_refused',status==401)
        status,body,_=request('GET','/api/library',headers={'Origin':'https://unrelated.invalid'});good('foreign_origin_refused',status==403)
        status,body,_=request('GET','/api/library',headers={'Host':'evil.invalid'});good('foreign_host_refused',status==403)
        status,body,_=request('GET','/%2e%2e/.env');good('static_path_escape_refused',status==404)
        status,body,_=request('GET','/api/media?path=C%3A%2Fsecret.txt');good('media_arbitrary_path_refused',status==400)
        status,body,_=request('GET','/api/library');good('empty_workspace_actual_state',status==200 and body['tasks']==[] and body['bundles']==[])
        task={'task_id':'web-task','title':'从原件理解分母 <b>按文字显示</b>','operation_id':'web-task-create'}
        status,created,_=request('POST','/api/task',task);good('old_task_created_by_HTTP',status==200 and created['task_id']=='web-task')
        source=(LAB/'material-b-v1/page-summary.png').read_bytes();sound=(LAB/'material-b-v1/speech-main.wav').read_bytes()
        assets=[{'asset_id':aid,'kind':kind,'body_base64':base64.b64encode(raw).decode(),'sha256':sha(raw),'provenance':label} for aid,kind,raw,label in [('Page','image',source,'读者新图页'),('Voice','audio',sound,'原始TTS讲解；听核待完成')]]
        upload={'assets':assets,'expected_state_revision':0,'operation_id':'web-upload'}
        status,receipt,_=request('POST','/api/upload',upload);good('byte_upload_committed',status==200 and receipt['outcome']=='committed')
        bid=receipt['result']['bundle_id'];status,repeated,_=request('POST','/api/upload',upload);good('upload_retry_exact_receipt',status==200 and repeated==receipt)
        changed={**upload,'assets':[{**assets[0],'provenance':'changed'},assets[1]]};status,body,_=request('POST','/api/upload',changed);good('same_upload_id_changed_content_refused',status==409)
        status,body,_=request('GET','/api/media?bundle_id='+bid+'&view_id=Page-full');good('image_bytes_from_database',status==200 and body==source)
        status,body,_=request('GET','/api/media?bundle_id='+bid+'&view_id=Voice-full');good('WAV_bytes_from_database',status==200 and body==sound)
        derive={'bundle_id':bid,'view_id':'Page-full','new_view_id':'Page-region','selector':{'kind':'image','units':'pixel','box':[70,580,1120,1080]},'expected_state_revision':1,'operation_id':'derive-web'}
        status,derived,_=request('POST','/api/derive',derive);good('user_selection_creates_view',status==200 and derived['result']['views']==3)
        bid2=derived['result']['bundle_id'];status,lib,_=request('GET','/api/library');good('library_shows_source_and_new_view',status==200 and lib['state']['revision']==2 and any(b['bundle_id']==bid2 and len(b['views'])==3 for b in lib['bundles']))
        plan={'question':'两种比例分别比较什么？','route':'image','items':[{'slot_id':'I1','view_id':'Page-full','use':'image','derivation_id':None}],
            'budget':{'max_items':8,'max_image_bytes':1048576,'max_text_utf8':8192,'max_wire_bytes':1048576}}
        prepared={'task_id':'web-task','bundle_id':bid2,'plan':plan,'derivations':[],'operation_id':'prepare-web'}
        status,rec,_=request('POST','/api/prepare',prepared);good('HTTP_prepared_actual_packet',status==200);aid=rec['result']['attempt_id']
        observed={'answer_type':'answer','claims':[{'text':'6/9是已回答题中的比例；6/12保留全部问题。','citations':[{'slot_id':'I1','kind':'image_region','selector':derive['selector']}]}],'follow_up':None}
        status,rec,_=request('POST','/api/candidate',{'attempt_id':aid,'answer':observed,'operation_id':'observe-web'});good('operator_answer_checked_not_generated',status==200 and rec['result']['mechanical_status']=='passed')
        status,view,_=request('GET','/api/attempt?attempt_id='+aid);good('candidate_origin_and_source_binding',status==200 and view['candidate']['origin']=='operator_supplied' and view['review'] is None and view['model_status'] is None)
        status,rec,_=request('POST','/api/review',{'attempt_id':aid,'expected_candidate_sha256':view['candidate']['raw_sha256'],'expected_review_revision':0,'claim_reviews':[{'claim_index':0,'verdict':'supported','reason':'作者HTTP控制：对照原图两个分母说明。'}],'no_claims_reason':None,'operation_id':'review-web'})
        good('explicit_review_separate_from_save',status==200 and rec['result']['revision']==1)
        save={'attempt_id':aid,'note_id':'web-note','expected_note_revision':0,'title':'分母笔记','annotation':'自己的理解，与原答分开。','operation_id':'save-web'}
        status,saved,_=request('POST','/api/save',save);good('note_and_receipt_committed',status==200 and saved['result']['revision']==1)
        status,same,_=request('GET','/api/operation?operation_id=save-web');good('read_original_save_receipt',status==200 and same==saved)
        status,note,_=request('GET','/api/note?note_id=web-note');good('reopened_note_has_review_snapshot',status==200 and note['note']['review_snapshot']['overall']=='supported')
        status,r2,_=request('POST','/api/save',{**save,'expected_note_revision':1,'annotation':'第二版注释','operation_id':'save-web-r2'})
        status,history,_=request('GET','/api/note-history?note_id=web-note');good('both_note_revisions_available',status==200 and [r['revision'] for r in history['revisions']]==[2,1])
        status,old_note,_=request('GET','/api/note?note_id=web-note&revision_id='+note['note']['revision_id']);good('old_revision_not_rewritten',status==200 and old_note['note']['annotation']==save['annotation'])
        status,r,_=request('POST','/api/prepare',{**prepared,'operation_id':'prepare-job'});job_aid=r['result']['attempt_id']
        status,j,_=request('POST','/api/generate',{'attempt_id':job_aid,'operation_id':'job-web'});good('configured_background_process_accepted',status==200)
        status,j2,_=request('POST','/api/generate',{'attempt_id':job_aid,'operation_id':'job-web'});good('running_job_retry_not_duplicate',status==200 and j2['operation_id']==j['operation_id'])
        deadline=time.monotonic()+60
        while time.monotonic()<deadline:
            _,jobs,_=request('GET','/api/library')
            if jobs['jobs'] and jobs['jobs'][-1]['state']!='running':break
            time.sleep(.2)
        good('missing_weight_worker_recorded_failure',jobs['jobs'][-1]['state']=='failed' and jobs['jobs'][-1]['exit_code']==3)
        status,failed,_=request('GET','/api/attempt?attempt_id='+job_aid);good('model_failure_visible_without_fake_candidate',status==200 and failed['candidate'] is None and failed['model_status']['report']['error']['code']=='model_file_missing')
        status,rec,_=request('POST','/api/access',{'allowed_assets':['Voice'],'expected_state_revision':2,'operation_id':'hide-page'});good('explicit_visibility_update',status==200)
        status,body,_=request('GET','/api/media?bundle_id='+bid+'&view_id=Page-full');good('revoked_media_refused',status==403)
        status,body,_=request('GET','/api/note?note_id=web-note');good('revoked_note_content_hidden',status==200 and body=={'note_id':'web-note','visibility':'redacted'})
        status,body,_=request('GET','/api/library');good('revoked_library_removes_labels',all('label' not in v for b in body['bundles'] for v in b['views'] if v['source_id']=='Page'))
        service.close();service=None
        service=WebService(w);service.start();status,after,_=request('GET','/api/library');good('reopened_service_reads_persistent_state',status==200 and after['state']['revision']==3 and len(after['notes'])==1 and after['jobs'][-1]['state']=='failed')
        passed=True
    except BaseException as exc:
        (out/'failure.txt').write_text(traceback.format_exc(),encoding='utf-8');checks.append({'id':'fatal','passed':False,'error':repr(exc)})
    finally:
        if service:service.close()
    (out/'report.json').write_text(json.dumps({'passed':passed,'checks':checks,'calls':calls,'capabilities_recorded':False,'model_generate_runs':0,'scope':'real local HTTP and missing-weight subprocess; no browser or installed package claim'},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'passed':passed,'checks':len(checks),'HTTP_calls':len(calls)}));return 0 if passed else 1

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True);args=p.parse_args();raise SystemExit(run(args.output))
