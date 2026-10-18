"""Check missing optional dependencies only after real adopted metadata/source validation."""
from pathlib import Path
import hashlib,json,os,shutil,subprocess,traceback

LAB=Path(__file__).resolve().parent;ROOT=LAB.parents[1]
def dump(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')

def main():
    output=LAB/'results/distribution-missing-dependency-v1';output.mkdir(exist_ok=False)
    shutil.copyfile(Path(__file__),output/Path(__file__).name)
    install=json.loads((LAB/'results/distribution-install-v1/report.json').read_text(encoding='utf-8'))
    external=Path(install['outside_checkout']);work=external/'work';exe=Path(install['installed_executable']);ctx=install['browser_context']
    env={k:v for k,v in os.environ.items() if k.upper() not in ('PYTHONPATH','PYTHONHOME')};env.update(PYTHONUTF8='1',PYTHONIOENCODING='utf-8')
    commands=[];checks=[];sources=[];report={'passed':False,'commands':commands,'checks':checks,'source_files':sources,'VLM_generate':False,'ASR_recognition':False,'weights_downloaded':False}
    def run(args,expected):
        cmd=[str(exe),*map(str,args)];p=subprocess.run(cmd,cwd=work,env=env,capture_output=True,timeout=30);i=len(commands)
        (output/f'{i}.stdout').write_bytes(p.stdout);(output/f'{i}.stderr').write_bytes(p.stderr);commands.append({'argv':cmd,'exit_code':p.returncode});assert p.returncode==expected,(i,p.stderr.decode('utf-8',errors='replace'));return json.loads(p.stdout)
    def check(name,value):checks.append({'id':name,'passed':bool(value)});assert value,name
    try:
        for name,lockfile,source_dir,key in [('qwen','qwen-model-lock-v1.json',ROOT/'.references/multimodal-resolution/qwen2-vl-code-v1/model','metadata'),('whisper','whisper-model-lock-v1.json',ROOT/'.references/multimodal-audio/whisper/code','files')]:
            target=work/('optional-dependency-'+name);target.mkdir(exist_ok=False)
            lock=json.loads((LAB/lockfile).read_text(encoding='utf-8'))
            for item in lock[key]:
                raw=(source_dir/item['name']).read_bytes();assert hashlib.sha256(raw).hexdigest()==item['sha256']
                p=target/item['name'];p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)
                sources.append({'kind':name,'file':item['name'],'bytes':len(raw),'sha256':item['sha256']})
        prepare={'task_id':'installed-task','bundle_id':ctx['bundle_id'],'plan':{'question':'缺少可选依赖时保留什么状态？','route':'image','items':[{'slot_id':'I1','view_id':'InstalledPage-full','use':'image','derivation_id':None}],'budget':{'max_items':8,'max_image_bytes':1048576,'max_text_utf8':8192,'max_wire_bytes':1048576}},'derivations':[],'operation_id':'dependency-model-prepare'}
        request=work/'dependency-prepare.json';dump(request,prepare)
        aid=run(['workspace','prepare','--workspace',ctx['workspace'],'--request',request],0)['result']['result']['attempt_id']
        run(['model','run','--workspace',ctx['workspace'],'--attempt',aid,'--model-dir',work/'optional-dependency-qwen','--operation-id','dependency-model'],3)
        qwen=run(['model','status','--workspace',ctx['workspace'],'--attempt',aid],0)['result']
        check('real_metadata_then_missing_model_dependency',qwen['result']['report']['error']['code']=='ModuleNotFoundError' if 'result' in qwen else qwen['report']['error']['code']=='ModuleNotFoundError')
        req={'task_id':'installed-task','bundle_id':ctx['bundle_id'],'view_id':'InstalledVoice-full','settings':{'device':'cpu','fp16':False,'language':'zh','seed':20261019},'operation_id':'dependency-asr'}
        request=work/'dependency-asr.json';dump(request,req)
        asr=run(['asr','run','--workspace',ctx['workspace'],'--request',request,'--source-dir',work/'optional-dependency-whisper','--weights',work/'no-weights.pt'],3)
        rid=asr['result']['receipt']['result']['run_id'];request=work/'dependency-asr-status.json';dump(request,{'run_id':rid})
        result=run(['asr','status','--workspace',ctx['workspace'],'--request',request],0)['result']
        check('real_whisper_source_then_missing_dependency',result['result']['report']['error']['code']=='ModuleNotFoundError')
        check('no_ASR_derivation_from_dependency_failure',result.get('derivation') is None)
        report.update(passed=True,qwen_attempt=aid,asr_run=rid)
    except Exception:report['error']=traceback.format_exc()
    dump(output/'report.json',report);print(json.dumps({'passed':report['passed'],'checks':checks,'error':report.get('error')},ensure_ascii=False));return 0 if report['passed'] else 1

if __name__=='__main__':raise SystemExit(main())
