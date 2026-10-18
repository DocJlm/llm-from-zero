"""Install the actual wheel outside the checkout and exercise its public boundaries."""
from pathlib import Path
import argparse,base64,hashlib,json,os,shutil,socket,subprocess,sys,tempfile,time,traceback,urllib.error,urllib.request

LAB=Path(__file__).resolve().parent;ROOT=LAB.parents[1]
sha=lambda b:hashlib.sha256(b).hexdigest()
def dump(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')

def main():
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);a=p.parse_args()
    out=a.output.resolve();out.mkdir(parents=True,exist_ok=False);shutil.copyfile(Path(__file__),out/Path(__file__).name)
    external=Path(tempfile.mkdtemp(prefix='lab114-installed-'));assert not external.is_relative_to(ROOT)
    work=external/'work';work.mkdir();venv=external/'venv';workspace=work/'study'
    env={k:v for k,v in os.environ.items() if k.upper() not in ('PYTHONPATH','PYTHONHOME')};env.update(PYTHONUTF8='1',PYTHONIOENCODING='utf-8',PYTHONDONTWRITEBYTECODE='1')
    checks=[];commands=[];calls=[];process=None;session=None;handles=[];private_tokens=[]
    report={'passed':False,'outside_checkout':str(external),'checks':checks,'commands':commands,'calls':calls,'ASR_recognition':False,'VLM_generation':False,'weights_downloaded':False,'public_release':False}
    def check(name,ok,details=None):
        checks.append({'id':name,'passed':bool(ok),'details':details});dump(out/'report.json',report)
        if not ok:raise AssertionError(name)
    def run(argv,expected=0):
        r=subprocess.run(list(map(str,argv)),cwd=work,env=env,capture_output=True,timeout=180)
        i=len(commands);(out/f'command-{i:02d}.stdout').write_bytes(r.stdout);(out/f'command-{i:02d}.stderr').write_bytes(r.stderr)
        commands.append({'argv':list(map(str,argv)),'cwd':str(work),'exit_code':r.returncode,'stdout_file':f'command-{i:02d}.stdout','stderr_file':f'command-{i:02d}.stderr'})
        dump(out/'report.json',report);print('command',i,'exit',r.returncode,flush=True)
        assert r.returncode==expected,(i,r.returncode,r.stderr[-1000:].decode('utf-8',errors='replace'));return r
    def start(number,initialize=False):
        nonlocal process,session
        connection=external/f'connection-{number}.json';stop=external/f'stop-{number}';assert not connection.exists() and not stop.exists()
        stdout=(out/f'server-{number}.stdout').open('wb');stderr=(out/f'server-{number}.stderr').open('wb');handles.extend([stdout,stderr])
        argv=[str(exe),'serve','--workspace',str(workspace),'--connection-file',str(connection),'--stop-file',str(stop),'--qwen-python',str(python),'--qwen-model-dir',str(work/'missing-qwen'),'--asr-python',str(python),'--whisper-source-dir',str(work/'missing-whisper'),'--whisper-weights',str(work/'missing-tiny.pt')]
        if initialize:argv.append('--initialize')
        process=subprocess.Popen(argv,cwd=work,env=env,stdout=stdout,stderr=stderr,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        deadline=time.monotonic()+20
        while not connection.exists() and process.poll() is None and time.monotonic()<deadline:time.sleep(.05)
        check('installed_server_started_'+str(number),connection.exists() and process.poll() is None)
        session=json.loads(connection.read_text(encoding='utf-8'));session['stop']=str(stop);private_tokens.append(session['capability'].encode())
        report.setdefault('server_processes',[]).append({'pid':process.pid,'number':number,'origin':session['origin'],'command':argv,'started':True})
    def stop_server():
        nonlocal process
        if process is None:return
        if process.poll() is None and session:Path(session['stop']).write_text('stop',encoding='ascii')
        try:code=process.wait(timeout=15)
        except subprocess.TimeoutExpired:
            process.kill();process.wait(timeout=10);raise
        report['server_processes'][-1]['exit_code']=code
        check('installed_server_stopped_'+str(report['server_processes'][-1]['number']),code==0)
        process=None
        for h in handles:
            if not h.closed:h.close()
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    def request(path,body=None,auth=True):
        payload=None if body is None else json.dumps(body,ensure_ascii=False,separators=(',',':')).encode()
        headers={'Content-Type':'application/json','Origin':session['origin']}
        if auth:headers['Authorization']='Bearer '+session['capability']
        q=urllib.request.Request(session['origin']+path,data=payload,headers=headers)
        try:
            with opener.open(q,timeout=15) as r:status=r.status;raw=r.read();mime=r.headers.get('Content-Type','')
        except urllib.error.HTTPError as e:status=e.code;raw=e.read();mime=e.headers.get('Content-Type','')
        calls.append({'method':'GET' if body is None else 'POST','path':path,'status':status,'bytes':len(raw),'sha256':sha(raw)})
        return status,json.loads(raw) if 'application/json' in mime else raw
    def success(path,body=None):
        status,value=request(path,body);assert status==200,(path,status,value);return value
    def job_done(operation):
        deadline=time.monotonic()+30
        while time.monotonic()<deadline:
            value=success('/api/library');job=next((j for j in value['jobs'] if j['operation_id']==operation),None)
            if job and job['state']!='running':return job,value
            time.sleep(.1)
        raise TimeoutError(operation)
    try:
        wheel=LAB/'results/distribution-build-v2/llm_evidence_assistant-0.1.0.dev1-py3-none-any.whl'
        legacy=ROOT/'labs/96-assistant-delivery/results/release-build-v7/llm_study_assistant-0.1.0.dev1-py3-none-any.whl'
        check('exact_legacy_wheel',sha(legacy.read_bytes())=='0d82e3cc827d95a06899b5409d361751c01f4fefdc0e1a649611a934bffb4a06')
        report['wheels']=[{'path':str(f),'sha256':sha(f.read_bytes())} for f in (wheel,legacy)]
        run([sys.executable,'-m','venv',venv]);python=venv/'Scripts/python.exe';exe=venv/'Scripts/llm-evidence.exe'
        run([python,'-I','-m','pip','install','--disable-pip-version-check','--index-url','https://pypi.org/simple','--report',out/'pip-install-report.json',legacy,wheel])
        run([python,'-I','-m','pip','check'])
        packages=json.loads(run([python,'-I','-m','pip','list','--format=json','--disable-pip-version-check']).stdout)
        report['installed_versions']=packages;names={x['name'].lower() for x in packages}
        check('no_model_framework_in_base_install',not names.intersection({'torch','transformers','openai-whisper','numpy'}))
        doctor=json.loads(run([exe,'doctor']).stdout);report['doctor']=doctor
        package=Path(doctor['release']['package_root']);check('installed_package_outside_checkout',package.is_relative_to(venv) and not package.is_relative_to(ROOT))
        check('installed_doctor_resources_and_versions',doctor['web_assets']==4 and doctor['dependencies']=={'llm-study-assistant':'0.1.0.dev1','Pillow':'12.3.0','jsonschema':'4.26.0'})
        check('module_and_console_entry_agree',json.loads(run([python,'-I','-m','llm_evidence_assistant','doctor']).stdout)==doctor)
        (work/'evidence_v1.py').write_text("raise RuntimeError('bare source import used')\n",encoding='utf-8')
        run([python,'-m','llm_evidence_assistant','doctor']);check('bare_module_in_cwd_does_not_shadow_relative_imports',True)
        for command in ('workspace','model','asr','import','resolve'):run([exe,command,'--help'])
        page=(LAB/'material-b-v1/page-summary.png').read_bytes();sound=(LAB/'material-b-v1/speech-main.wav').read_bytes();(work/'page.png').write_bytes(page);(work/'speech.wav').write_bytes(sound)
        imported={'schema':'lab114.import.v1','assets':[{'asset_id':'LocalPage','kind':'image','path':'page.png','expected_sha256':sha(page),'provenance':'author original install control'}],'views':[{'view_id':'LocalPage-full','source_id':'LocalPage','selector':{'kind':'full'}}]}
        dump(work/'import.json',imported);bundle=work/'cli-bundle';imp=json.loads(run([exe,'import','--request',work/'import.json','--output',bundle]).stdout)
        dump(work/'state.json',{'allowed_assets':['LocalPage'],'current_heads':{'LocalPage':sha(page)}})
        dump(work/'locator.json',{'view_id':'LocalPage-full','expected_source_sha256':sha(page),'selector':{'kind':'image','units':'pixel','box':[70,580,1120,1080]}})
        loc=json.loads(run([exe,'resolve','--bundle',bundle,'--catalog-sha256',imp['result']['catalog_sha256'],'--state',work/'state.json','--candidate',work/'locator.json']).stdout)
        check('installed_import_and_locator_real_pixels',loc['source_pixel_cover']==[70,580,1120,1080])
        start(1,True)
        status,_=request('/api/library',auth=False);check('installed_capability_required',status==401)
        static=success('/');check('installed_frontend_is_packaged_bytes',static==(package/'web-v1/index.html').read_bytes())
        success('/api/task',{'task_id':'installed-task','title':'安装版的分母笔记','operation_id':'installed-task-create'})
        assets=[{'asset_id':i,'kind':kind,'body_base64':base64.b64encode(raw).decode(),'sha256':sha(raw),'provenance':label} for i,kind,raw,label in [('InstalledPage','image',page,'作者原创图页'),('InstalledVoice','audio',sound,'作者TTS；听核待完成')]]
        adopted=success('/api/upload',{'assets':assets,'expected_state_revision':0,'operation_id':'installed-upload'});bid=adopted['result']['bundle_id']
        check('installed_media_exact_original_bytes',success('/api/media?bundle_id='+bid+'&view_id=InstalledPage-full')==page and success('/api/media?bundle_id='+bid+'&view_id=InstalledVoice-full')==sound)
        derived=success('/api/derive',{'bundle_id':bid,'view_id':'InstalledPage-full','new_view_id':'Installed-region','selector':{'kind':'image','units':'pixel','box':[70,580,1120,1080]},'expected_state_revision':1,'operation_id':'installed-region'})
        check('installed_new_view_preserves_original',derived['result']['views']==3 and success('/api/media?bundle_id='+bid+'&view_id=InstalledPage-full')==page)
        plan={'question':'为什么六要分别除以九和十二？','route':'image','items':[{'slot_id':'I1','view_id':'InstalledPage-full','use':'image','derivation_id':None}],'budget':{'max_items':8,'max_image_bytes':1048576,'max_text_utf8':8192,'max_wire_bytes':1048576}}
        prepare={'task_id':'installed-task','bundle_id':bid,'plan':plan,'derivations':[],'operation_id':'installed-prepare'}
        aid=success('/api/prepare',prepare)['result']['attempt_id']
        answer={'answer_type':'answer','claims':[{'text':'六除以九比较已回答题，六除以十二保留全部问题。','citations':[{'slot_id':'I1','kind':'image_region','selector':{'kind':'image','units':'pixel','box':[70,580,1120,1080]}}]}],'follow_up':None}
        success('/api/candidate',{'attempt_id':aid,'answer':answer,'operation_id':'installed-observation'})
        attempt=success('/api/attempt?attempt_id='+aid);check('installed_operator_candidate_not_auto_reviewed',attempt['candidate']['origin']=='operator_supplied' and attempt['review'] is None)
        save={'attempt_id':aid,'note_id':'installed-note','expected_note_revision':0,'title':'两个分母的安装版笔记','annotation':'第一版保留语义待审。','operation_id':'installed-save-r1'}
        r1=success('/api/save',save);n1=success('/api/note?note_id=installed-note')
        check('installed_unreviewed_note_and_exact_retry',n1['note']['review_snapshot']['overall']=='unreviewed' and success('/api/save',save)==r1 and success('/api/operation?operation_id=installed-save-r1')==r1)
        success('/api/review',{'attempt_id':aid,'expected_candidate_sha256':attempt['candidate']['raw_sha256'],'expected_review_revision':0,'claim_reviews':[{'claim_index':0,'verdict':'supported','reason':'作者安装控制：原页分别写明已回答题与全部问题。'}],'no_claims_reason':None,'operation_id':'installed-review'})
        success('/api/save',{**save,'expected_note_revision':1,'annotation':'第二版显式带入审核。','operation_id':'installed-save-r2'})
        check('installed_review_does_not_rewrite_r1',success('/api/note?note_id=installed-note&revision_id='+n1['note']['revision_id'])==n1 and success('/api/note?note_id=installed-note')['note']['review_snapshot']['overall']=='supported')
        model_aid=success('/api/prepare',{**prepare,'operation_id':'installed-model-prepare'})['result']['attempt_id']
        success('/api/generate',{'attempt_id':model_aid,'operation_id':'installed-model'})
        job,_=job_done('installed-model');model_attempt=success('/api/attempt?attempt_id='+model_aid)
        check('installed_worker_uses_package_and_records_missing_model',job['exit_code']==3 and model_attempt['model_status']['report']['error']['code']=='model_file_missing' and model_attempt['candidate'] is None)
        run([exe,'model','status','--workspace',workspace,'--attempt',model_aid])
        success('/api/transcribe',{'task_id':'installed-task','bundle_id':bid,'view_id':'InstalledVoice-full','language':'zh','operation_id':'installed-asr'})
        asr_job,library=job_done('installed-asr');check('installed_asr_worker_records_failure_without_derivation',asr_job['exit_code']==3 and len(library['asrs'])==1 and not library['asrs'][0].get('derivation'))
        report['asr_registry']=library['asrs'];report['browser_context']={'workspace':str(workspace),'bundle_id':bid,'attempt_id':aid,'note_id':'installed-note','r1_revision_id':n1['note']['revision_id']}
        success('/api/access',{'allowed_assets':['InstalledVoice'],'expected_state_revision':2,'operation_id':'installed-hide'})
        check('installed_revoke_hides_saved_content',success('/api/note?note_id=installed-note')['visibility']=='redacted' and request('/api/media?bundle_id='+bid+'&view_id=InstalledPage-full')[0]==403)
        stop_server();start(2)
        check('reopen_keeps_scope_and_model_result',success('/api/note?note_id=installed-note')['visibility']=='redacted' and success('/api/generate',{'attempt_id':model_aid,'operation_id':'installed-model'})['state']=='failed')
        success('/api/access',{'allowed_assets':['InstalledVoice','InstalledPage'],'expected_state_revision':3,'operation_id':'installed-restore'})
        check('reopen_restores_two_immutable_notes',[v['revision'] for v in success('/api/note-history?note_id=installed-note')['revisions']]==[2,1] and success('/api/note?note_id=installed-note&revision_id='+n1['note']['revision_id'])==n1)
        stop_server();run([exe,'workspace','status','--workspace',workspace])
        # Only tamper with our newly installed copy, then restore it byte-for-byte.
        artifact=package/'web-v1/index.html';original=artifact.read_bytes()
        try:
            artifact.write_bytes(original+b'\ncontrol corruption\n')
            fail=run([exe,'doctor'],expected=1);check('installed_corrupt_resource_rejected',b'evidence_package_integrity' in fail.stderr)
        finally:artifact.write_bytes(original)
        check('restored_installation_doctor_passes',json.loads(run([exe,'doctor']).stdout)==doctor)
        shutil.copytree(workspace,out/'workspace-after-stop');shutil.copytree(bundle,out/'cli-bundle')
        report.update(passed=True,installed_venv=str(venv),installed_python=str(python),installed_executable=str(exe),source_path_injection=False,editable_install=False,active_server=False)
    except Exception:report['error']=traceback.format_exc()
    finally:
        if process is not None:
            try:stop_server()
            except Exception:report['cleanup_error']=traceback.format_exc();report['passed']=False
        for h in handles:
            if not h.closed:h.close()
        dump(out/'report.json',report)
    for p in out.rglob('*'):
        if p.is_file():assert not any(t in p.read_bytes() for t in private_tokens),'private capability leaked into evidence'
    print(json.dumps({'passed':report['passed'],'checks':len(checks),'commands':len(commands),'HTTP_calls':len(calls),'external':str(external),'output':str(out)},ensure_ascii=False))
    return 0 if report['passed'] else 1

if __name__=='__main__':raise SystemExit(main())
