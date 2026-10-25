"""Persisted synthetic edge cases, including a deliberately false token-count declaration."""
import argparse
from pathlib import Path
from counter_io import VERSION,TOKEN_ID,token_ids,policy,write_json
from generate_data import reference,answer_ids
from scripted_controls import oracle_producer,sequence_producer
from budget_controller import run_producer
from independent_score import score_one

def make(out):
    out=Path(out);out.mkdir(exist_ok=False)
    task={'id':'meter-fixture','version':VERSION,'initial':[2,4],'operations':['ADD0_3','SWAP','SUM0'],'registers':['A','B']}
    rows=[]
    def add(name,p,producer):
        response=run_producer(task,p,producer,'scripted_fixture');result=score_one(task,response,p)
        rows.append({'name':name,'task':task,'response':response,'independent_result':result})
    for label,claim in [('correct_report','5'),('false_report','2')]:
        names=['THINK','STATE','5','4','SEP','REFLECT',claim,'ENDREFLECT','ENDTHINK','ANSWER','9','5','4','EOS']
        add(label,policy('S',16),sequence_producer(token_ids(names)))
    add('zero_prefill',policy('S',0),oracle_producer(task))
    add('zero_forced',policy('F',0),oracle_producer(task))
    add('forced_partial_state',policy('F',3),oracle_producer(task))
    add('answer_digits_without_eos',policy('H',max_new_tokens=4),oracle_producer(task,'direct'))
    add('eos_on_cap',policy('H',max_new_tokens=5),oracle_producer(task,'direct'))
    def forbidden(prefix):raise AssertionError('must not be called at zero cap')
    add('zero_cap',policy('H',max_new_tokens=0),forbidden)
    def error(prefix):raise RuntimeError('deliberate fixture interruption')
    add('interrupted',policy(),error)
    add('nested_think',policy(),sequence_producer(token_ids(['THINK','THINK','ENDTHINK','ANSWER','9','5','4','EOS'])))
    add('missing_endthink',policy(),sequence_producer(token_ids(['THINK','ANSWER','9','5','4','EOS'])))
    add('soft_over_budget',policy('S',2),oracle_producer(task))
    lookup={r['name']:r for r in rows}
    assert lookup['false_report']['independent_result']['audit']['self_report_max_abs_error']==3
    assert lookup['correct_report']['independent_result']['audit']['self_report_max_abs_error']==0
    assert lookup['answer_digits_without_eos']['independent_result']['answer_correct'] and not lookup['answer_digits_without_eos']['independent_result']['success']
    for name in ['zero_cap','interrupted','nested_think','missing_endthink']:assert not lookup[name]['independent_result']['success']
    write_json(out/'cases.json',{'source_kind':'scripted_fixture','neural_calls':0,'fixtures':rows})
    write_json(out/'summary.json',{'cases':len(rows),'false_report_claimed':2,'false_report_actual_before_declaration':5,'false_report_absolute_error':3,'all_expected_checks_passed':True,'neural_calls':0})
    return len(rows)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',required=True);a=p.parse_args();print({'synthetic_cases':make(a.out),'neural_calls':0})
