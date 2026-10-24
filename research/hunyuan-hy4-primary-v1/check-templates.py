from pathlib import Path
import json,hashlib,itertools,copy,sys
import jinja2
from jinja2.sandbox import ImmutableSandboxedEnvironment
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-hy4-primary-v1';O=C/'template-results-v1';O.mkdir(exist_ok=False)
def sha(b):return hashlib.sha256(b).hexdigest()
def fail(s):raise jinja2.TemplateError(s)
env=ImmutableSandboxedEnvironment(trim_blocks=True,lstrip_blocks=True)
env.globals['raise_exception']=fail
env.filters['tojson']=lambda x,**kw:json.dumps(x,ensure_ascii=kw.get('ensure_ascii',False),sort_keys=True)
paths={n:C/'hf'/n/'chat_template.jinja' for n in ['Hy4-preview','Hy4-preview-FP8']};compiled={n:env.from_string(p.read_text(encoding='utf8')) for n,p in paths.items()}
tool={'type':'function','function':{'name':'lookup','description':'Read an original lab ledger','parameters':{'type':'object','properties':{'key':{'type':'string'}}}}}
def call(i):return {'id':i,'type':'function','function':{'name':'lookup','arguments':{'key':i,'count':2}}}
def response(i,content=None):return {'role':'tool','tool_call_id':i,'content':content or 'RESPONSE_'+i}
history=[{'role':'user','content':'First'},{'role':'assistant','content':'Answer','reasoning':'OLD_REASON','reasoning_content':'IGNORED_REASON'},{'role':'user','content':'Second'},{'role':'assistant','content':'Answer2','reasoning_content':'NEW_REASON'}]
scenes={'plain':[{'role':'user','content':'Read ledger A'}],'history':history,'tools':[{'role':'user','content':'Find A'},{'role':'assistant','content':'','reasoning':'TOOL_REASON','tool_calls':[call('A')]},response('A')],'mixed':[{'role':'system','content':'SYS_FIRST'},{'role':'system','content':'SYS_SECOND'},{'role':'user','content':[{'type':'text','text':'TEXT1'},'TEXT2',{'type':'image_url','image_url':'NOT_FETCHED'}]}]}
rows=[];extras=[];outputs={}
def run(v,name,messages,**kwargs):
 values={'messages':messages,'tools':[],'add_generation_prompt':True};values.update(kwargs);rec={'variant':v,'id':name}
 try:
  out=compiled[v].render(**values);p=O/(v+'-'+name+'.txt');p.write_text(out,encoding='utf8',newline='\n');rec.update(success=True,path=p.relative_to(R).as_posix(),sha256=sha(out.encode()),bytes=len(out.encode()));outputs[v+'-'+name]=out
 except jinja2.TemplateError as e:out=None;rec.update(success=False,error_type=type(e).__name__,error=str(e))
 return out,rec
for v,scene,effort,preserve,tools_on in itertools.product(compiled,scenes,['default','high','no_think','low',None],['default',False,True],[False,True]):
 kw={'tools':[tool] if tools_on else []}
 if effort!='default':kw['reasoning_effort']=effort
 if preserve!='default':kw['preserved_thinking']=preserve
 name=f'matrix-{scene}-{effort}-{preserve}-{tools_on}';out,rec=run(v,name,scenes[scene],**kw)
 invalid=effort in ['low',None];assert rec['success']!=invalid,(v,name,rec);rec.update(expected_rejection=invalid,scene=scene,effort=effort,preserved=preserve,tools=tools_on)
 if not invalid:
  mode='high' if effort=='default' else effort;assert 'reasoning_effort:'+mode in out
  if scene=='history':
   assert ('OLD_REASON' in out)==(mode=='high' and (tools_on if preserve=='default' else preserve))
   assert ('NEW_REASON' in out)==(mode=='high');assert 'IGNORED_REASON' not in out
  if scene=='tools':assert ('TOOL_REASON' in out)==(mode=='high')
  if scene=='mixed':assert 'TEXT1TEXT2' in out and 'NOT_FETCHED' in out and out.count('reasoning_effort:')==1
  if scene!='history':assert out.endswith('<think:opensource>'+('</think:opensource>' if mode=='no_think' else ''))
 rows.append(rec)
def extra(v,name,messages,**kw):
 out,rec=run(v,'extra-'+name,messages,**kw);extras.append(rec);return out
for v in compiled:
 prefix=[{'role':'user','content':'Read three independent records'},{'role':'assistant','content':'','tool_calls':[call(i) for i in ['A','B','C']]}]
 expected=None
 for i,perm in enumerate(itertools.permutations('ABC')):
  out=extra(v,'permutation-'+str(i),prefix+[response(j) for j in perm]);assert out.index('RESPONSE_A')<out.index('RESPONSE_B')<out.index('RESPONSE_C')
  if expected is None:expected=out
  else:assert out==expected
 for name,rs in [('missing-id',[{'role':'tool','content':'MISS'},response('B'),response('A')]),('wrong-id',[response('X'),response('B'),response('A')]),('duplicate-response',[response('B','B1'),response('B','B2'),response('A')]),('short',[response('C'),response('A')])]:
  out=extra(v,name,prefix+rs);positions=[out.index(r['content']) for r in rs];assert positions==sorted(positions)
 p=copy.deepcopy(prefix);p[1]['tool_calls']=[call('A'),call('A')];out=extra(v,'duplicate-assistant-ids',p+[response('A'),response('B')]);assert out.count('RESPONSE_A')==2 and 'RESPONSE_B' not in out
 p=copy.deepcopy(prefix);p[1]['tool_calls'][1].pop('id');rs=[response('C'),response('B'),response('A')];out=extra(v,'missing-assistant-id',p+rs);assert out.index('RESPONSE_C')<out.index('RESPONSE_B')<out.index('RESPONSE_A')
 rs=[{'role':'tool','id':i,'content':'RESPONSE_'+i} for i in 'CBA'];out=extra(v,'response-id-fallback',prefix+rs);assert out==expected
 rs=[response(i) for i in 'CBA'];out=extra(v,'intervening-system',prefix+[{'role':'system','content':'BOUNDARY'}]+rs);assert out.index('RESPONSE_C')<out.index('RESPONSE_A')
 p=copy.deepcopy(prefix);p[1]['tool_calls'][0]['function']['arguments']='{"key":"A"}';assert extra(v,'string-arguments',p) is None
 for effort in ['high','no_think']:
  out=extra(v,'raw-'+effort,history,raw_last_assistant=True,reasoning_effort=effort);assert out.endswith('<｜hy_start:opensource｜>assistant<｜hy_middle:opensource｜>Answer2') and 'NEW_REASON' not in out
 out=extra(v,'retry',history,fallback_strategy='reasoning_toolcall_retry',reasoning_effort='no_think');assert 'reasoning_effort:high' in out and 'NEW_REASON' in out;assert out.endswith('<｜hy_end:opensource｜>')==(v=='Hy4-preview')
 out=extra(v,'retry-user',scenes['plain'],fallback_strategy='reasoning_toolcall_retry');assert out.endswith('<｜hy_end:opensource｜>') and '<｜hy_start:opensource｜>assistant' not in out
 out=extra(v,'reasoning-fallback',[{'role':'assistant','content':'A','reasoning':'','reasoning_content':'FALLBACK_REASON'}]);assert 'FALLBACK_REASON' in out
 deferred=copy.deepcopy(tool);deferred['function'].update(defer_loading=True,strict=True)
 out=extra(v,'deferred',scenes['plain'],tools=[deferred]);assert '"name": "lookup"' not in out
 outer=copy.deepcopy(tool);outer['defer_loading']=True;out=extra(v,'outer-defer',scenes['plain'],tools=[outer]);assert '"name": "lookup"' in out
 out=extra(v,'reference',prefix+[response('A',[{'type':'tool_reference','name':'lookup'}])],tools=[deferred]);assert out.count('"name": "lookup"')==1 and '"strict"' not in out and '"defer_loading"' not in out
 out=extra(v,'unknown-reference',prefix+[response('A',[{'type':'tool_reference','name':'unknown'}])],tools=[deferred]);assert '<tools>\n</tools>' in out
 out=extra(v,'output-list',prefix+[response('A',[{'output':'OUTPUT1'},{'output':'OUTPUT2'}])]);assert '<tool_response:opensource>OUTPUT1</tool_response:opensource><tool_response:opensource>OUTPUT2</tool_response:opensource>' in out
assert len(rows)==240 and sum(x['success'] for x in rows)==144
result={'passed':True,'scope':'Actual fixed templates in existing immutable Jinja sandbox; custom tojson uses sorted JSON keys; not native HF tokenizer, model or serving stack','python':sys.version,'jinja2':jinja2.__version__,'matrix_cases':len(rows),'success':sum(x['success'] for x in rows),'expected_rejections':sum(not x['success'] for x in rows),'extras':len(extras),'extra_expected_argument_rejections':2,'matrix':rows,'boundary_cases':extras,'source_files':[{'path':p.relative_to(R).as_posix(),'sha256':sha(p.read_bytes())} for p in paths.values()],'findings':['Valid unique IDs canonicalize six response orders; missing or ambiguous response IDs preserve original order','Duplicate assistant IDs A,A plus responses A,B render response A twice and omit B in both fixed templates; bad input requires outer validation','FP8 reasoning_toolcall_retry omits terminal assistant EOS, BF16 retains it','no_think suppresses saved reasoning even preserved_thinking=true','Unknown image mappings stringify as text; this is not image processing'],'model_or_tokenizer_calls':0}
with (D/'template-check-v1.json').open('x',encoding='utf8',newline='\n') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print({k:result[k] for k in ['passed','matrix_cases','success','expected_rejections','extras','extra_expected_argument_rejections']})
