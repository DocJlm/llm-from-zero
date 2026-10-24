from pathlib import Path
import os,json,hashlib,shutil,itertools,copy
os.environ['HF_HUB_OFFLINE']='1';os.environ['TRANSFORMERS_OFFLINE']='1'
from transformers import PreTrainedTokenizerFast
import transformers,tokenizers
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-hy4-code-v1';P=R/'.references/hunyuan-hy4-primary-v1'
def sha(b):return hashlib.sha256(b).hexdigest()
def put(n,v):
 with (D/n).open('x',encoding='utf8',newline='\n') as f:json.dump(v,f,ensure_ascii=False,indent=2);f.write('\n')
loaded={};rows=[]
for n in ['Hy4-preview','Hy4-preview-FP8']:
 local=C/'hf'/n
 for f in ['tokenizer_config.json','chat_template.jinja']:shutil.copyfile(P/'hf'/n/f,local/f)
 tok=PreTrainedTokenizerFast.from_pretrained(str(local),local_files_only=True);loaded[n]=tok
 expected=(local/'chat_template.jinja').read_text(encoding='utf8');assert tok.chat_template==expected
 boundaries=[]
 for i in [120000,120002,120006,120007,120020,120025,120026,120029,120030,120033,120043,120044]:
  s=tok.convert_ids_to_tokens(i);ids=tok.encode(s,add_special_tokens=False);assert ids==[i],(n,i,s,ids)
  boundaries.append({'id':i,'spelling':s,'encode_ids':ids,'is_special':i in tok.all_special_ids})
 probes=[]
 for s in ['U.P2在T1，T1在C3，C3为BLUE。','A🙂B\n中文 punctuation!?','<think>','<think:opensource>','<｜hy_eos｜>','<｜hy_eos:opensource｜>','<｜hy_place▁holder▁no▁2｜>','<｜hy_end:opensource｜>']:
  ids=tok.encode(s,add_special_tokens=False);decoded=tok.decode(ids,skip_special_tokens=False);assert decoded==s
  probes.append({'text':s,'ids':ids,'decode':decoded,'with_special_tokens':tok.encode(s,add_special_tokens=True)})
 rows.append({'variant':n,'vocab_size':tok.vocab_size,'length':len(tok),'bos':tok.bos_token_id,'eos':tok.eos_token_id,'pad':tok.pad_token_id,'template_sha256':sha(expected.encode()),'boundaries':boundaries,'probes':probes})
assert (C/'hf/Hy4-preview/tokenizer.json').read_bytes()==(C/'hf/Hy4-preview-FP8/tokenizer.json').read_bytes()
messages=[{'role':'system','content':'只根据档案回答。'},{'role':'user','content':'U.P2是什么颜色？'},{'role':'assistant','content':'BLUE','reasoning':'OLD_PATH'},{'role':'user','content':'现在查V.P2。'}]
tools=[{'type':'function','function':{'name':'lookup','description':'Read one archive record','parameters':{'type':'object','properties':{'key':{'type':'string'}}}}}]
cases=[];rendered={}
for n,effort,with_tools,generation in itertools.product(loaded,['high','no_think','low',None],[False,True],[False,True]):
 tok=loaded[n];kwargs={'reasoning_effort':effort,'add_generation_prompt':generation,'tools':tools if with_tools else None};key=f'{n}-{effort}-{with_tools}-{generation}'
 try:
  text=tok.apply_chat_template(messages,tokenize=False,**kwargs);ids=tok.apply_chat_template(messages,tokenize=True,**kwargs);assert ids==tok.encode(text,add_special_tokens=False)
  assert effort in ['high','no_think'];assert ('OLD_PATH' in text)==(effort=='high' and with_tools)
  cases.append({'id':key,'status':'rendered','tokens':len(ids),'text_sha256':sha(text.encode()),'ids_sha256':sha(json.dumps(ids).encode())});rendered[key]=text
 except Exception as e:
  assert effort in ['low',None],(key,str(e));cases.append({'id':key,'status':'expected_rejection','error':type(e).__name__+': '+str(e)})
def call(i):return {'id':i,'type':'function','function':{'name':'lookup','arguments':{'key':i}}}
def reply(i):return {'role':'tool','tool_call_id':i,'content':'REPLY_'+i}
extras=[]
for n,tok in loaded.items():
 prefix=[{'role':'user','content':'查两条'},{'role':'assistant','content':'','tool_calls':[call('A'),call('B')]}]
 a=tok.apply_chat_template(prefix+[reply('A'),reply('B')],tokenize=True);b=tok.apply_chat_template(prefix+[reply('B'),reply('A')],tokenize=True);assert a==b
 extras.append({'variant':n,'case':'unique_ID_response_permutation_same_tokens','passed':True})
 bad=copy.deepcopy(prefix);bad[1]['tool_calls'][1]['id']='A';text=tok.apply_chat_template(bad+[reply('A'),reply('B')],tokenize=False);assert text.count('REPLY_A')==2 and 'REPLY_B' not in text
 extras.append({'variant':n,'case':'duplicate_assistant_IDs_repeat_A_drop_B','passed':True,'text_sha256':sha(text.encode())})
 bad=copy.deepcopy(prefix);bad[1]['tool_calls'][0]['function']['arguments']='{"key":"A"}'
 try:tok.apply_chat_template(bad,tokenize=True)
 except Exception as e:extras.append({'variant':n,'case':'JSON_string_arguments_rejected','error':type(e).__name__+': '+str(e)})
 else:raise AssertionError('string arguments accepted')
 m=[{'role':'user','content':'查询'},{'role':'assistant','content':'开始','reasoning_content':'PATH'}]
 ids=tok.apply_chat_template(m,tokenize=True,fallback_strategy='reasoning_toolcall_retry');text=tok.apply_chat_template(m,tokenize=False,fallback_strategy='reasoning_toolcall_retry');assert (ids[-1]==tok.eos_token_id)==(n=='Hy4-preview')
 extras.append({'variant':n,'case':'retry_terminal_EOS','last_token':ids[-1],'last_spelling':tok.convert_ids_to_tokens(ids[-1]),'ends_with_EOS':ids[-1]==tok.eos_token_id})
 raw=tok.apply_chat_template(m,tokenize=False,raw_last_assistant=True);assert raw.endswith('开始') and 'PATH' not in raw
 extras.append({'variant':n,'case':'raw_assistant','passed':True})
 encoded=tok.encode('<｜hy_end:opensource｜>',add_special_tokens=False);assert encoded==[120025]
 extras.append({'variant':n,'case':'literal_user_boundary_is_special_without_escaping','ids':encoded,'scope':'Tokenizer recognizes spelling anywhere; protocol must separate untrusted content from injected structural tokens'})
result={'passed':True,'versions':{'transformers':transformers.__version__,'tokenizers':tokenizers.__version__},'local_files_only':True,'class_used':'PreTrainedTokenizerFast explicit compatibility loader, not native 5.x TokenizersBackend','model_loaded':False,'tokenizer_bytes_equal':True,'variants':rows,'runtime_template_cases':cases,'extra_cases':extras,'boundary_count':24,'roundtrip_count':16,'cases':len(cases),'rendered':sum(x['status']=='rendered' for x in cases),'expected_rejections':sum(x['status']=='expected_rejection' for x in cases),'no_serving_stack_or_generation_executed':True}
put('tokenizer-check-v1.json',result);print({k:result[k] for k in ['passed','versions','boundary_count','roundtrip_count','cases','rendered','expected_rejections']})
