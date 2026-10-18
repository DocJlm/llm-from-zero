"""Actual native frontend and persistent ASR provenance checks, without ASR inference."""
from pathlib import Path
import argparse,base64,copy,io,json,shutil,struct,subprocess,sys,traceback
from build_bundle_v1 import LAB,ROOT,new_output
from evidence_v1 import sha,canonical,inspect_file
from legacy_bridge_v1 import Runtime,obj
from packet_v3 import check_candidate as old_check
from packet_v4 import make_bundle,build_packet,full_selector
from workspace_asr_v1 import ASRWorkspace
from workspace_v3 import SQLiteBundle
from whisper_adapter_v1 import WhisperAdapter,DEFAULTS,waveform

def read(p):return json.loads(Path(p).read_text(encoding='utf-8'))
def run(output):
    out=new_output(output);w=out/'workspace';checks=[];count=0
    (out/'source').mkdir()
    names=['ASR_DERIVATION_CONTRACT_V1.md','whisper-model-lock-v1.json','whisper_adapter_v1.py','packet_v4.py','workspace_v3.py','workspace_model_v2.py','workspace_asr_v1.py','asr_cli_v1.py','model_cli_v3.py','workspace_cli_v3.py','probe_asr_v1.py']
    for name in names:shutil.copyfile(LAB/name,out/'source'/name)
    def good(name,value,details=None):
        checks.append({'id':name,'passed':bool(value),'details':details});assert value,name
    def rejects(name,fn,code):
        try:fn()
        except Exception as exc:good(name,getattr(exc,'code',None)==code,{'code':getattr(exc,'code',None)});return
        good(name,False)
    catalog=read(LAB/'results/bundle-v1/build.json')['catalog_sha256'];settings=dict(DEFAULTS)
    source=ROOT/'.references/multimodal-audio/whisper/code'
    report={'execution_kind':'authored_control','outcome':'returned','note':'All returned transcripts are author fixtures; source contains tones, no speech.'}
    raw=canonical({'text':'作者控制：九个回答，六个有充分依据。','language':'zh','segments':[{'text':'九个回答','tokens':[100,101],'start':0.2,'end':0.8}]})
    def start(op,view='audio-01-clip'):
        with ASRWorkspace(w,writable=True) as app:return app.start_asr('asr-task',catalog,view,settings,'authored_control',op)
    def finish(rid,op,body=raw,rep=None,art=None):
        with ASRWorkspace(w,writable=True) as app:return app.finish_asr(rid,body,art or {},rep or report,op)
    def prepare(derivation,plan=None):
        nonlocal count
        count+=1
        plan=plan or {'question':'这段派生文字中有几个回答？','route':'derived_text','items':[{'slot_id':'T1','view_id':'audio-01-clip','use':'text','derivation_id':derivation['derivation_id']}],
            'budget':{'max_items':8,'max_image_bytes':1048576,'max_text_utf8':8192,'max_wire_bytes':65536}}
        with ASRWorkspace(w,writable=True) as app:return app.prepare('asr-task',catalog,plan,[derivation],'prepare-asr-'+str(count))['result']
    passed=False
    try:
        with Runtime(w,initialize=True) as old:old.create_task(obj('task_create',task_id='asr-task',title='原生ASR派生证据检查',operation_id='asr-task-create'))
        with ASRWorkspace(w,writable=True,enable=True) as app:
            app.adopt_bundle(LAB/'results/bundle-v1',catalog,0,'asr-adopt');data=app.asr_input(catalog,'audio-01-clip')
        adapter=WhisperAdapter(source,settings);audio,art,pre=adapter.preprocess(data['raw'])
        (out/'preflight').mkdir()
        for name,body in art.items():(out/'preflight'/name).write_bytes(body)
        (out/'preflight/report.json').write_bytes(canonical(pre)+b'\n')
        import numpy as np,wave
        with wave.open(io.BytesIO(data['raw']),'rb') as wav:pcm=wav.readframes(wav.getnframes())
        expected=np.array([x[0]/32768 for x in struct.iter_unpack('<h',pcm)],dtype=np.float32)
        good('actual_pcm_conversion_matches_integer_oracle',np.array_equal(audio,expected) and len(audio)==16000)
        good('actual_native_padded_frontend_shape',pre['log_mel_shape']==[80,3100] and data['location']['source_sample_frames']==[8000,24000],{'log_mel_shape':pre['log_mel_shape'],'source_sample_frames':data['location']['source_sample_frames']})
        with np.load(io.BytesIO(art['asr-inputs.npz']),allow_pickle=False) as saved:
            good('saved_arrays_actual_and_finite',np.array_equal(saved['waveform'],audio) and np.isfinite(saved['log_mel']).all() and sha(saved['log_mel'].tobytes())==pre['log_mel_sha256'])
        rejects('wrong_sample_rate_no_hidden_resample',lambda:waveform(data['raw'][:24]+struct.pack('<I',8000)+data['raw'][28:]),'asr_requires_16000')
        rejects('missing_weight_no_download',lambda:adapter.transcribe(audio,out/'weights/tiny.pt'),'whisper_file_missing')
        first=start('asr-start');rid=first['result']['run_id'];good('start_retry_identity',start('asr-start')==first)
        with ASRWorkspace(w) as app:pending=app.read_asr(rid)
        good('pending_not_assumed_unexecuted',pending['state']=='started_result_missing')
        with Runtime(w,writable=True) as old:old.create_task(obj('task_create',task_id='during-asr',title='ASR间写入',operation_id='during-asr-op'))
        good('legacy_writer_free_between_phases',True)
        done=finish(rid,'asr-finish',art=art);good('finish_retry_identity',finish(rid,'asr-finish',art=art)==done)
        with ASRWorkspace(w) as app:observed=app.read_asr(rid,'response.raw')
        deriv=observed['derivation'];(out/'derivation-authored.json').write_bytes(canonical(deriv)+b'\n')
        good('raw_preserved_control_not_asr_model',base64.b64decode(observed['body_base64'])==raw and deriv['origin']=='asr_control')
        good('predicted_segment_not_promoted_to_word_time',deriv['source_selector']=={'kind':'audio','units':'sample_frame','interval':[0,16000]} and observed['result']['segment_timing_status']=='predictions_retained_not_used_as_character_alignment')
        prepared=prepare(deriv);aid=prepared['attempt_id']
        with ASRWorkspace(w) as app:packet=app.model_input(aid)
        good('new_packet_version_and_origin',packet['schema']=='lab114.packet.v2' and packet['model_input']['content'][0]['origin']=='asr_control')
        good('maintenance_run_identity_not_model_prompt','asr_run_id' not in canonical(packet['model_input']).decode() and rid not in canonical(packet['model_input']).decode())
        answer=canonical({'packet_sha256':prepared['packet_sha256'],'answer_type':'answer','claims':[{'text':'派生文字写有九个回答。','citations':[{'slot_id':'T1','kind':'derived_quote','quote':'九个回答'}]}],'follow_up':None})
        with ASRWorkspace(w,writable=True) as app:
            app.submit_candidate(aid,answer,'asr-candidate');a=app.read_attempt(aid)
            app.save_note(aid,'asr-note',0,'ASR控制笔记','这不是纯音的真实转写','asr-save');note=app.read_note('asr-note')
            with app.store.snapshot() as con:
                state=app._context(con)[2];old_result=old_check(SQLiteBundle(app,con,catalog,state),packet,packet['packet_sha256'],answer)
        check=a['candidate']['check'];location=check['citations'][0]['result']
        good('quote_returns_original_parent_window',check['mechanical_status']=='passed' and location['source_location']['source_sample_frames']==[8000,24000] and location['origin']=='asr_control')
        good('save_does_not_promote_semantics',note['note']['review_snapshot']=={'overall':'unreviewed'})
        good('old_validator_explicitly_refuses_new_schema',old_result['mechanical_status']=='rejected' and old_result['code']=='invalid_packet')
        for name,key,value,code in [('text','text','被替换的文字','asr_derivation_changed'),('origin','origin','asr_model','asr_derivation_changed'),('window','source_selector',{'kind':'audio','units':'sample_frame','interval':[0,8000]},'asr_derivation_changed'),('run','asr_run_id','asr-unknown','record_missing')]:
            changed=copy.deepcopy(deriv);changed[key]=value
            rejects('forged_'+name,lambda d=changed:prepare(d),code)
        operator=read(LAB/'examples/derivations-v1.json')[0]
        oldplan=read(LAB/'examples/packet-plan-v1.json')
        op=prepare(operator,oldplan)
        with ASRWorkspace(w) as app:good('old_operator_packet_remains_v1',app.model_input(op['attempt_id'])['schema']=='lab114.packet.v1')
        state=read(LAB/'examples/operator-state.json');files=make_bundle(LAB/'results/bundle-v1',catalog,state)
        plan={'question':'作者派生检查','route':'derived_text','items':[{'slot_id':'T1','view_id':'audio-01-clip','use':'text','derivation_id':deriv['derivation_id']}],'budget':oldplan['budget']}
        rejects('file_only_packet_cannot_claim_asr',lambda:build_packet(files,catalog,state,plan,[deriv]),'asr_requires_persistent_store')
        for name,body,rep,expected_state in [
            ('bad-utf8',b'\xff',report,'unusable_transcript'),('bad-json',b'no-json',report,'unusable_transcript'),
            ('empty',canonical({'text':' ','language':'zh','segments':[]}),report,'empty_transcript'),
            ('wrong-language',canonical({'text':'hello','language':'en','segments':[]}),report,'unusable_transcript'),
            ('bad-segment',canonical({'text':'x','language':'zh','segments':[None]}),report,'unusable_transcript'),
            ('failure',b'',{'execution_kind':'authored_control','outcome':'error'},'failed')]:
            r=start('start-'+name)['result']['run_id'];finish(r,'finish-'+name,body,rep)
            with ASRWorkspace(w) as app:observed=app.read_asr(r,'response.raw')
            good(name+'_retained_without_derivation',observed['state']==expected_state and 'derivation' not in observed and base64.b64decode(observed['body_base64'])==body)
        late=start('start-revoked')['result']['run_id']
        with ASRWorkspace(w,writable=True) as app:
            s=app.status()['state'];app.set_access([],s['revision'],'asr-revoke')
        finish(late,'finish-revoked')
        with ASRWorkspace(w) as app:r=app.read_asr(rid,'response.raw');receipt=app.operation('asr-finish')
        good('revoked_read_and_receipt_redacted',r=={'run_id':rid,'visibility':'redacted'} and receipt.get('visibility')=='redacted' and 'result' not in receipt)
        with ASRWorkspace(w,writable=True) as app:
            s=app.status()['state'];app.set_access(list(s['current_heads']),s['revision'],'asr-restore')
            late_result=app.read_asr(late)
        good('revoked_inflight_return_no_derivation',late_result['state']=='unusable_transcript' and late_result['result']['error']=='source_forbidden')
        # Independent changed-audio bundle; old source and snapshots remain untouched.
        variant=out/'variant-bundle';shutil.copytree(LAB/'results/bundle-v1',variant);cat=read(variant/'catalog.json')
        shutil.copyfile(variant/'assets/audio-02.wav',variant/'assets/audio-01.wav');shutil.copyfile(variant/'views/audio-02-clip.wav',variant/'views/audio-01-clip.wav')
        asset=next(x for x in cat['assets'] if x['asset_id']=='audio-01');asset['identity']=inspect_file(variant,asset['path'],'audio');asset['adopted_from']='authored counterfactual copy of audio-02'
        for v in cat['views']:
            if v['source_id']=='audio-01':v['source_sha256']=asset['identity']['sha256'];v['identity']=inspect_file(variant,v['path'],'audio')
        (variant/'catalog.json').write_bytes(canonical(cat)+b'\n');newsha=sha((variant/'catalog.json').read_bytes())
        (variant/'build.json').write_bytes(canonical({'origin':'authored counterfactual','catalog_sha256':newsha})+b'\n')
        with ASRWorkspace(w,writable=True) as app:
            s=app.status()['state'];app.adopt_bundle(variant,newsha,s['revision'],'asr-variant');historical=app.read_asr(rid,'response.raw')
        good('historical_transcript_readable',historical['visibility']=='historical' and base64.b64decode(historical['body_base64'])==raw)
        rejects('historical_derivation_not_new_current_input',lambda:prepare(deriv),'source_stale')
        with ASRWorkspace(w,writable=True) as app:
            s=app.status()['state'];app.adopt_bundle(LAB/'results/bundle-v1',catalog,s['revision'],'asr-adopt-original')
        # Actual new workspace/Qwen/ASR CLI boundaries, all without model weights.
        for name,python,script,args,request,expected in [
            ('asr-preflight',sys.executable,'asr_cli_v1.py',['preflight','--source-dir',str(source),'--output',str(out/'cli-preflight')],{'bundle_id':catalog,'view_id':'audio-01-clip','settings':settings},0),
            ('asr-missing-weight',sys.executable,'asr_cli_v1.py',['run','--source-dir',str(source),'--weights',str(out/'weights/tiny.pt')],{'task_id':'asr-task','bundle_id':catalog,'view_id':'audio-01-clip','settings':settings,'operation_id':'asr-cli-op'},3),
            ('asr-retry',sys.executable,'asr_cli_v1.py',['run','--source-dir',str(source),'--weights',str(out/'weights/tiny.pt')],{'task_id':'asr-task','bundle_id':catalog,'view_id':'audio-01-clip','settings':settings,'operation_id':'asr-cli-op'},0),
            ('workspace-v3-read',sys.executable,'workspace_cli_v3.py',['attempt'],{'attempt_id':aid},0)]:
            req=out/(name+'.json');req.write_bytes(canonical(request));cmd=[str(python),'-X','utf8',str(LAB/script),*args,'--workspace',str(w),'--request',str(req)]
            child=subprocess.run(cmd,cwd=ROOT,capture_output=True,timeout=90);(out/(name+'.stdout')).write_bytes(child.stdout);(out/(name+'.stderr')).write_bytes(child.stderr)
            good(name,child.returncode==expected,{'exit_code':child.returncode,'status':json.loads(child.stdout)['status']})
        fresh=prepare(deriv)['attempt_id']
        child=subprocess.run([str(ROOT/'.venv-resolution/Scripts/python.exe'),'-X','utf8',str(LAB/'model_cli_v3.py'),'preflight','--workspace',str(w),'--attempt',fresh,'--model-dir',str(ROOT/'.references/multimodal-resolution/qwen2-vl-code-v1/model'),'--output',str(out/'qwen-preflight')],cwd=ROOT,capture_output=True,timeout=90)
        (out/'qwen-preflight.stdout').write_bytes(child.stdout);(out/'qwen-preflight.stderr').write_bytes(child.stderr)
        good('actual_qwen_v3_consumes_registered_derived_text',child.returncode==0,{'exit_code':child.returncode,'stdout':json.loads(child.stdout)})
        passed=True
    except BaseException as exc:
        (out/'failure.txt').write_text(traceback.format_exc(),encoding='utf-8');checks.append({'id':'fatal','passed':False,'error':repr(exc)})
    (out/'report.json').write_text(json.dumps({'passed':passed,'checks':checks,'ASR_transcribe_runs':0,'VLM_generate_runs':0,'weights_downloaded':False,'scope':'native frontend, registered authored transcript lineage, and actual CLI refusals; no speech recognition/listening score'},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'passed':passed,'checks':len(checks),'output':str(out)}));return 0 if passed else 1

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True);args=p.parse_args();raise SystemExit(run(args.output))
