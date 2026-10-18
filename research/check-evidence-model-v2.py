"""Target only the new post-generation failure preservation; no full model run."""
from pathlib import Path
import base64,copy,json,shutil,subprocess,sys,traceback,ast
ROOT=Path(__file__).resolve().parents[1];LAB=ROOT/'labs/114-multimodal-evidence'
sys.path.insert(0,str(LAB))
from qwen_adapter_v2 import QwenAdapter,DEFAULTS,decode_generation,envelope
from workspace_model_v1 import ModelWorkspace
from evidence_v1 import sha,canonical
out=LAB/'results/model-decode-v2';out.mkdir(exist_ok=False);checks=[]
def good(name,value,details=None):
 checks.append({'id':name,'passed':bool(value),'details':details});assert value,name
first=LAB/'results/model-first-v1/workspace/app.sqlite3';before=sha(first.read_bytes())
settings={**DEFAULTS,'max_pixels':50176,'max_new_tokens':128};model=ROOT/'.references/multimodal-resolution/qwen2-vl-code-v1/model'
try:
 a=QwenAdapter(model,settings);tok=a.processor.tokenizer
 raw=canonical({'answer_type':'insufficient','claims':[],'follow_up':'作者控制，没有模型输出。'})
 tokens=tok.encode(raw.decode('utf-8'),add_special_tokens=False);prefix=[101,102]
 body,art,r=decode_generation(tok,prefix+tokens+[151645],prefix,128)
 good('real_tokenizer_preserves_exact_body',body==raw and r['termination']=='eos' and r['generated_ids']==tokens+[151645],{'generated_token_count':len(r['generated_ids']),'source':'authored_text_encoded_by_real_tokenizer'})
 for name,value in art.items():(out/name).write_bytes(value)
 body,bad,r=decode_generation(tok,[103]+tokens+[151645],prefix,128)
 good('mismatched_prefix_keeps_full_ids',body==b'' and r['error']['code']=='generation_prefix' and json.loads(bad['generated-ids.json'])['full_sequence']==[103]+tokens+[151645])
 class BadSecondDecode:
  def __init__(self):self.calls=0
  def decode(self,*args,**kwargs):
   self.calls+=1
   if self.calls==2:raise ValueError('authored tokenizer second-call failure')
   return 'first decoded artifact'
 body,bad2,r2=decode_generation(BadSecondDecode(),prefix+[8,151645],prefix,128)
 good('late_decode_failure_retains_earlier_text',r2['termination']=='error' and bad2['raw-decoded.txt']==b'first decoded artifact' and body==b'')
 body,art3,r3=decode_generation(tok,prefix+tokens+[151645],prefix,1)
 good('excess_output_keeps_returned_ids',r3['error']['code']=='invalid_generated_length' and json.loads(art3['generated-ids.json'])['full_sequence']==prefix+tokens+[151645])
 embedded=tok.encode('<|im_start|>'+raw.decode(),add_special_tokens=False)
 body,_,r=decode_generation(tok,prefix+embedded+[151645],prefix,128)
 try:envelope(body,'a'*64)
 except Exception as e:good('interior_special_token_not_silently_removed',body.startswith(b'<|im_start|>') and getattr(e,'code',None)=='invalid_json')
 else:good('interior_special_token_not_silently_removed',False)
 def method(version,name):
  tree=ast.parse((LAB/f'qwen_adapter_{version}.py').read_text(encoding='utf-8'))
  cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='QwenAdapter')
  return ast.dump(next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name==name),include_attributes=False)
 good('preprocessor_implementation_unchanged',method('v1','preprocess')==method('v2','preprocess'))
 w=out/'workspace';shutil.copytree(first.parent,w)
 plan=json.loads((LAB/'examples/packet-plan-v1.json').read_text(encoding='utf-8'));deriv=json.loads((LAB/'examples/derivations-v1.json').read_text(encoding='utf-8'))
 catalog=json.loads((LAB/'results/bundle-v1/build.json').read_text(encoding='utf-8'))['catalog_sha256']
 with ModelWorkspace(w,writable=True) as app:
  aid=app.prepare('model-task',catalog,plan,deriv,'prepare-decode-error')['result']['attempt_id']
  app.start_model(aid,settings,'authored_control','start-decode-error')
  app.finish_model(aid,b'',bad2,{'execution_kind':'authored_control',**r2},'finish-decode-error')
  stored=app.read_model(aid,artifact='raw-decoded.txt');attempt=app.read_attempt(aid)
 good('decode_failure_archived_no_candidate',base64.b64decode(stored['body_base64'])==b'first decoded artifact' and stored['state']=='generation_failed' and attempt['candidate'] is None)
 with ModelWorkspace(w,writable=True) as app:aid=app.prepare('model-task',catalog,plan,deriv,'prepare-cli-v2')['result']['attempt_id']
 path=out/'settings.json';path.write_bytes(canonical(settings))
 command=[sys.executable,'-X','utf8',str(LAB/'model_cli_v2.py'),'run','--workspace',str(w),'--attempt',aid,'--model-dir',str(model),'--settings',str(path),'--operation-id','v2-model']
 child=subprocess.run(command,capture_output=True,cwd=ROOT,timeout=90)
 (out/'cli.stdout').write_bytes(child.stdout);(out/'cli.stderr').write_bytes(child.stderr)
 good('actual_cli_v2_failed_execution_exit3',child.returncode==3,{'exit_code':child.returncode,'stdout':json.loads(child.stdout)})
 with ModelWorkspace(w) as app:result=app.read_model(aid)
 report=result['result']['report']
 good('weight_failure_phase_explicit',report['model_loaded'] is False and report['model_execution']=='not_started' and report['error']['code']=='model_file_missing')
 good('first_database_unchanged',sha(first.read_bytes())==before,{'sha256':before})
 result={'passed':True,'checks':checks,'actual_model_generate_calls':0,'full_model_validation':False}
except BaseException as exc:
 result={'passed':False,'checks':checks,'error':repr(exc)};(out/'failure.txt').write_text(traceback.format_exc(),encoding='utf-8')
(out/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'passed':result['passed'],'checks':len(checks)}));raise SystemExit(0 if result['passed'] else 1)
