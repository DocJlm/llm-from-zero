from pathlib import Path
import ast,copy,hashlib,itertools,json,subprocess,sys,tempfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/156-reservation-translation';sys.path.insert(0,str(L))
from reservation_data import build,make_pair,canonical
from reservation_render import render
from reservation_score import parse_notice,score_dataset,summarize,group_bootstrap
from protocol_contract import ContractError
def read(p):return [json.loads(s) for s in p.read_text('utf8').splitlines() if s.strip()]
checks=[]
def check(name,value):assert value,name;checks.append(name)
def rejects(name,fn):
    try:fn()
    except (ContractError,ValueError):checks.append(name)
    else:raise AssertionError(name)
out=L/'data-v2';full=build(out/'full','full');diag=build(out/'diagnostic','diagnostic')
temp=Path(tempfile.mkdtemp(prefix='llm-zero-translation156-data-'));again=build(temp/'diagnostic','diagnostic')
for row in diag['files']:
    check('deterministic_'+row['path'],(out/'diagnostic'/row['path']).read_bytes()==(temp/'diagnostic'/row['path']).read_bytes())
summary={};all_keys=[];fingerprints={}
for split in ['train','validation','test','ood']:
    inp=read(out/'full'/split/'inputs.jsonl');truth=read(out/'full'/split/'truth.jsonl')
    check(split+'_input_allowlist',all(set(r)=={'id','instruction_lang','direction','source','context','glossary','output_contract'} for r in inp))
    responses=[{'id':t['id'],'instruction_lang':t['instruction_lang'],'response':t['reference']} for t in truth]
    rows=score_dataset(inp,truth,responses);s=summarize(rows);check(split+'_all_original_references_joint',s['joint_rate']==1.0 and s['unknown_grammar']==0)
    summary[split]={'reference_summary':s,'bootstrap':group_bootstrap(rows,repeats=200)}
    all_keys += [(r['id'],r['instruction_lang']) for r in inp]
    fingerprints[split]={canonical({k:v for k,v in r.items() if k!='id'}) for r in inp}
    check(split+'_unique_content',len(fingerprints[split])==len(inp))
    prefix=read(out/'diagnostic'/split/'inputs.jsonl');check(split+'_diagnostic_prefix',prefix==inp[:len(prefix)])
    # Scorer must not inspect reference text when deriving semantics.
    altered=copy.deepcopy(truth)
    for t in altered:t['reference']='deliberately wrong unused text'
    check(split+'_reference_text_independent',score_dataset(inp,altered,responses)==rows)
check('global_unique_identity',len(set(all_keys))==len(all_keys))
for a,b in itertools.combinations(fingerprints,2):check(a+'_'+b+'_content_disjoint',not fingerprints[a]&fingerprints[b])
check('all_three_OOD_slices',set(full['splits']['ood']['ood_slices'])=={'condition','object','both'})
check('scorer_no_generator_import',not any(isinstance(n,ast.ImportFrom) and n.module in {'reservation_data','reservation_render'} for n in ast.walk(ast.parse((L/'reservation_score.py').read_text('utf8')))))
# Handwritten examples are independent of the rendering implementation.
expected={'actor':'member','action':'renew','allowed':False,'object':'pass','condition':'both','quantity':8,'unit':'hours','object_id':'{pass_id}'}
check('handwritten_English_semantics',parse_notice('Members must not renew the entry pass {pass_id} within 8 hours. This rule applies only before the deadline and after identity verification.','en')==expected)
check('handwritten_Chinese_semantics',parse_notice('在8小时内，禁止会员续期通行证{pass_id}。本规则仅在截止时间前并在身份核验后适用。','zh')==expected)
check('extra_explanation_unknown',parse_notice('说明：会员可以在8小时内续期通行证R01。','zh') is None)
# Full factorial slot changes on original templates, including conditions and held-out nouns.
factorial=0
for actor,action,allowed,obj,condition,lang,variant,terms in itertools.product(['member','guest','staff'],['reserve','renew','confirm','cancel'],[False,True],['access','pass','locker','desk'],['none','before','verified','both'],['en','zh'],[0,1],[False,True]):
    a={'actor':actor,'action':action,'allowed':allowed,'object':obj,'condition':condition,'quantity':8,'unit':'hours','object_id':'R01'}
    assert parse_notice(render(a,lang,variant,terminology=terms),lang)==a
    factorial+=1
check('factorial_3072_parse_roundtrips',factorial==3072)
# Explicit scoring controls. Outputs below are hand-edited, not model generations.
a=expected.copy();inp,truth=make_pair(a,'en-zh','structured',0,0,'fixture01')
def grade(response):return score_dataset([inp],[truth],[{'id':'fixture01','instruction_lang':'en','response':response}])[0]
good=json.loads(truth['reference']);check('structured_positive',grade(canonical(good))['joint_pass'])
negative=[]
def altered(label,change,field):
    value=copy.deepcopy(good);change(value);r=grade(canonical(value));check('negative_'+label,not r['joint_pass'] and r[field] is not True);negative.append({'name':label,'response':canonical(value),'result':r})
altered('negation',lambda v:v.update(notice=v['notice'].replace('不得','可以')),'semantic_pass')
altered('actor',lambda v:v.update(notice=v['notice'].replace('会员','访客')),'semantic_pass')
altered('unit',lambda v:v.update(notice=v['notice'].replace('小时','天')),'semantic_pass')
altered('number',lambda v:v.update(notice=v['notice'].replace('8','9')),'semantic_pass')
altered('condition',lambda v:v.update(notice=v['notice'].replace('并在身份核验后','')),'semantic_pass')
altered('wrong_object_term',lambda v:v.update(notice=v['notice'].replace('入场凭证','访问许可')),'semantic_pass')
altered('glossary_omitted',lambda v:v.update(notice=v['notice'].replace('入场凭证','通行证')),'term_pass')
altered('variable_renamed',lambda v:v.update(notice=v['notice'].replace('{pass_id}','{booking_id}')),'placeholder_pass')
altered('variable_duplicated',lambda v:v.update(notice=v['notice'].replace('{pass_id}','{pass_id}{pass_id}')),'placeholder_pass')
altered('immutable_id',lambda v:v.update(id='R01'),'structure_pass')
altered('immutable_boolean',lambda v:v.update(allowed=True),'structure_pass')
for label,value in [('empty_object','{}'),('null','null'),('copied_source',inp['source']),('missing_sentence',canonical({**good,'notice':'会员。'})),('extra_explanation',canonical({**good,'notice':good['notice']+'解释：完成。'}))]:
    r=grade(value);check('negative_'+label,not r['joint_pass']);negative.append({'name':label,'response':value,'result':r})
missing=score_dataset([inp],[truth],[]);check('missing_full_denominator',summarize(missing)['total']==1 and summarize(missing)['joint_rate']==0)
rejects('duplicate_responses_rejected',lambda:score_dataset([inp],[truth],[{'id':'fixture01','instruction_lang':'en','response':'x'}]*2))
rejects('unknown_response_rejected',lambda:score_dataset([inp],[truth],[{'id':'other','instruction_lang':'en','response':'x'}]))
bad=copy.deepcopy(truth);bad['slots'].pop('allowed');rejects('missing_truth_slot_rejected',lambda:score_dataset([inp],[bad],[]))
check('one_group_interval_unavailable',group_bootstrap(missing)['interval'] is None)
rejects('invalid_bootstrap_draws',lambda:group_bootstrap(missing,repeats=0))
result={'passed':True,'checks':len(checks),'cases':checks,'factorial_parse_roundtrips':factorial,'reference_rows_scored':sum(v['count'] for v in full['splits'].values()),'summaries':summary,'negative_controls':negative,'outside_rebuild':str(temp),'neural_forward':0,'autograd':0,'optimizer_updates':0,'scope':'original renderer/parser/structural scoring controls; no model quality claim'}
with (D/'data-checks-v2.json').open('x',encoding='utf8',newline='\n') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'passed':True,'checks':len(checks),'factorial':factorial,'reference_rows':result['reference_rows_scored'],'negative_controls':len(negative),'outside':str(temp)}))
