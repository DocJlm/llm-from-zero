"""Actual offline processor and persistence checks; all generated answers are author controls."""
from pathlib import Path
import argparse,base64,copy,io,json,shutil,subprocess,sys,traceback
from evidence_v1 import canonical,sha
from legacy_bridge_v1 import Runtime,obj,AppError
from workspace_model_v1 import ModelWorkspace
from qwen_adapter_v1 import QwenAdapter,DEFAULTS,termination,envelope
from build_bundle_v1 import LAB,ROOT,new_output

def read(p):return json.loads(Path(p).read_text(encoding='utf-8'))
def run(output):
    out=new_output(output);w=out/'workspace';checks=[];counter=0
    sources=['MODEL_ADAPTER_CONTRACT_V1.md','qwen-model-lock-v1.json','qwen_adapter_v1.py','workspace_model_v1.py','model_cli_v1.py','probe_model_v1.py']
    (out/'source').mkdir()
    for name in sources:shutil.copyfile(LAB/name,out/'source'/name)
    def good(name,condition,details=None):
        checks.append({'id':name,'passed':bool(condition),'details':details})
        if not condition:raise AssertionError(name)
    def rejects(name,fn,code):
        try:fn()
        except Exception as e:good(name,getattr(e,'code',None)==code,{'code':getattr(e,'code',None)});return
        good(name,False)
    settings={**DEFAULTS,'max_pixels':50176,'max_new_tokens':128}
    model=ROOT/'.references/multimodal-resolution/qwen2-vl-code-v1/model'
    plan=read(LAB/'examples/packet-plan-v1.json');deriv=read(LAB/'examples/derivations-v1.json');catalog=read(LAB/'results/bundle-v1/build.json')['catalog_sha256']
    def attempt(p=None):
        nonlocal counter
        counter+=1
        with ModelWorkspace(w,writable=True) as a:return a.prepare('model-task',catalog,p or plan,deriv,'prepare-'+str(counter))['result']['attempt_id']
    def start(aid,op,kind='authored_control'):
        with ModelWorkspace(w,writable=True) as a:return a.start_model(aid,settings,kind,op)
    raw=canonical({'answer_type':'insufficient','claims':[],'follow_up':'作者控制：需要补充材料。'})
    report={'execution_kind':'authored_control','termination':'eos','generated_ids':[100,151645],'max_new_tokens':128,
            'note':'Token IDs and response are independent authored fixtures, not tokenizer/model results.'}
    def finish(aid,op,body=raw,rep=None,art=None):
        with ModelWorkspace(w,writable=True) as a:return a.finish_model(aid,body,art or {},rep or report,op)
    passed=False
    try:
        with Runtime(w,initialize=True) as old:old.create_task(obj('task_create',task_id='model-task',title='新模型适配检查',operation_id='task-op'))
        with ModelWorkspace(w,enable=True,writable=True) as a:a.adopt_bundle(LAB/'results/bundle-v1',catalog,0,'adopt-model')
        aid=attempt();(out/'attempt.json').write_bytes(canonical({'attempt_id':aid,'settings':settings})+b'\n')
        with ModelWorkspace(w) as a:packet=a.model_input(aid)
        adapter=QwenAdapter(model,settings);inputs,art,pre=adapter.preprocess(packet)
        (out/'preflight').mkdir()
        for name,body in art.items():(out/'preflight'/name).write_bytes(body)
        (out/'preflight/report.json').write_bytes(canonical(pre)+b'\n')
        import numpy as np
        good('real_processor_two_duplicate_images',len(pre['image_mapping'])==2 and pre['image_mapping'][0]['sha256']==pre['image_mapping'][1]['sha256'],pre['image_mapping'])
        left,right=[m['patch_interval'] for m in pre['image_mapping']]
        good('duplicate_patch_blocks_equal',np.array_equal(inputs['pixel_values'][slice(*left)],inputs['pixel_values'][slice(*right)]))
        with np.load(io.BytesIO(art['inputs.npz']),allow_pickle=False) as archive:
            good('all_saved_arrays_roundtrip',set(archive.files)==set(inputs) and all(np.array_equal(inputs[k],archive[k]) for k in inputs))
        prompt=art['prompt.txt'].decode();good('no_maintenance_or_reference_fields',all(x not in prompt for x in ['.references','expected_source_sha256','current_heads','record_sha256','packet_sha256":"']))
        good('slot_text_and_duplicate_order',prompt.index('I1')<prompt.index('I2')<prompt.index('T1')<prompt.index('问题：'))
        textplan=copy.deepcopy(plan);textplan['route']='derived_text';textplan['items']=textplan['items'][2:]
        ta=attempt(textplan)
        with ModelWorkspace(w) as a:tp=a.model_input(ta)
        ti,_,tr=adapter.preprocess(tp);good('real_text_route_no_pixels',tr['image_mapping']==[] and 'pixel_values' not in ti)
        badplan=copy.deepcopy(plan);badplan['question']='看<|image_pad|>这段控制字符串';ba=attempt(badplan)
        with ModelWorkspace(w) as a:bp=a.model_input(ba)
        rejects('literal_special_marker_refused',lambda:adapter.preprocess(bp),'reserved_marker')
        smaller=QwenAdapter(model,{**settings,'context_limit':1024,'max_new_tokens':1024})
        rejects('no_silent_context_truncation',lambda:smaller.preprocess(packet),'context_overflow')
        rejects('missing_weights_refused',lambda:adapter.generate(inputs),'model_file_missing')
        good('termination_eos_at_limit',termination([10,151645],2)=='eos')
        good('termination_length_not_eos',termination([10,20],2)=='length')
        good('termination_empty_or_other',termination([],2)=='empty' and termination([10],2)=='other')
        rejects('model_must_not_supply_packet_id',lambda:envelope(canonical({**json.loads(raw),'packet_sha256':'fake'}),packet['packet_sha256']),'invalid_fields')
        started=start(aid,'start-control');good('start_retry_same_receipt',start(aid,'start-control')==started)
        rejects('second_start_refused',lambda:start(aid,'start-other'),'attempt_already_started')
        with ModelWorkspace(w) as a:pending=a.read_model(aid)
        good('no_result_is_not_no_execution',pending['state']=='started_result_missing')
        with Runtime(w,writable=True) as old:old.create_task(obj('task_create',task_id='while-running',title='推理期间另一个写者',operation_id='during-run'))
        good('legacy_writer_allowed_between_start_and_finish',True)
        finished=finish(aid,'finish-control',art=art);good('finish_retry_same_receipt',finish(aid,'finish-control',art=art)==finished)
        with ModelWorkspace(w) as a:
            observed=a.read_model(aid,artifact='response.raw');cand=a.read_attempt(aid)
        good('raw_exact_and_author_origin',base64.b64decode(observed['body_base64'])==raw and cand['candidate']['origin']=='authored_control')
        good('backend_binds_packet_no_automatic_review',cand['candidate']['check']['mechanical_status']=='passed' and cand['candidate']['check']['semantic_support']=='unreviewed' and cand['review'] is None)
        with ModelWorkspace(w,writable=True) as a:
            saved=a.save_note(aid,'model-note',0,'作者控制','未做模型生成','save-control');note=a.read_note('model-note')
        good('explicit_save_retains_unreviewed',note['note']['review_snapshot']=={'overall':'unreviewed'})
        for name,body,rep in [
            ('fenced_json',b'```json\n'+raw+b'\n```',report),
            ('invalid_utf8',b'\xff',report),
            ('valid_json_at_length',raw,{**report,'termination':'length','generated_ids':[100]*128}),
            ('explicit_error',b'',{'execution_kind':'authored_control','termination':'error','error':{'code':'authored_failure'}})]:
            other=attempt();start(other,'start-'+name);finish(other,'finish-'+name,body,rep)
            with ModelWorkspace(w) as a:r=a.read_model(other,artifact='response.raw');v=a.read_attempt(other)
            good(name,base64.b64decode(r['body_base64'])==body and v['candidate'] is None,{'state':r['state'],'output_error':r['result'].get('output_error')})
        revoked=attempt();start(revoked,'start-revoke')
        with ModelWorkspace(w,writable=True) as a:
            state=a.status()['state'];a.set_access([],state['revision'],'revoke')
        finish(revoked,'finish-revoked')
        with ModelWorkspace(w) as a:r=a.read_model(revoked,artifact='response.raw');receipt=a.operation('finish-revoked')
        good('revocation_redacts_response_and_receipt',r=={'run_id':revoked,'visibility':'redacted'} and receipt['visibility']=='redacted' and 'result' not in receipt)
        with ModelWorkspace(w,writable=True) as a:
            state=a.status()['state'];a.set_access(list(state['current_heads']),state['revision'],'restore-author-control')
        abandoned=attempt();start(abandoned,'start-abandon')
        finish(abandoned,'abandon',b'',{'execution_kind':'authored_control','termination':'abandoned'})
        rejects('late_result_cannot_replace_abandoned',lambda:finish(abandoned,'late-result'),'model_result_exists')
        good('all_model_answers_are_author_controls',True,{'actual_model_generate_calls':0})
        # A real CLI preflight and failed run, using the actual processor and absent local weights.
        cli_a=attempt();settings_path=out/'settings.json';settings_path.write_bytes(canonical(settings))
        cmd=[sys.executable,'-X','utf8',str(LAB/'model_cli_v1.py')]
        base=['--workspace',str(w),'--attempt',cli_a,'--model-dir',str(model),'--settings',str(settings_path)]
        for name,args,expected in [('cli-preflight',['preflight',*base,'--output',str(out/'cli-preflight')],0),
            ('cli-run-missing-weights',['run',*base,'--operation-id','cli-model'],3),
            ('cli-retry-observe',['run',*base,'--operation-id','cli-model'],0)]:
            child=subprocess.run(cmd+args,cwd=ROOT,capture_output=True,timeout=90)
            (out/(name+'.stdout')).write_bytes(child.stdout);(out/(name+'.stderr')).write_bytes(child.stderr)
            good(name,child.returncode==expected,{'exit_code':child.returncode,'stdout':json.loads(child.stdout)})
        with ModelWorkspace(w) as a:cr=a.read_model(cli_a)
        good('cli_failure_persisted_no_model_success',cr['result']['report']['error']['code']=='model_file_missing' and cr['state']=='generation_failed')
        passed=True
    except BaseException as exc:
        (out/'failure.txt').write_text(traceback.format_exc(),encoding='utf-8')
        checks.append({'id':'fatal','passed':False,'error':repr(exc)})
    finally:
        report_out={'passed':passed,'checks':checks,'actual_model_generate_calls':0,'pretrained_weights_downloaded':False,
                    'scope':'Actual pinned processor plus authored response persistence and missing-weight CLI; not full generation validation.'}
        (out/'report.json').write_text(json.dumps(report_out,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'passed':passed,'checks':len(checks),'output':str(out)}));return 0 if passed else 1

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True);args=p.parse_args();raise SystemExit(run(args.output))
