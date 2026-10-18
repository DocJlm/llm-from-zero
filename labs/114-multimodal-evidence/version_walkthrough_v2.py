"""Use the installed CLI to keep a note's source version while adopting a correction.

All answers are explicit author controls. No model, microphone or browser is used.
"""
from pathlib import Path
import argparse,base64,hashlib,json,os,shutil,subprocess,traceback
LAB=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
def dump(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')

def main():
    p=argparse.ArgumentParser();p.add_argument('--python',required=True,type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args()
    output=a.output.resolve();output.mkdir(parents=True,exist_ok=False);requests=output/'requests';requests.mkdir();records=output/'commands';records.mkdir();workspace=output/'workspace'
    shutil.copyfile(Path(__file__),output/Path(__file__).name)
    environment={k:v for k,v in os.environ.items() if k.upper() not in ('PYTHONPATH','PYTHONHOME')};environment.update(PYTHONUTF8='1',PYTHONIOENCODING='utf-8')
    checks=[];commands=[];report={'passed':False,'checks':checks,'commands':commands,'candidate_origin':'operator_supplied author controls','model_execution':False}
    def check(name,value,details=None):checks.append({'id':name,'passed':bool(value),'details':details});assert value,name
    def run(command,args,request=None,expected=0):
        index=len(commands);file=requests/f'{index:02d}-{command}.json'
        if request is not None:dump(file,request);args=[*args,'--request',file]
        argv=[str(a.python.resolve()),'-I','-X','utf8','-m','llm_evidence_assistant',command,*map(str,args)]
        result=subprocess.run(argv,cwd=output,env=environment,capture_output=True,timeout=25)
        (records/f'{index:02d}.stdout').write_bytes(result.stdout);(records/f'{index:02d}.stderr').write_bytes(result.stderr)
        commands.append({'argv':argv,'exit_code':result.returncode});dump(output/'report.json',report)
        assert result.returncode==expected,(index,result.stderr.decode('utf-8',errors='replace'),result.stdout.decode('utf-8',errors='replace'))
        value=json.loads(result.stdout);return value.get('result',value)
    def cli(action,request=None,expected=0):return run('workspace',[action,'--workspace',workspace],request,expected)
    try:
        run('doctor',[]);cli('init');cli('enable');cli('task',{'task_id':'version-task','title':'同一讲义的更正','operation_id':'task-create'})
        bundles=[];source_ids=[]
        for i,name in enumerate(['page-summary.png','page-correction.png'],1):
            image=LAB/'material-b-v1'/name;raw=image.read_bytes();source_ids.append(sha(raw));folder=output/f'bundle-v{i}'
            req={'schema':'lab114.import.v1','assets':[{'asset_id':'LessonPage','kind':'image','path':str(image),'expected_sha256':sha(raw),'provenance':'作者分母小课，第'+str(i)+'版'}],'views':[{'view_id':'LessonPage-full','source_id':'LessonPage','selector':{'kind':'full'}}]}
            imported=run('import',['--output',folder],req);bundles.append({'folder':str(folder),'sha256':imported['catalog_sha256']})
        check('two_actual_source_versions',source_ids[0]!=source_ids[1])
        cli('adopt',{'folder':bundles[0]['folder'],'catalog_sha256':bundles[0]['sha256'],'expected_state_revision':0,'operation_id':'adopt-v1'})
        def prepare(i):
            return cli('prepare',{'task_id':'version-task','bundle_id':bundles[i-1]['sha256'],'plan':{'question':'本版有多少题具有充分依据？','route':'image','items':[{'slot_id':'I1','view_id':'LessonPage-full','use':'image','derivation_id':None}],'budget':{'max_items':8,'max_image_bytes':1048576,'max_text_utf8':8192,'max_wire_bytes':1048576}},'derivations':[],'operation_id':'prepare-v'+str(i)})['result']
        def observe(i,prepared,text):
            answer={'packet_sha256':prepared['packet_sha256'],'answer_type':'answer','claims':[{'text':text,'citations':[{'slot_id':'I1','kind':'image_region','selector':{'kind':'image','units':'pixel','box':[0,0,1200,1600]}}]}],'follow_up':None}
            file=requests/f'author-answer-v{i}.json';dump(file,answer)
            cli('submit',{'attempt_id':prepared['attempt_id'],'candidate_path':str(file),'operation_id':'author-v'+str(i)})
        first=prepare(1);observe(1,first,'本版把有充分依据的题数列为6。')
        saved1={'attempt_id':first['attempt_id'],'note_id':'version-note','expected_note_revision':0,'title':'讲义中的题数','annotation':'保留第一版的观察，语义尚未审核。','operation_id':'save-v1'}
        cli('save',saved1);n1=cli('note',{'note_id':'version-note','revision_id':None});revision1=n1['note']['revision_id']
        check('original_note_unreviewed',n1['note']['review_snapshot']['overall']=='unreviewed')
        cli('adopt',{'folder':bundles[1]['folder'],'catalog_sha256':bundles[1]['sha256'],'expected_state_revision':1,'operation_id':'adopt-v2'})
        history=cli('note',{'note_id':'version-note','revision_id':revision1})
        check('same_asset_new_head_preserves_old_note',history['visibility']=='historical' and history['note']==n1['note'])
        media=cli('media',{'bundle_id':bundles[0]['sha256'],'view_id':'LessonPage-full'})
        check('historical_original_bytes_retrievable',sha(base64.b64decode(media['body_base64']))==source_ids[0])
        rejected=cli('save',{**saved1,'expected_note_revision':1,'operation_id':'try-old-after-replace'},expected=2)
        check('old_attempt_cannot_make_current_revision',rejected['code']=='source_stale')
        second=prepare(2);observe(2,second,'更正版把有充分依据的题数改为7。')
        cli('save',{'attempt_id':second['attempt_id'],'note_id':'version-note','expected_note_revision':1,'title':'讲义中的题数','annotation':'第二版由新材料重新准备，语义仍待审核。','operation_id':'save-v2'})
        n2=cli('note',{'note_id':'version-note','revision_id':None})
        check('new_note_revision_binds_new_packet',n2['note']['revision']==2 and n2['visibility']=='current' and n2['note']['packet_id']!=n1['note']['packet_id'] and n2['note']['review_snapshot']['overall']=='unreviewed')
        cli('access',{'allowed_assets':[],'expected_state_revision':2,'operation_id':'hide-both'})
        hidden1=cli('note',{'note_id':'version-note','revision_id':revision1});hidden2=cli('note',{'note_id':'version-note','revision_id':None})
        check('revocation_hides_both_versions',hidden1['visibility']==hidden2['visibility']=='redacted' and 'note' not in hidden1 and 'note' not in hidden2)
        cli('access',{'allowed_assets':['LessonPage'],'expected_state_revision':3,'operation_id':'restore'})
        restored=cli('note',{'note_id':'version-note','revision_id':revision1});check('restore_is_not_rollback_to_old_source',restored==history and cli('note',{'note_id':'version-note','revision_id':None})==n2)
        receipt=cli('operation',{'operation_id':'save-v1'});check('old_save_receipt_still_identifies_revision1',receipt['outcome']=='committed' and receipt['result']['revision']==1)
        report.update(passed=True,bundles=bundles,source_sha256=source_ids,first_attempt=first,second_attempt=second,revision1=revision1,final_note_revision=2)
    except Exception:report['error']=traceback.format_exc()
    dump(output/'report.json',report);print(json.dumps({'passed':report['passed'],'checks':len(checks),'commands':len(commands),'output':str(output),'error':report.get('error')},ensure_ascii=False));return 0 if report['passed'] else 1

if __name__=='__main__':raise SystemExit(main())
