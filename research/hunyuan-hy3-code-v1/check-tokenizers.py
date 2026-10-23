from pathlib import Path
import os,json,hashlib,shutil,copy,itertools
os.environ['HF_HUB_OFFLINE']='1';os.environ['TRANSFORMERS_OFFLINE']='1'
from transformers import PreTrainedTokenizerFast
import transformers,tokenizers
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-hy3-code-v1';P=R/'.references/hunyuan-hy3-primary-v1'
def sha(b):return hashlib.sha256(b).hexdigest()
def put(n,v):
 with (D/n).open('x',encoding='utf8',newline='\n') as f:json.dump(v,f,ensure_ascii=False,indent=2);f.write('\n')
loaded={};rows=[]
for n in ['Hy3-preview','Hy3-preview-Base','Hy3','Hy3-FP8']:
 local=C/'hf'/n
 for f in ['tokenizer_config.json','chat_template.jinja']:
  if (P/'hf'/n/f).exists():shutil.copyfile(P/'hf'/n/f,local/f)
 tok=PreTrainedTokenizerFast.from_pretrained(str(local),local_files_only=True);loaded[n]=tok
 tc=json.loads((local/'tokenizer_config.json').read_bytes());external=local/'chat_template.jinja'
 expected=external.read_text(encoding='utf8') if external.exists() else tc['chat_template'];assert tok.chat_template==expected
 boundaries=[]
 for i in [120000,120002,120006,120007,120020,120025,120026,120029,120030,120033,120043,120044]:
  spelling=tok.convert_ids_to_tokens(i);ids=tok.encode(spelling,add_special_tokens=False);assert ids==[i],(n,i,spelling,ids)
  boundaries.append({'id':i,'spelling':spelling,'encode_ids':ids,'is_special':i in tok.all_special_ids})
 probes=[]
 for s in ['D0里F改为2*x+1，D1保持。','A🙂B\n中文 punctuation!?','<think>','<think:opensource>','<｜hy_eos｜>','<｜hy_eos:opensource｜>','<｜hy_place▁holder▁no▁2｜>']:
  ids=tok.encode(s,add_special_tokens=False);decoded=tok.decode(ids,skip_special_tokens=False);assert decoded==s
  probes.append({'text':s,'ids':ids,'decode':decoded,'with_special_tokens':tok.encode(s,add_special_tokens=True)})
 rows.append({'variant':n,'vocab_size':tok.vocab_size,'length':len(tok),'bos':tok.bos_token_id,'eos':tok.eos_token_id,'pad':tok.pad_token_id,'template_source':'external' if external.exists() else 'embedded','template_sha256':sha(expected.encode()),'boundaries':boundaries,'probes':probes})
cases=[]
messages=[{'role':'system','content':'只根据规则回答。'},{'role':'user','content':'D0,F,3'},{'role':'assistant','content':'7','reasoning_content':'2*3+1=7'},{'role':'user','content':'更正：F=3*x+1，再算3。'}]
tools=[{'type':'function','function':{'name':'lookup','description':'Read one rule','parameters':{'type':'object','properties':{'key':{'type':'string'}}}}}]
for n,effort,with_tools,generation in itertools.product(['Hy3-preview','Hy3'],['no_think','low','high','unsupported',None],[False,True],[False,True]):
 tok=loaded[n];kwargs={'reasoning_effort':effort,'add_generation_prompt':generation,'tools':tools if with_tools else None}
 try:
  text=tok.apply_chat_template(messages,tokenize=False,**kwargs)
  ids=tok.apply_chat_template(messages,tokenize=True,**kwargs)
  assert ids==tok.encode(text,add_special_tokens=False)
  cases.append({'variant':n,'effort':effort,'tools':with_tools,'generation':generation,'status':'rendered','tokens':len(ids),'text_sha256':sha(text.encode()),'ids_sha256':sha(json.dumps(ids).encode())})
 except Exception as e:
  assert n=='Hy3' and effort in ['unsupported',None],(n,effort,str(e))
  cases.append({'variant':n,'effort':effort,'tools':with_tools,'generation':generation,'status':'expected_rejection','error':type(e).__name__+': '+str(e)})
# Precedence cannot be inferred from equivalent real files. Synthetic directory carries deliberate competing templates.
synthetic=C/'template-precedence';synthetic.mkdir(exist_ok=False)
shutil.copyfile(C/'hf/Hy3-preview/tokenizer.json',synthetic/'tokenizer.json')
tc=json.loads((C/'hf/Hy3-preview/tokenizer_config.json').read_bytes());tc['chat_template']='EMBEDDED{{ messages[0]["content"] }}'
(synthetic/'tokenizer_config.json').write_text(json.dumps(tc,ensure_ascii=False),encoding='utf8');(synthetic/'chat_template.jinja').write_text('EXTERNAL{{ messages[0]["content"] }}',encoding='utf8')
t=PreTrainedTokenizerFast.from_pretrained(str(synthetic),local_files_only=True);assert t.apply_chat_template([{'role':'user','content':'Z'}],tokenize=False)=='EXTERNALZ'
assert t.apply_chat_template([{'role':'user','content':'Z'}],tokenize=False,chat_template='ARGUMENT{{ messages[0]["content"] }}')=='ARGUMENTZ'
# Tool JSON-string arguments must be normalized by a service adapter; tokenizer doesn't do this.
args_checks=[]
for n in ['Hy3-preview','Hy3']:
 for use_string in [False,True]:
  msgs=[{'role':'user','content':'查D0'},{'role':'assistant','content':'','tool_calls':[{'id':'c1','type':'function','function':{'name':'lookup','arguments':'{"key":"D0"}' if use_string else {'key':'D0'}}}]}]
  try:
   rendered=loaded[n].apply_chat_template(msgs,tools=tools,tokenize=False)
   assert not use_string
   args_checks.append({'variant':n,'string':False,'status':'rendered','sha256':sha(rendered.encode())})
  except Exception as e:
   assert use_string
   args_checks.append({'variant':n,'string':True,'status':'expected_rejection','error':type(e).__name__+': '+str(e)})
put('tokenizer-check-v1.json',{'passed':True,'versions':{'transformers':transformers.__version__,'tokenizers':tokenizers.__version__},'local_files_only':True,'model_loaded':False,'variants':rows,'runtime_template_cases':cases,'tool_arguments':args_checks,'precedence_synthetic':{'external_over_embedded':True,'explicit_argument_over_default':True},'boundary_count':sum(len(r['boundaries']) for r in rows),'roundtrip_count':sum(len(r['probes']) for r in rows)})
print({'passed':True,'variants':len(rows),'boundaries':48,'roundtrips':28,'runtime_cases':len(cases),'rendered':sum(c['status']=='rendered' for c in cases),'tool_arguments':len(args_checks)})
