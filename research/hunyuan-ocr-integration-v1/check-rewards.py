"""Reviewed rule functions on invented strings; no inference or remote judge."""
from pathlib import Path
import ast,copy,json,re,difflib,types,hashlib,traceback
from enum import Enum
from collections import defaultdict
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
C=R/'.references/hunyuan-ocr-code-v1/ocr';N=R/'.references/hunyuan-ocr-integration-v1/ocr'
records=[];cases=[]
def load(p,env,names=None,exclude=()):
    nodes=[]
    for node in ast.parse(p.read_text(encoding='utf8')).body:
        name=getattr(node,'name',None)
        if isinstance(node,(ast.FunctionDef,ast.ClassDef)) and (names is None or name in names) and name not in exclude:
            n=copy.deepcopy(node);nodes.append(n)
        elif isinstance(node,ast.Assign) and all(isinstance(t,ast.Name) for t in node.targets):
            ns=[t.id for t in node.targets]
            if names is None or any(x in names for x in ns):
                # Only pure constants/regex construction; no teds/backend/global service objects.
                if any(x in ns for x in ['teds','teds_struct','server_manager','DEFAULT_JUDGE_MODEL_NAME']):continue
                try:ast.literal_eval(node.value);nodes.append(copy.deepcopy(node))
                except (ValueError,TypeError):
                    if isinstance(node.value,ast.Call) and isinstance(node.value.func,ast.Attribute) and isinstance(node.value.func.value,ast.Name) and node.value.func.value.id=='re':nodes.append(copy.deepcopy(node))
    if names is not None:assert nodes
    records.append({'path':p.relative_to(R).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'selection':'AST definitions and pure constants only','nodes':[getattr(n,'name',','.join(t.id for t in n.targets) if isinstance(n,ast.Assign) else '') for n in nodes]})
    mod=ast.Module(body=[ast.ImportFrom(module='__future__',names=[ast.alias(name='annotations')],level=0)]+nodes,type_ignores=[])
    exec(compile(ast.fix_missing_locations(mod),str(p),'exec'),env)
def no_c_accelerator(*a):raise RuntimeError('Exercise source Python fallback, no package install')
env={'json':json,'re':re,'Enum':Enum,'difflib':difflib,'defaultdict':defaultdict,'traceback':traceback,'_lev_distance':no_c_accelerator}
load(C/'train_verl/reward/ocr_utils.py',env)
load(C/'train_verl/reward/task_scorers/text_metrics.py',env)
load(C/'train_verl/reward/task_scorers/spotting.py',env)
load(C/'train_verl/reward/task_scorers/parsing.py',env)
load(C/'inference/utils/output_utils.py',env,exclude=['main','encode_image_as_data_url'])
load(C/'inference/utils/tasks.py',env)
load(C/'train_verl/reward/ocr_scorer.py',env,names=['OCRScorer'])
load(N/'train_verl/reward_ocr.py',env,names=['compute_score'])
def check(name,condition,**details):
    assert bool(condition),(name,details);cases.append({'name':name,**details})
def score(a,b):return env['process_spotting_task'](a,b)
def box(text,coords=[0,0,10,10]):return json.dumps([{'box':coords,'text':text}])
check('12_prompt_routes',len(env['TASK_PROMPTS'])==12 and env['get_prompt']('doc_parse')!=env['get_prompt']('layout_parse'))
try:env['get_prompt']('unknown')
except KeyError:check('unknown_inference_prompt_rejected',True)
else:raise AssertionError('unknown prompt')
check('unqualified_task_substring',env['TaskType'].is_ie('brief_translation') and env['TaskType'].is_translate('brief_translation'),note='IE is checked before translation in dispatcher')
values=[env['piecewise_linear_transform'](x) for x in [0,1,2,3,4,5]]
check('judge_piecewise_mapping',all(abs(a-b)<1e-12 for a,b in zip(values,[0,.1,.2,.5,.8,1])),values=values)
check('normalization_is_not_exact_transcription',env['normalize_text']('<b>H₂ O</b>')=='H2O')
check('levenshtein_fallback_known_distance',env['levenshtein_distance']('kitten','sitting')==3)
check('spotting_identical',score(box('BETA'),box('BETA'))['reward']==1)
check('spotting_decimal_ignored_by_fast_path',score(box('12.5'),box('125'))['reward']==1,raw_strings_differ=True)
check('spotting_no_text_synonyms_differ',score('没有文字','')['reward']==1 and score('无文字','')['reward']==0)
check('spotting_raw_empty_fast_path',score('','')['reward']==1)
check('spotting_empty_list_same_fast_path',score('[]','[]')['reward']==1 and env['_detect_spotting_format']('[]')=='unknown')
check('spotting_bad_box_truncated_coords',env['_parse_format_json'](box('A',[0.9,1.9,10.9,11.9]))==[('A',0,1,10,11)])
check('spotting_text_parentheses_preserved',env['_parse_format3']('BOX (A)(0,0),(10,10)')==[('BOX (A)',0,0,10,10)])
good=env['_compare_spotting_results_soft']([('A',0,0,10,10)],[('A',0,0,10,10),('B',20,0,30,10)])
check('unmatched_reference_penalty',abs(good[1]-.5)<1e-6,reward=good[1])
emptybox=env['_compare_spotting_results_soft']([('',100,100,110,110)],[])
check('unmatched_empty_text_zero_distance',emptybox[1]==1,scope='Low-level comparator only; wrapper parsing may reject')
# Two overlapping reference boxes and an ambiguous prediction expose greedy order.
gt=[('X',0,0,10,10),('X',5,0,15,10)];amb=('X',2,0,12,10);exact=('X',0,0,10,10)
first=env['_compare_spotting_results_soft']([amb,exact],gt)[1];second=env['_compare_spotting_results_soft']([exact,amb],gt)[1]
check('greedy_matching_order_effect',first<second,ambiguous_first=first,exact_first=second)
check('parsing_two_sentinel_collision',env['calculate_score']('22','')==1 and env['process_mid_text']('A\n\nB')=='A2B')
check('parsing_plaintext_near_match_threshold',env['process_parsing_task']('A'*200+'B','A'*201)['reward']==1)
# Avoid executing any TEDS implementation: an exact table short-circuits before it.
def forbidden_teds(*a):raise AssertionError('TEDS backend outside this diagnostic scope')
env['teds']=env['teds_struct']=forbidden_teds
check('identical_table_returns_before_TEDS',env['process_parsing_task']('<table><tr><td>A</td></tr></table>','<table><tr><td>A</td></tr></table>')['reward']==1)
check('tail_short_eight_single_chars_not_detected',not env['has_tail_repetition']('A'*8))
check('tail_sixteen_single_chars_detected',env['has_tail_repetition']('A'*16))
check('tail_eight_pairs_detected',env['has_tail_repetition']('AB'*8))
check('tail_whitespace_ignored',not env['has_tail_repetition'](' '*80))
check('cleanup_2000_char_boundary',env['clean_repeated_substrings']('AB'*999)=='AB'*999 and env['clean_repeated_substrings']('AB'*1000)=='AB')
stats=defaultdict(int);raw='<table>\n<tr><td>\n(1,2),(3,4)\n</td></tr>\n</table>'
clean=env['apply_pattern_U'](raw,stats)
check('multiline_table_coordinate_content_removed', '(1,2)' not in clean,stats=dict(stats),note='Line-local table guard does not protect table body lines without tags')
stats=defaultdict(int);raw='$\\{(1,2),(3,4)\\}$';check('math_coordinate_content_protected',env['apply_pattern_U'](raw,stats)==raw)
raw=r'$$\begin{aligned}x &= a \\ &= b\end{aligned}$$';clean,stats=env['normalize_doc_parse_markdown'](raw)
check('aligned_continuation_not_split',stats.get('C_blocks',0)==0 and 'begin{aligned}' in clean)
raw=r'$$\begin{gather}x=1 \\ y=2\end{gather}$$';clean,stats=env['normalize_doc_parse_markdown'](raw)
check('independent_equations_split',stats.get('C_blocks',0)==1 and clean.count(r'\[')==2)
scorer=env['OCRScorer']()
check('judge_numeric_prefix_acceptance',scorer.validate_format_response('Final Score: 50','Translation')==5,note='Parser can accept a leading digit of out-of-range text')
env['_get_scorer']=lambda:scorer
outer=json.loads(scorer.process_scoring({'prompt':'','response':'','ref_answer':'','task_type':'Spotting'}))
adapter=env['compute_score'](solution_str='',ground_truth='',extra_info={'task_type':'Spotting'})
check('outer_empty_negative_reward_preserved',outer['reward']==-1 and adapter['score']==-1 and adapter['acc']==0,not_claiming_downstream_sample_drop=True)
env['_get_scorer']=lambda:types.SimpleNamespace(process_scoring=lambda obj:json.dumps({'reward':.4,'analysis':'fixture'}))
adapter=env['compute_score'](solution_str='a',ground_truth='b',extra_info={'task_type':'Parsing'})
check('adapter_acc_is_positive_reward_flag',adapter['score']==.4 and adapter['acc']==1)
class Stream:
    def __init__(self,pieces):self.pieces=pieces;self.closed=False
    def __iter__(self):
        for p in self.pieces:yield types.SimpleNamespace(choices=[types.SimpleNamespace(delta=types.SimpleNamespace(content=p))])
    def close(self):self.closed=True
stream=Stream(['x'*4000,'must not consume']);client=types.SimpleNamespace(chat=types.SimpleNamespace(completions=types.SimpleNamespace(create=lambda **kw:stream)))
text,stopped=env['infer_stream'](client,{})
check('stream_early_stop_char_boundary',stopped and stream.closed and len(text)==4000,external_requests=0)
result={'passed':True,'checks':cases,'checks_count':len(cases),'selected_sources':records,'scope':'Invented string/box fixtures; reviewed AST definitions; Levenshtein Python fallback forced; TEDS forbidden; judge and stream are transparent stubs','inference_API_calls':0,'model_calls':0,'autograd_calls':0,'optimizer_updates':0,'sample_drop_not_proven_from_adapter':True}
with (D/'reward-contracts-v1.json').open('x',encoding='utf8') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print({'passed':True,'checks':len(cases),'neural_calls':0,'external_requests':0})
