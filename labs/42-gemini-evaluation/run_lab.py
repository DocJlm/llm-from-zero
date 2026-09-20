"""Write one transparent record; refuses to overwrite an existing result."""
from pathlib import Path
from hashlib import sha256
import argparse
import json
import platform
from copy import deepcopy
from mechanisms import (latest_records,field_scores,choose_threshold,evaluate_routes,
                        summarize_attempts,pass_at_k,zero_success_upper,protocol_diff)
import fixtures

HERE = Path(__file__).resolve().parent


def build_report():
    selected = choose_threshold(fixtures.VALIDATION)
    latest = latest_records(fixtures.RECORDS,['A','B','C','D','missing'])
    # Last four records represent an explicit record-count budget, never a token budget.
    limited = latest_records(fixtures.RECORDS[-4:],['A','B','C','D'])
    task_bytes=json.dumps(fixtures.RECORDS,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode('utf-8')
    prompt='按指定课号找出最新修订，保留来源ID；缺少记录时返回空值。'
    old = dict(model='teaching-system',dataset_sha256=sha256(task_bytes).hexdigest(),
               prompt_sha256=sha256(prompt.encode('utf-8')).hexdigest(),tools=['screen','click'],
               harness='teaching-v1',attempts=3,sampling='fixed authored candidates',
               budget={'steps':500,'screen':'1080p'},aggregation='mean-single-attempt',
               scorer='partial-v1',date='2026-09-20')
    new = deepcopy(old)
    new.update(tools=['screen','click','batch'],aggregation='max-of-three')
    return dict(kind='original_constructed_data_computed_locally',
        disclaimer='No Gemini/API/weights/training or published benchmark reproduced.',
        python=platform.python_version(),
        inputs={p.name:sha256(p.read_bytes()).hexdigest() for p in
                [HERE/'fixtures.py',HERE/'mechanisms.py',HERE/'run_lab.py']},
        records=dict(full=latest,last_four_records=limited,full_count=len(fixtures.RECORDS),
                     retained_count=4),
        fields=dict(all_wrong=field_scores(dict(A=1,B=2,C=3,D=4),dict(A=9,B=9,C=9,D=9)),
                    extra_field=field_scores(dict(A=1,B=2),dict(A=1,B=2,C=3))),
        threshold_selection=selected,
        validation=evaluate_routes(fixtures.VALIDATION,selected['threshold']),
        test=evaluate_routes(fixtures.TEST,selected['threshold']),
        binary=summarize_attempts(fixtures.BINARY_ATTEMPTS),
        binary_pass_at_2=sum(pass_at_k(len(r),sum(r),2) for r in fixtures.BINARY_ATTEMPTS)/len(fixtures.BINARY_ATTEMPTS),
        partial=summarize_attempts(fixtures.PARTIAL_ATTEMPTS),
        zero_success=dict(assumption='IID Bernoulli, one-sided 95% confidence',
                          upper_n10=zero_success_upper(10),upper_n100=zero_success_upper(100)),
        protocol=dict(dataset=fixtures.RECORDS,prompt=prompt,
                      left=old,right=new,differences=protocol_diff(old,new)))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,default=HERE/'results/my-run.json')
    args=parser.parse_args()
    report=build_report()
    args.output.parent.mkdir(parents=True,exist_ok=True)
    with args.output.open('x',encoding='utf-8') as f:
        json.dump(report,f,ensure_ascii=False,indent=2,allow_nan=False)
        f.write('\n')
    print(f'Saved {args.output.resolve()}')
