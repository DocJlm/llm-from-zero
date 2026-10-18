"""A runnable, explicitly authored CLI walkthrough; no model response is invented."""
from pathlib import Path
import argparse,base64,json,subprocess,sys
from build_bundle_v1 import LAB,ROOT,new_output
from evidence_v1 import sha

def read(p):return json.loads(Path(p).read_text(encoding='utf-8'))
def run(output):
    output=new_output(output);workspace=output/'my-study';steps=[]
    def invoke(action,request=None):
        index=len(steps)+1;name=f'{index:02d}-{action}'
        command=[sys.executable,'-X','utf8',str(LAB/'workspace_cli_v2.py'),action,'--workspace',str(workspace)]
        if request is not None:
            path=output/(name+'.request.json');path.write_text(json.dumps(request,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');command+=['--request',str(path)]
        r=subprocess.run(command,cwd=ROOT,capture_output=True,text=True,encoding='utf-8',timeout=30)
        (output/(name+'.stdout.txt')).write_text(r.stdout,encoding='utf-8');(output/(name+'.stderr.txt')).write_text(r.stderr,encoding='utf-8')
        value=json.loads(r.stdout);steps.append({'action':action,'exit_code':r.returncode,'result':value})
        if r.returncode!=0 or value['status']!='ok':raise RuntimeError('Walkthrough stopped at '+name)
        return value['result']
    result={}
    try:
        invoke('init');invoke('task',{'task_id':'reader-task','title':'一次可回看的作者示例','operation_id':'create-reader-task'});invoke('enable')
        catalog=read(LAB/'results/bundle-v1/build.json')['catalog_sha256']
        invoke('adopt',{'folder':str(LAB/'results/bundle-v1'),'catalog_sha256':catalog,'expected_state_revision':0,'operation_id':'adopt-reader-bundle'})
        prepared=invoke('prepare',{'task_id':'reader-task','bundle_id':catalog,'plan':read(LAB/'examples/packet-plan-v1.json'),'derivations':read(LAB/'examples/derivations-v1.json'),'operation_id':'prepare-reader'})
        aid=prepared['result']['attempt_id'];pid=prepared['result']['packet_sha256']
        pending=invoke('attempt',{'attempt_id':aid})
        candidate=read(LAB/'results/packet-first-v1/candidate-authored.json');candidate['packet_sha256']=pid
        raw=json.dumps(candidate,ensure_ascii=False,indent=2).encode('utf-8');candidate_path=output/'authored-candidate.json';candidate_path.write_bytes(raw)
        invoke('submit',{'attempt_id':aid,'candidate_path':str(candidate_path),'operation_id':'submit-authored'})
        invoke('review',{'attempt_id':aid,'expected_candidate_sha256':sha(raw),'expected_review_revision':0,
                         'claim_reviews':[{'claim_index':0,'verdict':'supported','reason':'作者示例：整页A1 VALUE可见18。'},
                                          {'claim_index':1,'verdict':'supported','reason':'作者示例：只核备注确实写有合成音，不宣称模型听过声音。'}],
                         'no_claims_reason':None,'operation_id':'review-authored'})
        saved=invoke('save',{'attempt_id':aid,'note_id':'reader-note','expected_note_revision':0,'title':'图与声音备注','annotation':'这是一份作者给定的候选与审核，不是模型成绩。','operation_id':'save-reader-note'})
        note=invoke('note',{'note_id':'reader-note','revision_id':None});receipt=invoke('operation',{'operation_id':'save-reader-note'})
        media=invoke('media',{'bundle_id':catalog,'view_id':'page-01-full'})
        passed=pending['state']=='prepared' and note['note']['revision']==1 and note['note']['review_snapshot']['overall']=='supported' and receipt==saved and sha(base64.b64decode(media['body_base64']))=='90acec4dd7491be06cf08c55740beb9351b9c49ac699f8a454675c288d6e5c33'
        result={'passed':passed,'steps':steps,'model_runs':0,'candidate_origin':'authored example','review_origin':'explicit author inputs','workspace':str(workspace),'instruction':'Only the current source checkout is supported; installable UI release remains pending.'}
    except BaseException as exc:result={'passed':False,'steps':steps,'error':repr(exc),'model_runs':0}
    (output/'walkthrough.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'passed':result['passed'],'CLI_processes':len(steps),'model_runs':0,'output':str(output)}));return 0 if result['passed'] else 1
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True);args=p.parse_args();raise SystemExit(run(args.output))
