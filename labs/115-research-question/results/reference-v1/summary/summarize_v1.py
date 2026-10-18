"""Exact finite counting for an explicitly authored study-design example, not model evaluation."""
from pathlib import Path
from fractions import Fraction
import argparse,hashlib,json

def need(ok,message):
    if not ok:raise ValueError(message)

def fraction(value):return str(value) if value is not None else None

def summarize(data):
    need(data.get('schema')=='lab115.author-cases.v1','unsupported_schema')
    need(data.get('origin')=='author_defined_counting_example_not_model_results','unsupported_origin')
    need(set(data.get('conditions',{}))=={'A','B'},'conditions_must_be_A_B')
    cases=data.get('cases');need(isinstance(cases,list) and len(cases)>0,'empty_or_invalid_cases')
    ids=set();groups={};values={'A':[],'B':[]};counts={c:{'complete':0,'timeout':0,'not_run':0,'success':0} for c in values}
    for row in cases:
        need(isinstance(row,dict),'invalid_case')
        qid=row.get('question_id');pid=row.get('parent_id')
        need(isinstance(qid,str) and bool(qid) and qid not in ids,'duplicate_or_invalid_question')
        need(isinstance(pid,str) and bool(pid),'invalid_parent');ids.add(qid);groups.setdefault(pid,[]).append(len(ids)-1)
        for condition in values:
            result=row.get(condition);need(isinstance(result,dict),'missing_condition')
            state=result.get('state');success=result.get('success')
            need(state in ('complete','timeout','not_run'),'invalid_state')
            need(type(success) is bool if state=='complete' else success is None,'invalid_success_label')
            counts[condition][state]+=1
            counts[condition]['success']+=int(success is True)
            values[condition].append(int(success) if state=='complete' else 0 if state=='timeout' else None)
    n=len(cases);conditions={}
    for c,nums in counts.items():
        low=Fraction(nums['success'],n);high=Fraction(nums['success']+nums['not_run'],n)
        conditions[c]={**nums,'planned':n,'task_success':fraction(low) if not nums['not_run'] else None,'task_success_bounds':[fraction(low),fraction(high)],'completion_fraction':fraction(Fraction(nums['complete'],n)),'success_given_complete':fraction(Fraction(nums['success'],nums['complete'])) if nums['complete'] else None}
    delta_low=Fraction(conditions['B']['task_success_bounds'][0])-Fraction(conditions['A']['task_success_bounds'][1])
    delta_high=Fraction(conditions['B']['task_success_bounds'][1])-Fraction(conditions['A']['task_success_bounds'][0])
    pairs=[None if a is None or b is None else b-a for a,b in zip(values['A'],values['B'])]
    by_parent={p:(sum(Fraction(pairs[i]) for i in indices)/len(indices) if all(pairs[i] is not None for i in indices) else None) for p,indices in groups.items()}
    known=all(v is not None for v in pairs)
    return {'origin':data['origin'],'model_execution':False,'planned_questions':n,'parent_materials':len(groups),'conditions':conditions,'paired_differences':pairs,'question_weighted_difference':fraction(sum(map(Fraction,pairs))/n) if known else None,'difference_bounds':[fraction(delta_low),fraction(delta_high)],'parent_differences':{p:fraction(v) for p,v in by_parent.items()},'equal_parent_difference':fraction(sum(by_parent.values())/len(by_parent)) if known else None,'uncertainty_inference':'not_performed; bounds reflect unresolved cells, not confidence intervals'}

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--input',required=True,type=Path);parser.add_argument('--output',required=True,type=Path);args=parser.parse_args()
    raw=args.input.read_bytes();result=summarize(json.loads(raw.decode('utf-8')))
    args.output.mkdir(parents=True,exist_ok=False)
    (args.output/'input.json').write_bytes(raw)
    (args.output/'summarize_v1.py').write_bytes(Path(__file__).read_bytes())
    result['input_sha256']=hashlib.sha256(raw).hexdigest()
    (args.output/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
