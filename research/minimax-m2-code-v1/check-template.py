from pathlib import Path
import argparse,hashlib,json,os,sys,traceback
for key in ['HF_HUB_OFFLINE','TRANSFORMERS_OFFLINE','HF_HUB_DISABLE_TELEMETRY']:os.environ[key]='1'
R=Path(__file__).resolve().parents[2];S=R/'.references/minimax-m2-primary-v1/hf/chat_template.jinja'
def main():
 parser=argparse.ArgumentParser();parser.add_argument('--out',type=Path,required=True);args=parser.parse_args();args.out=args.out.resolve();assert not args.out.exists();args.out.mkdir(parents=True)
 from transformers.utils.chat_template_utils import _compile_jinja_template
 template=_compile_jinja_template(S.read_text(encoding='utf8'));rows=[]
 def render(name,messages,tools=None,expected_error=None):
  try:
   output=template.render(messages=messages,tools=tools,add_generation_prompt=True)
   assert expected_error is None,('expected error',name);path=args.out/(name+'.txt');path.write_bytes(output.encode());rows.append({'name':name,'outcome':'rendered','path':path.relative_to(R).as_posix(),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()});return output
  except Exception as e:
   if expected_error is None:raise
   assert expected_error in str(e),(name,str(e));rows.append({'name':name,'outcome':'expected_rejection','exception':type(e).__name__,'message':str(e)});return None
 user={'role':'user','content':'QUESTION_A'};call=lambda name,arguments:{'type':'function','id':'id_'+name,'function':{'name':name,'arguments':arguments}}
 out=render('default-system',[user]);assert out.startswith(']~!b[]~b]system\nYou are MiniMax-M2') and out.endswith(']~b]ai\n<think>\n')
 out=render('latest-reasoning',[user,{'role':'assistant','content':'ANSWER_A','reasoning_content':'PLAN_A'}]);assert 'PLAN_A' in out and 'ANSWER_A' in out
 out=render('new-user-drops-old-reasoning',[user,{'role':'assistant','content':'ANSWER_A','reasoning_content':'PLAN_A'},{'role':'user','content':'QUESTION_B'},{'role':'assistant','content':'ANSWER_B','reasoning_content':'PLAN_B'}]);assert 'PLAN_A' not in out and 'PLAN_B' in out and 'ANSWER_A' in out
 out=render('embedded-latest',[user,{'role':'assistant','content':'<think>PLAN_A</think>ANSWER_A'}]);assert 'PLAN_A' in out and 'ANSWER_A' in out
 out=render('embedded-old',[user,{'role':'assistant','content':'<think>PLAN_A</think>ANSWER_A'},{'role':'user','content':'QUESTION_B'}]);assert 'PLAN_A' not in out and 'ANSWER_A' in out
 out=render('empty-explicit-reasoning-bypasses-embedded-split',[user,{'role':'assistant','content':'<think>PLAN_A</think>ANSWER_A','reasoning_content':''},{'role':'user','content':'QUESTION_B'}]);assert 'PLAN_A' in out
 out=render('multiple-embedded-blocks',[user,{'role':'assistant','content':'<think>PLAN_A</think>ANSWER_A<think>PLAN_B</think>ANSWER_B'}]);assert 'PLAN_A' in out and 'ANSWER_B' in out and 'PLAN_B' not in out and 'ANSWER_A' not in out
 wrapped=[{'type':'function','function':{'name':'lookup','description':'原创测试工具','parameters':{'type':'object','properties':{'x':{'type':'string'}}}}}]
 out=render('wrapped-tools',[user],tools=wrapped);assert '<tool>{' in out and '原创测试工具' in out
 render('flat-tools-rejected',[user],tools=[wrapped[0]['function']],expected_error='not JSON serializable')
 out=render('object-arguments',[user,{'role':'assistant','content':None,'reasoning_content':'PLAN_A','tool_calls':[call('lookup',{'x':'<literal>','enabled':False,'missing':None})]},{'role':'tool','content':'OBSERVATION_A','tool_call_id':'id_lookup'}]);assert '<parameter name="x"><literal></parameter>' in out and '>false</parameter>' in out and '>null</parameter>' in out and 'PLAN_A' in out and '<response>OBSERVATION_A</response>' in out
 render('json-string-arguments-rejected',[user,{'role':'assistant','content':None,'tool_calls':[call('lookup','{"x":"value"}')]}],expected_error='items')
 render('orphan-tool-rejected',[user,{'role':'tool','content':'OBSERVATION_A'}],expected_error='no previous assistant')
 base=[user,{'role':'assistant','content':None,'tool_calls':[call('a',{}),call('b',{})]},{'role':'tool','content':'OBS_A','tool_call_id':'id_a'},{'role':'tool','content':'OBS_B','tool_call_id':'id_b'}]
 correct=render('tool-ids-correct',base);wrong=[dict(x) for x in base];wrong[2]['tool_call_id']='id_b';wrong[3]['tool_call_id']='id_a';swapped=render('tool-ids-swapped',wrong);assert correct==swapped
 out=render('user-between-call-and-result',[*base[:2],{'role':'user','content':'QUESTION_B'},base[2]]);assert 'QUESTION_B' in out and 'OBS_A' in out
 out=render('nontext-and-late-system',[{'role':'system','content':'SYSTEM_A'}, {'role':'user','content':[{'type':'text','text':'TEXT_A'},{'type':'image_url','image_url':{'url':'https://example.invalid/SYNTHETIC_IMAGE'}}]},{'role':'system','content':'SYSTEM_B'},{'role':'developer','content':'DEV_A'}]);assert 'SYSTEM_A' in out and 'TEXT_A' in out and 'SYSTEM_B' not in out and 'DEV_A' not in out and 'SYNTHETIC_IMAGE' not in out
 report={'passed':True,'scope':'Actual fixed Jinja template through installed Transformers compiler;synthetic message markers,no model/tokenizer/API/tool execution.','cases':rows,'case_count':len(rows),'rejections':sum(x['outcome']=='expected_rejection' for x in rows),'observations':['Last-user boundary determines reasoning retention, not blanket all-history retention.','Explicit empty reasoning_content bypasses embedded think extraction;multiple embedded blocks lose middle content.','Wrapped tool schema and object arguments required by template;API JSON-string arguments need normalization.','Template does not validate tool_call_id association or late role ordering;caller must validate.','Image parts and later system/developer roles omitted in this text template.'],'template_sha256':hashlib.sha256(S.read_bytes()).hexdigest(),'source_script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'orig_argv':sys.orig_argv,'model_calls':0}
 (args.out/'results.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps({'passed':True,'case_count':len(rows),'expected_rejections':report['rejections']}))
if __name__=='__main__':main()
