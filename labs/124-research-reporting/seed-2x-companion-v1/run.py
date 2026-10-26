"""Finite authored examples. No model, remote service, or arbitrary code input."""
import argparse
import datetime
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import platform

ROOT = Path(__file__).resolve().parent
STATES = {'success', 'failure', 'timeout', 'missing'}

def frac(value):
    return {'numerator': value.numerator, 'denominator': value.denominator, 'value': float(value)}

def integer(value, low=0, high=1000):
    if type(value) is not int or not low <= value <= high:
        raise ValueError('Expected bounded integer, not bool or float')
    return value

def repeated(rows):
    if not isinstance(rows, list) or not rows or len(rows)>100:
        raise ValueError('Expected 1..100 registered tasks')
    if any(not isinstance(row,list) or not row or len(row)>100 for row in rows):
        raise ValueError('Expected 1..100 registered attempts per task')
    k=len(rows[0]);n=len(rows)
    if any(len(row)!=k for row in rows) or any(type(s) is not str or s not in STATES for row in rows for s in row):
        raise ValueError('Mismatched registered attempt count or unknown status')
    successes=[sum(s=='success' for s in row) for row in rows]
    return {'tasks':n,'attempts_per_task':k,'registered_slots':n*k,'successful_slots':sum(successes),
            'mean_attempt_success':frac(Fraction(sum(successes),n*k)),
            'any_attempt_success':frac(Fraction(sum(s>0 for s in successes),n)),
            'all_attempts_success':frac(Fraction(sum(s==k for s in successes),n)),
            'status_counts':{s:sum(row.count(s) for row in rows) for s in sorted(STATES)}}

def rubric_metrics(rows, threshold):
    integer(threshold,0,100)
    if not isinstance(rows,list) or not rows or len(rows)>100:
        raise ValueError('Expected 1..100 tasks')
    for row in rows:
        if not isinstance(row,list) or len(row)!=2:
            raise ValueError('Expected [passed,total]')
        p,n=row;integer(n,1,1000);integer(p,0,n)
    ratios=[Fraction(p,n) for p,n in rows]
    return {'pooled':frac(Fraction(sum(p for p,n in rows),sum(n for p,n in rows))),
            'task_mean':frac(sum(ratios)/len(rows)),
            'threshold_percent':threshold,
            'qualified_tasks':sum(p*100>=threshold*n for p,n in rows),
            'task_total':len(rows),
            'threshold_rate':frac(Fraction(sum(x>=Fraction(threshold,100) for x in ratios),len(rows)))}

def compute(fixture):
    if fixture['schema']!=1 or fixture['provenance']!='authored_teaching_inputs_not_model_outputs':
        raise ValueError('Wrong authored fixture identity')
    tests=[[p,fixture['program_total_each']] for p in fixture['program_passed']]
    a=fixture['alignment'];reference=a['reference'];candidate=a['candidate']
    if len(reference)!=len(candidate) or not reference:
        raise ValueError('Alignment requires equal nonempty registered tasks')
    for x in reference+candidate:integer(x,0,1)
    dev=fixture['selection']['development_tenths'];heldout=fixture['selection']['heldout_tenths']
    if not dev or len(dev)!=len(heldout):raise ValueError('Mismatched selection variants')
    for x in dev+heldout:integer(x,0,10)
    chosen=max(range(len(dev)),key=dev.__getitem__)
    g=fixture['gate']
    for key in ['completion_tenths','recovery_tenths']:integer(g[key],0,10)
    for x in g['safety_values']:integer(x,0,1)
    return {
        'repeated':{name:repeated(rows) for name,rows in fixture['repeated'].items()},
        'rubrics':[rubric_metrics(fixture['rubrics'],t) for t in fixture['thresholds_percent']],
        'programs':{'full':rubric_metrics(tests,100),'almost':rubric_metrics(tests,95)},
        'alignment':{'reference_score':frac(Fraction(sum(reference),len(reference))),
                     'candidate_score':frac(Fraction(sum(candidate),len(candidate))),
                     'agreement':frac(Fraction(sum(x==y for x,y in zip(reference,candidate)),len(reference)))},
        'selection':{'chosen_index_from_development_only':chosen,
                     'development':frac(Fraction(dev[chosen],10)),
                     'heldout':frac(Fraction(heldout[chosen],10))},
        'gate':[{'safety':x,'score':frac(x*(Fraction(4,5)*Fraction(g['completion_tenths'],10)+Fraction(1,5)*Fraction(g['recovery_tenths'],10)))} for x in g['safety_values']]
    }

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',required=True,type=Path,help='New report file; existing files are refused')
    args=parser.parse_args()
    if args.out.exists():raise FileExistsError(args.out)
    fixture=json.loads((ROOT/'fixtures.json').read_text(encoding='utf-8'))
    result=compute(fixture)
    identities=[{'path':name,'bytes':(ROOT/name).stat().st_size,'sha256':hashlib.sha256((ROOT/name).read_bytes()).hexdigest()}
                for name in ['run.py','fixtures.json','README.md','SOURCES.md','LICENSE.md']]
    report={'provenance':fixture['provenance'],'created_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),
            'python':platform.python_version(),'sources':identities,'results':result,
            'model_calls':0,'training_runs':0,'benchmark_reproductions':0}
    args.out.parent.mkdir(parents=True,exist_ok=True)
    with args.out.open('x',encoding='utf-8',newline='\n') as f:
        json.dump(report,f,ensure_ascii=False,indent=2);f.write('\n')
    print(json.dumps({'status':'written','out':str(args.out),'model_calls':0},ensure_ascii=False))

if __name__=='__main__':main()
