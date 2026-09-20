"""Original exact finite DARE examples and source-boundary checks; no upstream imports."""
import argparse
import ast
from fractions import Fraction as F
from itertools import product
import hashlib
import json
from pathlib import Path
import torch

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / '.references/dare-primary/code'
checks = []


def record(name, passed, **details):
    assert passed, (name, details)
    checks.append({'name': name, 'passed': True, **details})


def enum(delta, drop):
    rows = []
    for keep in product([0,1], repeat=len(delta)):
        prob = F(1)
        for k in keep:
            prob *= (1-drop) if k else drop
        value = [F(d)*k/(1-drop) for d,k in zip(delta,keep)]
        rows.append({'keep': keep, 'probability': prob, 'delta': value})
    return rows


def expectation(rows, fn):
    return sum((r['probability']*fn(r) for r in rows), F(0))


def encode(value):
    if isinstance(value,F):
        return {'exact':str(value),'float':float(value)}
    if isinstance(value,dict):
        return {k:encode(v) for k,v in value.items()}
    if isinstance(value,(list,tuple)):
        return [encode(v) for v in value]
    return value


def source_tree(name):
    return ast.parse((SRC/name).read_text(encoding='utf8'))


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output',type=Path)
    args=ap.parse_args()
    if args.output and args.output.exists():
        raise FileExistsError(args.output)
    manifest=json.loads((ROOT/'research/manifests/dare-primary-code.json').read_text(encoding='utf8'))
    for item in manifest['sources']:
        raw=(ROOT/item['path']).read_bytes()
        assert hashlib.sha256(raw).hexdigest()==item['sha256']
    examples=[]
    for p in [F(1,2),F(9,10)]:
        delta=[1,-2]; rows=enum(delta,p)
        mean=[expectation(rows,lambda r,i=i:r['delta'][i]) for i in range(2)]
        var=[expectation(rows,lambda r,i=i:(r['delta'][i]-mean[i])**2) for i in range(2)]
        expectedvar=[p/(1-p)*d*d for d in delta]
        record(f'unbiased_delta_p{p}',mean==list(map(F,delta)),mean=mean)
        record(f'variance_p{p}',var==expectedvar,variance=var)
        outputs=[2*r['delta'][0]+3*r['delta'][1] for r in rows]
        linear_mean=expectation(rows,lambda r:2*r['delta'][0]+3*r['delta'][1])
        linear_var=expectation(rows,lambda r:(2*r['delta'][0]+3*r['delta'][1]-linear_mean)**2)
        record(f'fixed_linear_p{p}',linear_mean==-4 and linear_var==p/(1-p)*40,
               mean=linear_mean,variance=linear_var,individual_outputs=outputs)
        examples.append({'drop':p,'delta':delta,'rows':rows})
    rows=enum([1],F(1,2))
    nonlinear=expectation(rows,lambda r:max(F(0),-1+r['delta'][0]))
    record('nonlinear_counterexample',nonlinear==F(1,2),expected_relu=nonlinear,relu_full_weight=0)
    sparse=[2,0]; final=[2+sparse[0],3+sparse[1]]
    record('sparse_delta_dense_model',sum(v!=0 for v in sparse)==1 and sum(v!=0 for v in final)==2,
           sparse_delta=sparse,final_weight=final)
    rows=enum([1,-2],F(1,2))
    count_mean=expectation(rows,lambda r:sum(r['keep']))
    record('random_count_not_exact_count',count_mean==1 and sorted(set(sum(r['keep']) for r in rows))==[0,1,2],
           expected_count=count_mean,possible_counts=[0,1,2])
    magnitude=[0,6]
    record('magnitude_rescale_not_unbiased',magnitude!=[1,3],input=[1,3],rescaled=magnitude)
    independent=[]
    for ka,kb in product([0,1],repeat=2):
        independent.append(F(1,2)*(2*ka-2*kb))
    shared=[F(1,2)*(2*k-2*k) for k in [0,1]]
    record('merge_mask_correlation',sum(independent)/4==0 and sum(x*x for x in independent)/4==F(1,2)
           and shared==[0,0],independent_values=independent,shared_values=shared)
    # Boundary arithmetic uses fresh tensors and primitives; the upstream module is never imported.
    t=torch.tensor([1.,2.,3.,4.],dtype=torch.float64)
    cutoff=t.abs().kthvalue(2).values
    ties=t*(t.abs()>=cutoff)
    record('ties_inclusive_kth_retains_three',ties.tolist()==[0.,2.,3.,4.],drop=.5,result=ties.tolist())
    tied=torch.tensor([1.,1.,1.,4.],dtype=torch.float64)
    cutoff=tied.abs().kthvalue(2).values
    mp=tied*(tied.abs()>cutoff)
    record('magnitude_ties_drop_more',mp.tolist()==[0.,0.,0.,4.],requested_drop=.5,actual_drop=.75)
    try:
        t.kthvalue(0)
    except RuntimeError as exc:
        record('magnitude_k_zero_error',True,exception=str(exc))
    else:
        raise AssertionError('kthvalue(0) unexpectedly accepted')
    zero=t*(1-torch.ones_like(t))
    record('p1_zero_endpoint_is_not_unbiased',zero.tolist()==[0.]*4,result=zero.tolist())
    # Fix exact source identities/locations supporting the hand-read call chain.
    masktree=source_tree('model_merging_methods/mask_weights_utils.py')
    maskfn=next(n for n in masktree.body if isinstance(n,ast.FunctionDef) and n.name=='mask_input_with_mask_rate')
    conditions=[ast.unparse(n.test) for n in ast.walk(maskfn) if isinstance(n,ast.If)]
    record('source_p1_rescale_guard','use_rescale and mask_rate != 1.0' in conditions,
           file='model_merging_methods/mask_weights_utils.py',conditions=conditions)
    llmtree=source_tree('merge_llms_instruct_math_code.py')
    methods=[]
    for call in ast.walk(llmtree):
        if not isinstance(call,ast.Call) or not call.args or not isinstance(call.args[0],ast.Constant):
            continue
        if call.args[0].value in ['--merging_method_name','--mask_apply_method']:
            choices=next(k.value for k in call.keywords if k.arg=='choices')
            methods.append({'argument':call.args[0].value,'choices':ast.literal_eval(choices),'line':call.lineno})
    record('decoder_cli_omits_ties',len(methods)==2 and all('ties_merging' not in m['choices'] for m in methods),arguments=methods)
    gluetre=source_tree('merge_plms_glue.py')
    evals=[]
    for call in ast.walk(gluetre):
        if isinstance(call,ast.Call) and ast.unparse(call.func)=='CustomizedTrainer':
            kw=next(k for k in call.keywords if k.arg=='eval_dataset')
            evals.append({'line':call.lineno,'eval_dataset':ast.unparse(kw.value)})
    record('glue_evaluation_dataset_chain',sorted(e['eval_dataset'] for e in evals)==['test_dataset','trainer.eval_dataset'],
           calls=evals,interpretation='Hand-read caller uses target metric to select best and save it; AST here records the two dataset assignments, not end-to-end execution.')
    grids=[ast.literal_eval(n.value) for n in ast.walk(gluetre)
           if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='weight_mask_rate_range' for t in n.targets)]
    record('code_five_drop_rates_not_paper_nine',grids==[[.1,.3,.5,.7,.9]],grids=grids)
    out={'schema':'dare-primary-original-mechanisms-v1','date':'2026-09-20','passed':True,'count':len(checks),
         'scope':'Exact rational enumeration, original Torch primitives and AST identities; no upstream imports, training, model weights or performance replication',
         'plan_sha256':hashlib.sha256((ROOT/'research/reading/dare-primary-mechanism-plan.md').read_bytes()).hexdigest(),
         'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
         'torch':str(torch.__version__),'examples':examples,'checks':checks}
    if args.output:
        with args.output.open('x',encoding='utf8',newline='\n') as f:
            json.dump(encode(out),f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
    print(json.dumps({'passed':True,'checks':len(checks),'scope':out['scope']}))


if __name__=='__main__':
    main()
