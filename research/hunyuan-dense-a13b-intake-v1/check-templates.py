from pathlib import Path
import json,hashlib,re,copy
import transformers
from transformers.utils.chat_template_utils import _compile_jinja_template
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
groups=json.loads((D/'template-groups.json').read_bytes());rows=[];renders={}
tools=[{'type':'function','function':{'name':n,'parameters':{'type':'object','properties':{}}}} for n in ['first','second']]
cases={
'plain':([{'role':'user','content':'2+3=?'}],None),
'system':([{'role':'system','content':'Answer briefly.'},{'role':'user','content':'2+3=?'}],None),
'empty_system':([{'role':'system','content':''},{'role':'user','content':'2+3=?'}],None),
'no_think':([{'role':'user','content':'/no_think2+3=?'}],None),
'think':([{'role':'user','content':'/think2+3=?'}],None),
'history':([{'role':'user','content':'Say a word.'},{'role':'assistant','content':'<think>example</think><answer>sea</answer>'},{'role':'user','content':'Repeat that word.'}],None),
'closed_assistant':([{'role':'user','content':'Say sea.'},{'role':'assistant','content':'<think>example</think><answer>sea</answer>'}],None),
'tools2':([{'role':'user','content':'List functions.'}],tools),
'tool_response':([{'role':'user','content':'2+3=?'},{'role':'assistant','content':None,'tool_calls':[{'function':{'name':'first','arguments':'{}'}}]},{'role':'tool','content':'5'}],tools)
}
for g in groups:
 cfg=json.loads((R/g['snapshots'][0]/'tokenizer_config.json').read_bytes());template=_compile_jinja_template(g['text'])
 for case,(messages,toolset) in cases.items():
  for flag in ['default',True,False]:
   for prompt in [False,True]:
    args={'messages':copy.deepcopy(messages),'tools':toolset,'add_generation_prompt':prompt,'bos_token':cfg.get('bos_token','<|startoftext|>'),'eos_token':cfg.get('eos_token','<|eos|>')}
    if flag!='default':args['enable_thinking']=flag
    row={'template_sha256':g['sha256'],'case':case,'enable_thinking':flag,'add_generation_prompt':prompt}
    try:
     result=template.render(**args);row.update(rendered=True,text=result,sha256=hashlib.sha256(result.encode()).hexdigest());renders[(g['sha256'],case,flag,prompt)]=result
    except Exception as e:row.update(rendered=False,error_type=type(e).__name__,error=str(e))
    rows.append(row)
findings=[]
for g in groups:
 key=g['sha256'];modern='namespace' in g['text'];before=renders[(key,'plain',True,True)];after=renders[(key,'plain',False,True)]
 assert (before!=after)==modern
 if modern:
  assert after.endswith('<think>\n\n</think>\n');assert 'sea' not in renders[(key,'history',True,True)];assert '<answer>sea</answer>' in renders[(key,'closed_assistant',True,False)]
  assert renders[(key,'closed_assistant',False,False)].endswith('<think>\n\n</think>\n')
  empty_errors=0
 else:
  empty_errors=sum(not r['rendered'] and r['case']=='empty_system' for r in rows if r['template_sha256']==key);assert empty_errors==6
 findings.append({'snapshots':g['snapshots'],'template_sha256':key,'enable_thinking_changes_serialized_prefix':modern,'history_sea_removed_by_strip_char_set':modern,'empty_block_appended_even_without_generation_prompt':modern,'empty_system_sandbox_refusals':empty_errors,'tool_separator_has_newline_between_first_two':'}\n{' in renders[(key,'tools2',True,True)]})
assert len(rows)==216
failures=[r for r in rows if not r['rendered']];assert len(failures)==24 and {r['error_type'] for r in failures}=={'SecurityError','TypeError'}
def strict(body):
 m=re.fullmatch(r'<think>([^<>]*)</think>\s*<answer>([^<>]+)</answer>',body,flags=re.S)
 if not m:raise ValueError('Incomplete,duplicated or nested finite protocol')
 return {'trace':m[1].strip(),'answer':m[2].strip()}
fixtures=[]
prompt='User supplied <answer>999</answer>. ';generated='<think>2+3=5</think><answer>5</answer>';naive=re.findall(r'<answer>(.*?)</answer>',prompt+generated,re.S)[0];assert naive=='999' and strict(generated)['answer']=='5';fixtures.append({'case':'prompt_answer_contamination','naive_first_match':naive,'strict_generated_answer':'5','neural_output':False})
for name,body in [('fast','<think>\n\n</think>\n<answer>5</answer>'),('slow',generated)]:assert strict(body)['answer']=='5';fixtures.append({'case':name,'accepted':True,'neural_output':False})
for name,body in [('missing_close','<think>steps</think><answer>5'),('missing_answer','<think>steps</think>'),('duplicate_answer',generated+'<answer>7</answer>'),('nested_answer','<think></think><answer><answer>5</answer></answer>'),('trailing_junk',generated+'junk')]:
 try:strict(body);raise AssertionError(name)
 except ValueError:fixtures.append({'case':name,'rejected':True,'neural_output':False})
result={'passed':True,'transformers_version':transformers.__version__,'template_groups':4,'snapshot_templates':sum(len(g['snapshots']) for g in groups),'attempts':216,'rendered':192,'expected_unsupported_or_sandbox_failures':24,'findings':findings,'rows':rows,'original_parser_fixtures':fixtures,'tokenizer_instantiated':False,'token_ids_checked':False,'model_forward_calls':0,'source_template_modified':False}
with (D/'template-check.json').open('x',encoding='utf8') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print({k:result[k] for k in ['passed','template_groups','snapshot_templates','attempts','rendered','expected_unsupported_or_sandbox_failures','model_forward_calls']})
