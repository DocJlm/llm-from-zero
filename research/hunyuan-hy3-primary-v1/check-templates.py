from pathlib import Path
import json,hashlib,itertools,sys
import jinja2
from jinja2.sandbox import ImmutableSandboxedEnvironment
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-hy3-primary-v1';OUT=C/'template-results';OUT.mkdir(exist_ok=False)
def put(p,v):
 with p.open('x',encoding='utf8',newline='\n') as f:json.dump(v,f,ensure_ascii=False,indent=2);f.write('\n')
def sha(b):return hashlib.sha256(b).hexdigest()
def fail(s):raise jinja2.TemplateError(s)
env=ImmutableSandboxedEnvironment(trim_blocks=True,lstrip_blocks=True)
env.globals['raise_exception']=fail
env.filters['tojson']=lambda x,**kw:json.dumps(x,ensure_ascii=kw.get('ensure_ascii',False),sort_keys=True)
paths={'preview':C/'hf/Hy3-preview/chat_template.jinja','preview_embedded':C/'hf/Hy3-preview/embedded-chat-template.jinja','base_embedded':C/'hf/Hy3-preview-Base/embedded-chat-template.jinja','formal':C/'hf/Hy3/chat_template.jinja','formal_fp8':C/'hf/Hy3-FP8/chat_template.jinja'}
texts={k:p.read_text(encoding='utf8') for k,p in paths.items()};compiled={k:env.from_string(s) for k,s in texts.items()}
ast_same=env.parse(texts['preview']).dump()==env.parse(texts['preview_embedded']).dump();assert ast_same
assert texts['formal']==texts['formal_fp8']
tool={'type':'function','function':{'name':'lookup','description':'Read a named rule.','parameters':{'type':'object','properties':{'name':{'type':'string'}}}}}
scenarios={
 'fresh':[{'role':'system','content':'Use the stated rules.'},{'role':'user','content':'Rule A maps 2 to 5. Query A(2).'}],
 'history':[{'role':'user','content':'Old query'},{'role':'assistant','content':'Old answer','reasoning_content':'OLD_TRACE_A'},{'role':'user','content':'New query'},{'role':'assistant','content':'New answer','reasoning_content':'NEW_TRACE_B'}],
 'tools':[{'role':'user','content':'Check A'},{'role':'assistant','content':'','reasoning_content':'TOOL_TRACE_C','tool_calls':[{'id':'call_a','type':'function','function':{'name':'lookup','arguments':{'name':'A','count':2,'literal':'<think>'}}}]},{'role':'tool','tool_call_id':'call_a','name':'lookup','content':'A=5'}],
 'mixed':[{'role':'system','content':'ONE'},{'role':'system','content':'TWO'},{'role':'user','content':[{'type':'text','text':'TEXT_ONE'},{'type':'image','image_url':'not_fetched'},'TEXT_TWO']}]
}
rows=[];outputs={};efforts=['missing','no_think','low','high','bogus',None]
for variant in ['preview','formal']:
 for scenario,effort,has_tools,training in itertools.product(scenarios,efforts,[False,True],[False,True]):
  values={'messages':scenarios[scenario],'tools':[tool] if has_tools else [],'is_training':training,'add_generation_prompt':True}
  if effort!='missing':values['reasoning_effort']=effort
  key=f'{variant}-{scenario}-{effort}-{has_tools}-{training}';record={'id':key,'variant':variant,'scenario':scenario,'effort':effort,'tools':has_tools,'training':training}
  try:
   text=compiled[variant].render(**values);outputs[key]=text;p=OUT/(key+'.txt');p.write_text(text,encoding='utf8',newline='\n')
   if variant=='formal':assert effort not in ['bogus',None]
   if variant=='preview':assert compiled['preview_embedded'].render(**values)==text
   if variant=='formal':assert compiled['formal_fp8'].render(**values)==text
   effective='no_think' if effort in ['missing','bogus',None] else effort;assert ('reasoning_effort:'+effective) in text
   if scenario=='history':
    old_expected=training or (variant=='formal' and has_tools)
    new_expected=training or variant=='formal'
    assert ('OLD_TRACE_A' in text)==old_expected,(key,'old')
    assert ('NEW_TRACE_B' in text)==new_expected,(key,'new')
   if scenario=='tools':assert ('TOOL_TRACE_C' in text)==(training or variant=='formal'),key
   if scenario=='mixed':assert 'ONETWO' in text and 'TEXT_ONETEXT_TWO' in text and 'not_fetched' not in text
   if scenario in ['fresh','tools','mixed']:
    suffix=':opensource' if variant=='formal' else '';expected='<think'+suffix+'>'+('</think'+suffix+'>' if effective=='no_think' else '')
    assert text.endswith(expected),(key,'generation prefix')
   record.update(success=True,bytes=len(text.encode()),sha256=sha(text.encode()),rendered_path=p.relative_to(R).as_posix())
  except jinja2.TemplateError as e:
   assert variant=='formal' and effort in ['bogus',None],(key,str(e));record.update(success=False,expected_rejection=True,error_type=type(e).__name__,error=str(e))
  rows.append(record)
extra=[]
def check(name,fn):fn();extra.append(name)
for variant in ['preview','formal']:
 def dict_only(v=variant):
  import copy
  m=copy.deepcopy(scenarios['tools']);m[1]['tool_calls'][0]['function']['arguments']='{"name":"A"}'
  try:compiled[v].render(messages=m,tools=[tool],add_generation_prompt=True)
  except jinja2.UndefinedError:return
  raise AssertionError('JSON string silently accepted')
 check(variant+' arguments require mapping',dict_only)
 def reorder(v=variant):
  import copy
  a=copy.deepcopy(scenarios['tools']);b=copy.deepcopy(a);b[-1]['tool_call_id']='other';b[-1]['name']='other'
  assert compiled[v].render(messages=a,tools=[tool])==compiled[v].render(messages=b,tools=[tool])
 check(variant+' tool response IDs not serialized',reorder)
check('formal fallback disables generation suffix',lambda: None)
t=compiled['formal'].render(messages=scenarios['fresh'],tools=[],reasoning_effort='no_think',add_generation_prompt=True,fallback_strategy='reasoning_toolcall_retry');assert 'reasoning_effort:high' in t and t.endswith('Query A(2).')
t=compiled['formal'].render(messages=scenarios['history'],tools=[],reasoning_effort='high',raw_last_assistant=True);assert t.endswith('New answer') and 'NEW_TRACE_B' not in t
extra.append('formal raw last assistant bypasses synthetic think wrapper')
t=compiled['preview'].render(messages=scenarios['history'],tools=[tool],interleaved_thinking=True);assert 'OLD_TRACE_A' not in t and 'NEW_TRACE_B' in t
extra.append('preview explicit interleaved only after latest user')
t=compiled['formal'].render(messages=scenarios['history'],tools=[],preserved_thinking=True);assert 'OLD_TRACE_A' in t and 'NEW_TRACE_B' in t
extra.append('formal explicit preserved keeps earlier turns without tools')
base=compiled['base_embedded'].render(messages=scenarios['fresh'],add_generation_prompt=False);assert base.endswith('<｜hy_place▁holder▁no▁8｜>');extra.append('base template has distinct boundaries')
mapping=[]
for n in ['Hy3-preview','Hy3-preview-Base','Hy3','Hy3-FP8']:
 d=json.loads((C/'hf'/n/'tokenizer_config.json').read_bytes());tokens=d['added_tokens_decoder'];mapping.append({'model':n,'added_count':len(tokens),'selected_tokens':{k:tokens[k]['content'] for k in ['120000','120002','120006','120007','120025','120026','120029','120030','120043','120044']},'has_embedded_template':isinstance(d.get('chat_template'),str),'has_external_template':(C/'hf'/n/'chat_template.jinja').exists(),'maximum_length_is_sentinel':d['model_max_length']>10**20})
result={'passed':True,'scope':'Direct fixed Jinja text rendering in immutable sandbox; not model execution, tokenizer execution or server parser validation','python':sys.version,'jinja2':jinja2.__version__,'sandbox':'ImmutableSandboxedEnvironment, no relaxed attributes','cases':rows,'case_count':len(rows),'success':sum(x['success'] for x in rows),'expected_rejections':sum(not x['success'] for x in rows),'extra_checks':extra,'preview_external_embedded_AST_identical':ast_same,'formal_FP8_external_identical':True,'selected_tokenizer_metadata':mapping,'source_files':[{'path':p.relative_to(R).as_posix(),'sha256':sha(p.read_bytes())} for p in paths.values()],'not_verified':['tokenizer implementation and actual token IDs','server parsers and response IDs reconstruction','unrelated multimodal paths','native model, MTP, training or GPU kernels'],'upstream_full_text_outputs_ignored':True}
put(D/'template-check-v1.json',result);print({k:v for k,v in result.items() if k in ['passed','case_count','success','expected_rejections','extra_checks']})
