"""Run the pinned evaluator on original fixtures; all judge replies are explicit mocks."""
from pathlib import Path
import contextlib,importlib,io,json,logging,os,socket,sys,types
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;C=R/'.references/hunyuan-mt-code-v1/IFMTBench'
F=D/'fixtures';F.mkdir(exist_ok=False)
for key in list(os.environ):
    if key.startswith(('LLM_','EVAL_')):os.environ.pop(key)
network_attempts=[]
def blocked(*args,**kwargs):network_attempts.append('blocked');raise RuntimeError('network forbidden in offline protocol check')
socket.socket.connect=blocked;socket.create_connection=blocked
dotenv=types.ModuleType('dotenv');dotenv.load_dotenv=lambda *a,**k:None;sys.modules['dotenv']=dotenv
sys.path.insert(0,str(C))
config=importlib.import_module('config');judge=importlib.import_module('eval.llm_judge');scoring=importlib.import_module('eval.scoring');rules=importlib.import_module('eval.rule_validators');entry=importlib.import_module('run_eval')
logging.getLogger().setLevel(logging.ERROR)
mock_calls=[];reply={'success':True,'text':'1'}
def mock(prompt):mock_calls.append({'prompt_characters':len(prompt),'reply':reply['text'],'success':reply['success']});return reply['success'],reply['text'],''
judge._call_llm_with_retry=mock
results=[]
def check(name,actual,expected,scope='original fixture'):
    assert actual==expected,(name,actual,expected);results.append({'name':name,'actual':actual,'expected':expected,'scope':scope})
check('glossary_substring_not_word',rules.validate_glossary('cart',{'艺术':'art'})['valid'],True)
check('layout_empty_chunks_same_count',rules.validate_layout('@@@@',{'primary_delimiter':'@@','source_chunks':['A','B','C']},'A@@B@@C')['valid'],True)
check('json_semantics_changed',rules.validate_structured('{"hours":8,"allowed":false,"text":"member"}','{"hours":9,"allowed":true,"text":"guest"}','JSON')['valid'],True)
check('json_null_root_bypasses_structure',rules.validate_structured('{"text":"hello"}','null','JSON')['valid'],True)
check('json_extra_key_rejected',rules.validate_structured('{"text":"hi"}','{"text":"你好","extra":1}','JSON')['valid'],False)
check('html_attribute_value_and_name_removed',rules.validate_structured('<a href="/ticket" id="keep">Ticket</a>','<a>通行证</a>','HTML')['valid'],True)
check('csv_headers_and_numbers_changed',rules.validate_structured('id,text\n8,pass\n','编号,内容\n9,订单\n','CSV')['valid'],True)
check('markdown_all_data_rows_removed',rules.validate_structured('|id|text|\n|---|---|\n|8|pass|','|id|text|\n|---|---|','Markdown')['valid'],True)
check('markdown_data_row_column_count_unchecked',rules.validate_structured('|id|text|\n|---|---|\n|8|pass|','|id|text|\n|---|---|\n|8|','Markdown')['valid'],True)
check('code_duplicate_asset_multiplicity_unchecked',rules.validate_code_assets('{id}',['{id}','{id}'])['valid'],True)
check('code_empty_asset_list_passes',rules.validate_code_assets('wrong',[])['valid'],True)
check('code_missing_asset_rejected',rules.validate_code_assets('wrong',['{id}'])['valid'],False)
none={'score_type':'continuous','score':None};gate={'score_type':'gate','score':1.0}
check('all_missing_dimensions_compose_one',scoring.compose_multi_scores([none,{'score_type':'gate','score':None}])['final_score'],1.0)
check('missing_continuous_with_good_gate_compose_one',scoring.compose_multi_scores([gate,none])['final_score'],1.0)
check('failed_gate_remains_zero',scoring.compose_multi_scores([{'score_type':'gate','score':0.0},{'score_type':'continuous','score':1.0}])['final_score'],0.0)
summary=scoring.compute_summary([{'class':['x'],'final_score':1.0},{'class':['x'],'final_score':None,'error':'Model output not found'}])
check('missing_output_not_in_average',summary,{'total_items':2,'scored_items':1,'overall_avg':1.0,'single_constraint':{"['x']":{'count':1,'avg_score':1.0}},'multi_constraint':{}})
buf=io.StringIO()
with contextlib.redirect_stdout(buf):scoring.print_summary([{'class':['x'],'final_score':0.0}])
check('zero_subgroup_printed_NA','N/A' in buf.getvalue(),True)
batch=scoring.batch_score([{'md5':'a','instruction_lang':'中文','class':['机器翻译-结构化数据翻译'],'origin_text':'{"x":"a"}','data_format':'JSON'},{'md5':'b','instruction_lang':'中文','class':['机器翻译-结构化数据翻译']}],{('a','中文'):'{"x":"甲"}'},workers=1)
check('real_batch_missing_row_retained_as_error',len(batch)==2 and batch[1]['error']=='Model output not found',True)
check('real_batch_summary_denominator_one',scoring.compute_summary(batch)['scored_items'],1)
responses=[{'md5':'same','instruction_lang':'中文','response':'first'},{'md5':'same','instruction_lang':'中文','response':'last'},{'md5':'same','instruction_lang':'英语','response':'english'}]
p=F/'duplicate-responses.jsonl';p.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in responses),encoding='utf8');loaded=entry.load_responses(str(p))
check('duplicate_language_key_last_wins',loaded['by_lang'][('same','中文')],'last')
check('fallback_uses_last_other_language',loaded['fallback']['same'],'english')
reply.update(success=False,text='synthetic service failure')
multi=scoring.score_one_item({'md5':'fail','class':['机器翻译-风格指令遵循','机器翻译-带上下文背景翻译'],'input':'style and context','output':'fixture'},'fixture output')
check('two_real_judge_failures_multi_becomes_one',multi['final_score'],1.0,'mock transport failures through actual judge functions')
single=scoring.score_one_item({'class':['机器翻译-风格指令遵循'],'input':'style','output':'fixture'},'fixture')
check('same_failure_single_is_null',single['final_score'],None)
reply.update(success=True,text='{"scores":{"style":10,"background":null}}')
check('out_of_range_judge_not_clamped',judge.score_style_background_judge('style','ref','out','style')['if_score'],2.0)
reply['text']='{"scores":{"style":true,"background":null}}'
check('boolean_judge_accepted_as_number',judge.score_style_background_judge('style','ref','out','style')['if_score'],.2)
reply['text']='{"scores":{"style":[4],"background":null}}'
check('judge_list_first_number_accepted',judge.score_style_background_judge('style','ref','out','style')['if_score'],.8)
reply['text']='not valid';check('judge_parse_failure_null',judge.score_style_background_judge('style','ref','out','style')['if_score'],None)
# Exercise the actual CLI main --skip-llm with mocked transport; no real API.
items=[{'md5':'style','instruction_lang':'中文','class':['机器翻译-风格指令遵循'],'input':'use a formal style','output':'reference'},
       {'md5':'glossary','instruction_lang':'中文','class':['机器翻译-术语表约束翻译'],'input':'use the glossary','output':'required','term_dict':{'x':'required'}}]
p=F/'skip-data.jsonl';p.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in items),encoding='utf8')
q=F/'skip-responses.jsonl';q.write_text(''.join(json.dumps({'md5':r['md5'],'instruction_lang':'中文','response':'other'},ensure_ascii=False)+'\n' for r in items),encoding='utf8')
reply['text']='1';before=len(mock_calls);saved=sys.argv[:]
sys.argv=['run_eval.py','--input_data',str(p),'--input_response',str(q),'--output_dir',str(F/'skip-results'),'--workers','1','--skip-llm']
with contextlib.redirect_stdout(io.StringIO()):entry.main()
sys.argv=saved
check('skip_llm_still_routes_two_judge_calls',len(mock_calls)-before,2,'actual main; mocked judge transport')
check('rebound_config_does_not_change_imported_set',bool(scoring.CLASS_LLM_JUDGE) and not config.CLASS_LLM_JUDGE,True)
check('no_network_attempts',len(network_attempts),0)
out={'passed':True,'groups':len(results),'actual_modules':['run_eval.py','config.py','eval/scoring.py','eval/rule_validators.py','eval/llm_judge.py'],
 'judge_transport':'explicit mock; no actual API; dotenv no-op because dependency absent; Python socket guard only, not OS sandbox','mock_judge_calls':len(mock_calls),'real_API_calls':0,'neural_forward':0,'autograd':0,'updates':0,'items':results,'mock_replies':mock_calls,'scope':'counterexamples establish code paths, not benchmark/model scores'}
with (D/'evaluation-checks.json').open('x',encoding='utf8') as f:json.dump(out,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'passed':True,'groups':len(results),'mock_judge_calls':len(mock_calls),'real_API_calls':0}))
