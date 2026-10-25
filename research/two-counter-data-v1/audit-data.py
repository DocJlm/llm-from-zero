from pathlib import Path
import ast,collections,hashlib,json,shutil,subprocess,sys,tempfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/158-two-counter';sys.path.insert(0,str(L))
from counter_io import *
from generate_data import reference,trace_ids,answer_ids,SPLITS,held_out,build
from independent_score import expected,score_one,score
from budget_controller import run_producer
from scripted_controls import oracle_producer,policies

# Repeated audit preserves byte-identical data and input contracts; only the v2 audit result is new.
original_write_json,original_write_jsonl=write_json,write_jsonl
def write_json(path,obj):
    if Path(path).exists():assert json.loads(Path(path).read_text(encoding='utf8'))==obj,path
    else:original_write_json(path,obj)
def write_jsonl(path,rows):
    if Path(path).exists():assert read_jsonl(path)==rows,path
    else:original_write_jsonl(path,rows)
data=L/'data-v1';all_tasks=[];all_families=set();stats={};max_input=0;max_target=0;true_trace=0;true_direct=0;negative_counts=collections.Counter()
for split,size in SPLITS.items():
    tasks=read_jsonl(data/'full'/split/'inputs.jsonl');truths=read_jsonl(data/'full'/split/'truth.jsonl');assert len(tasks)==len(truths)==size
    diag=read_jsonl(data/'diagnostic'/split/'inputs.jsonl');diag_truth=read_jsonl(data/'diagnostic'/split/'truth.jsonl');assert diag==tasks[:len(diag)] and diag_truth==truths[:len(diag)]
    for task,truth in zip(tasks,truths):
        validate_task(task);assert task['id']==truth['id'] and input_hash(task)==truth['input_hash']
        fam=family_hash(task);assert fam not in all_families;all_families.add(fam)
        n=len(task['operations']);assert (16<=n<=24) if split=='length_ood' else (4<=n<=12)
        assert held_out(task['operations'])==(split=='combination_ood')
        if split in ('train','validation','test'):
            bucket=int(fam[:8],16)%10;assert split==('train' if bucket<8 else 'validation' if bucket==8 else 'test')
        independent=expected(task);assert independent['final']==truth['final'] and independent['states']==truth['states']
        for label,p in policies().items():max_input=max(max_input,len(encode_input(task,p)))
        max_target=max(max_target,len(trace_ids(truth)),len(answer_ids(truth)))
        direct=run_producer(task,policy(),oracle_producer(task,'direct'),'analytic_reference');r=score_one(task,direct);assert r['success'];true_direct+=1
        trace=run_producer(task,policy(),oracle_producer(task),'analytic_reference');r=score_one(task,trace);assert r['success'] and r['trace_complete'];true_trace+=1
        # Three independently incorrect final fields, plus a complete answer with no EOS.
        for pos in (1,2,3):
            changed=json.loads(canonical(direct));old=changed['events'][pos]['token_id'];changed['events'][pos]['token_id']=TOKEN_ID[str((int(TOKENS[old])+1)%10)]
            assert not score_one(task,changed)['success'];negative_counts['wrong_final_'+str(pos)]+=1
        trunc=json.loads(canonical(direct));trunc['events']=trunc['events'][:-1];trunc['policy']=policy('H',max_new_tokens=4);trunc['stop_reason']='max_new_tokens'
        r=score_one(task,trunc,policy('H',max_new_tokens=4));assert not r['success'] and r['answer_correct'];negative_counts['missing_eos_after_right_digits']+=1
    stats[split]={'count':size,'diagnostic_subset':len(diag),'lengths':dict(sorted(collections.Counter(len(t['operations']) for t in tasks).items()))}
    all_tasks+=tasks
assert len(all_tasks)==len(all_families)==2816 and max_target<=256 and max_input<=256
train=read_jsonl(data/'full/train/inputs.jsonl');assert set(op for t in train for op in t['operations'])==set(OPS)
assert all({t['initial'][i] for t in train}==set(range(10)) for i in [0,1])
variants=read_jsonl(data/'interventions/inputs.jsonl');pairs=json.loads((data/'interventions/pairs.json').read_text(encoding='utf8'));byid={t['id']:t for t in variants}
assert len(variants)==32 and len(pairs)==16 and all(family_hash(t) not in all_families for t in variants)
intervention_evidence=[]
for pair in pairs:
    a,b=byid[pair['a']],byid[pair['b']];first,second=expected(a)['final'],expected(b)['final'];assert (first!=second)==pair['expected_final_change']
    old=run_producer(a,policy(),oracle_producer(a,'direct'),'analytic_reference');old['id']=b['id'];old['input_hash']=input_hash(b)
    result=score_one(b,old);assert result['success']==(not pair['expected_final_change'])
    intervention_evidence.append({**pair,'independent_final_a':first,'independent_final_b':second,'unchanged_old_answer_passes':result['success']})
    for p in (pair['policy_a'],pair['policy_b']):max_input=max(max_input,len(encode_input(a,p)),len(encode_input(b,p)))
# Rebuild in a new location: the complete 24-file data product must be byte reproducible.
with tempfile.TemporaryDirectory(prefix='two-counter-rebuild-') as temp:
    copy=Path(temp)/'dataset';build(copy,17)
    old_files={p.relative_to(data).as_posix():p for p in data.rglob('*') if p.is_file()}
    new_files={p.relative_to(copy).as_posix():p for p in copy.rglob('*') if p.is_file()}
    assert set(old_files)==set(new_files)
    for rel,p in old_files.items():assert p.read_bytes()==new_files[rel].read_bytes(),rel
source=ast.parse((L/'independent_score.py').read_text(encoding='utf8'));assert [x.module for x in ast.walk(source) if isinstance(x,ast.ImportFrom)]==['counter_io']
eval_tasks=[]
for split in ['test','length_ood','combination_ood']:eval_tasks+=read_jsonl(data/'diagnostic'/split/'inputs.jsonl')
write_jsonl(D/'diagnostic-eval-inputs.jsonl',eval_tasks)
write_jsonl(D/'all-inputs.jsonl',all_tasks)
write_json(D/'intervention-controls.json',{'source_kind':'analytic_reference_counterfactuals','neural_calls':0,'pairs':intervention_evidence})
write_json(L/'input-contract-v1.json',{'vocabulary':list(TOKENS),'vocabulary_size':len(TOKENS),'token_ids':TOKEN_ID,'input_limit':256,'output_limit':256,
 'max_observed_input_tokens_all_13_policies_and_interventions':max_input,'max_observed_reference_target_tokens':max_target,'max_observed_joint_length_upper_bound':max_input+max_target,
 'input_excludes':['task_id','input_hash','family_hash','reference_final','reference_trace'],'new_aliases_XY':'predeclared protocol symbols; only interventions use them',
 'training_budget_condition_distribution':'not yet implemented; must be locked before neural SFT','neural_model_calls':0})
result={'passed':True,'full_tasks':2816,'diagnostic_subset':40,'family_overlap':0,'source_schema_input_only':True,'full_trace_controls_passed':true_trace,'direct_controls_passed':true_direct,
 'negative_controls':dict(negative_counts),'intervention_pairs':16,'changed_answer_pairs':8,'unchanged_answer_pairs':8,'reproduced_data_files':len(old_files),'vocabulary':len(TOKENS),'max_input':max_input,'max_target':max_target,
 'splits':stats,'uniform_three_independent_digits_exact_success':'1/1000','uniform_two_digits_then_computed_checksum_exact_success':'1/100',
 'actual_model_calls':0,'backward_calls':0,'optimizer_updates':0,'warning':'All reference and perturbation outputs are analytic controls, not model performance.'}
write_json(D/'data-audit-v2.json',result);print(json.dumps(result,ensure_ascii=False))
