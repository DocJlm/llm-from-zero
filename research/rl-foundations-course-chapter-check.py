"""Execute the four complete chapter snippets and check their bounded arithmetic."""
from pathlib import Path
from fractions import Fraction as F
from contextlib import redirect_stdout
import argparse,ast,hashlib,io,json,math,re,subprocess,sys

ROOT=Path(__file__).resolve().parents[1]
DRAFT=ROOT/'research/reading/rl-foundations-drafts'
FILES=['learning-from-scores.md','policy-gradients-from-expectations.md']
REPORT=ROOT/'labs/58-policy-gradient-tree/outputs/cpu-formal-v1/report.json'
checks=[]
def check(name,condition,detail=None):
    assert condition,name
    checks.append({'name':name,'passed':True,'detail':detail})
def identity(path):return {'path':path.relative_to(ROOT).as_posix(),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path);args=parser.parse_args()
    snippets=[];documents=[]
    for name in FILES:
        path=DRAFT/name;text=path.read_text(encoding='utf8');documents.append(text)
        blocks=re.findall(r'^```python\n(.*?)^```',text,flags=re.M|re.S)
        check(f'{name}_two_complete_python_blocks',len(blocks)==2)
        check(f'{name}_six_exercises_and_answers',len(re.findall(r'^### [1-6]\. ',text,flags=re.M))==6 and text.count('<summary>展开解答</summary>')==6 and text.count('<details>')==text.count('</details>')==6)
        for i,code in enumerate(blocks):
            tree=ast.parse(code)
            assert not any(isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id in ('open','eval','exec','__import__') for n in ast.walk(tree))
            namespace={};capture=io.StringIO()
            with redirect_stdout(capture):exec(compile(tree,f'<{name}:{i}>','exec'),namespace)
            snippets.append({'file':name,'block':i,'output':capture.getvalue(),'namespace':namespace})
    a,b,c,d=[s['namespace'] for s in snippets]
    check('1101_sampling_threshold_and_expectation',a['choose'](F(1,4),F(1,4))=='B' and a['expected_score']==F(3,2),snippets[0]['output'])
    check('1101_four_paths_normalized_and_J',b['probability_sum']==1 and b['expected_return']==F(4,3),snippets[1]['output'])
    check('1102_finite_sum_matches_direct_gradient',c['estimated_gradient_mean']==c['direct_gradient']==F(3,8),snippets[2]['output'])
    report=json.loads(REPORT.read_text(encoding='utf8'))
    actual=report['variants']['fixed_tape_reward_to_go'][0]
    check('1102_torch_snippet_matches_formal_saved_loss_and_gradient',abs(d['loss'].item()-actual['loss'])<1e-14 and max(abs(x-y) for x,y in zip(d['z'].grad.tolist(),actual['loss_gradient']))<1e-14,snippets[3]['output'])
    check('1102_all_explained_tensor_shapes',tuple(d['z'].shape)==(3,) and all(tuple(d[k].shape)==(8,2) for k in ('actions','rewards','states','selected_logits','logp','return_to_go')))
    check('1102_snippet_actual_actions_and_rewards_match_saved_rollout',d['actions'].tolist()==[x['actions'] for x in actual['traces']] and d['rewards'].tolist()==[x['rewards'] for x in actual['traces']])
    check('1101_probability_change_is_not_direct_logit_addition',1/(1+math.exp(-(math.log(1/3)+.225)))>.25 and not math.isclose(1/(1+math.exp(-(math.log(1/3)+.225))),.475))
    check('1101_conditional_return_and_AB',F(1,3)*F(1,4)==F(1,12) and F(3,4)*4+F(1,4)*0==3)
    check('1102_reward_shift_keeps_gradient',(F(1,4)*2*F(3,4))==F(3,8))
    wrong=F(1,4)*3*F(3,16)+F(3,4)*1*F(-3,16)
    check('1102_probability_instead_of_log_probability_counterexample',wrong==0 and wrong!=F(3,8))
    check('1102_AB_total_vs_remaining',0*F(-3,4)==0 and -1*F(-3,4)==F(3,4))
    check('1102_two_gradient_estimator_variances',F(1,4)-F(1,4)**2==F(3,16) and (F(1,4)+F(1,12))*F(3,4)**2-F(1,4)**2==F(1,8))
    for variant,steps in report['variants'].items():
        numbers=[f'{s["exact_return_after"]:.6f}' for s in steps]
        check(f'1102_{variant}_table_is_rounded_actual_output',all(n in documents[1] for n in numbers),numbers)
    check('formal_report_check_counts',report['verification']['count']==30 and report['verification']['finite_difference_coordinates']==18)
    help_run=subprocess.run([sys.executable,'-B',str(ROOT/'labs/58-policy-gradient-tree/run_lab.py'),'--help'],capture_output=True,text=True,check=True)
    check('documented_run_and_resume_cli_options_exist',all(option in help_run.stdout for option in ('--output-dir','--resume','--resume-output')))
    result={'status':'passed','scope':'four chapter snippets, bounded arithmetic, report citations, CLI; no optimizer updates',
            'count':len(checks),'inputs':[identity(DRAFT/n) for n in FILES]+[identity(REPORT)],
            'snippets':[{k:v for k,v in s.items() if k!='namespace'} for s in snippets],'checks':checks}
    raw=json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n'
    if args.output:
        with args.output.open('x',encoding='utf8',newline='\n') as f:f.write(raw)
        print(json.dumps({'status':'passed','count':len(checks),'output':str(args.output)},ensure_ascii=False))
    else:print(raw,end='')
if __name__=='__main__':main()
