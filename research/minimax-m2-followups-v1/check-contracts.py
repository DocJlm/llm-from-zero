"""Read-only fixed config construction andJinja rendering;no model or tools executed."""
from pathlib import Path
import copy,hashlib,importlib.util,json,os,sys
for key in ['HF_HUB_OFFLINE','TRANSFORMERS_OFFLINE','HF_HUB_DISABLE_TELEMETRY']:os.environ[key]='1'
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/minimax-m2-followups-v1';OLD=R/'.references/minimax-m2-primary-v1/hf';OUT=D/'contract-check-v1';assert not OUT.exists();OUT.mkdir()
from transformers.utils.chat_template_utils import _compile_jinja_template
import transformers,jinja2
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
spec=importlib.util.spec_from_file_location('audited_m2_config',OLD/'configuration_minimax_m2.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
user={'role':'user','content':'QUESTION_A'}
wrapped={'id':'id_lookup','type':'function','function':{'name':'lookup','arguments':{'n':2}}}
flat={'name':'lookup','arguments':{'n':2},'id':'id_lookup'}
tool={'role':'tool','tool_call_id':'id_lookup','content':'OBSERVATION_A'}
definition={'type':'function','function':{'name':'lookup','description':'Original synthetic control','parameters':{'type':'object','properties':{'n':{'type':'integer'}}}}}
def conversation(call,content):return [user,{'role':'assistant','content':content,'tool_calls':[call]},tool]
cases=[('default',[user],None),('null-wrapped',conversation(wrapped,None),None),('empty-wrapped',conversation(wrapped,''),None),('flat-call',conversation(flat,''),None),('ambiguous-top-name-null',conversation({**wrapped,'name':None},''),None),('orphan',[user,tool],None),('JSON-string-arguments',conversation({**wrapped,'function':{**wrapped['function'],'arguments':'{"n":2}'}},''),None),('flat-definitions',[user],[definition['function']]),('user-null',[{'role':'user','content':None}],None)]
two=[user,{'role':'assistant','content':'','tool_calls':[{'id':'a','type':'function','function':{'name':'a','arguments':{}}},{'id':'b','type':'function','function':{'name':'b','arguments':{}}}]},{'role':'tool','content':'OBS_A','tool_call_id':'a'},{'role':'tool','content':'OBS_B','tool_call_id':'b'}]
swapped=copy.deepcopy(two);swapped[2]['tool_call_id']='b';swapped[3]['tool_call_id']='a'
cases += [('ids-correct',two,None),('ids-swapped',swapped,None),('reasoning-boundary',[user,{'role':'assistant','content':'ANSWER_A','reasoning_content':'PLAN_A'},{'role':'user','content':'QUESTION_B'},{'role':'assistant','content':'ANSWER_B','reasoning_content':'PLAN_B'}],None)]
rows=[];configs=[];outputs={}
for name,root in [('m2',OLD),*[(n,C/n/'hf') for n in ['m21','m25','m27']]]:
 assert (root/'configuration_minimax_m2.py').read_bytes()==(OLD/'configuration_minimax_m2.py').read_bytes()
 raw=json.loads((root/'config.json').read_bytes());cfg=module.MiniMaxM2Config.from_dict(raw);g=json.loads((root/'generation_config.json').read_bytes())
 configs.append({'model':name,'raw_bos_present':'bos_token_id' in raw,'raw_eos_present':'eos_token_id' in raw,'constructed_bos_token_id':cfg.bos_token_id,'constructed_eos_token_id':cfg.eos_token_id,'generation_bos_token_id':g['bos_token_id'],'generation_eos_token_id':g['eos_token_id'],'max_position_embeddings':cfg.max_position_embeddings,'quantization_method':raw['quantization_config']['quant_method'],'dtype_in_raw':raw.get('dtype'),'class_sha256':sha(root/'configuration_minimax_m2.py')})
 assert (cfg.bos_token_id,cfg.eos_token_id)==((None,None) if name=='m2' else (1,2))
 template=_compile_jinja_template((root/'chat_template.jinja').read_text(encoding='utf8'))
 for label,messages,tools in cases:
  expected_error=label in ['orphan','JSON-string-arguments','flat-definitions'] or name in ['m25','m27'] and label=='ambiguous-top-name-null'
  row={'model':name,'case':label}
  try:
   text=template.render(messages=messages,tools=tools,add_generation_prompt=True)
  except Exception as e:
   assert expected_error,(name,label,str(e));row.update(outcome='expected_rejection',type=type(e).__name__,message=str(e))
  else:
   assert not expected_error,(name,label)
   target=OUT/(name+'-'+label+'.txt');target.write_bytes(text.encode());outputs[name,label]=text
   row.update(outcome='rendered',path=target.relative_to(R).as_posix(),sha256=sha(target),contains_literal_None='None' in text)
   if label in ['null-wrapped','user-null']:assert ('None' in text)==(name in ['m25','m27'])
   if label=='empty-wrapped':assert 'None' not in text
   if label=='reasoning-boundary':assert 'PLAN_A' not in text and 'PLAN_B' in text
  rows.append(row)
 assert outputs[name,'ids-correct']==outputs[name,'ids-swapped']
result={'passed':True,'cases':rows,'case_count':len(rows),'rendered':sum(x['outcome']=='rendered' for x in rows),'expected_rejections':sum(x['outcome']=='expected_rejection' for x in rows),'configs':configs,'scope':'FixedJinja output andfourconfiguration objects only;No tokenizer/BPE/model forward/generation/API/tool/backend/GPU execution.','python':sys.version,'transformers':transformers.__version__,'jinja2':jinja2.__version__,'orig_argv':sys.orig_argv,'sources':{'script':sha(Path(__file__)),'templates':{n:sha(p/'chat_template.jinja') for n,p in [('m2',OLD),*[(n,C/n/'hf') for n in ['m21','m25','m27']]]}},'model_forwards':0,'backwards':0,'tools_executed':0}
(OUT/'results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps({k:result[k] for k in ['passed','case_count','rendered','expected_rejections','configs']}))
