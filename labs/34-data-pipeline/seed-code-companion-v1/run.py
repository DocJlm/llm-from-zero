"""Execute deterministic authored controls. No network, training or external packages."""
import argparse,hashlib,json,platform
from pathlib import Path
from data import build
from scoring import score,style_score,choose
from mechanisms import run as mechanisms
ROOT=Path(__file__).resolve().parent
SOURCE_FILES=['data.py','scoring.py','mechanisms.py','run.py','verify_saved.py','test_cases.py','fixtures.json','README.md','SOURCES.md','LICENSE.md','EXPERIMENT_DESIGN.md']
def dump(obj):return (json.dumps(obj,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode('utf8')
def lines(rows):return ''.join(json.dumps(r,ensure_ascii=False,sort_keys=True)+'\n' for r in rows).encode('utf8')
def summarize(rows,kept):
    correct=[r for r in rows if r['score']['all_points']]
    wrong=[r for r in rows if not r['score']['all_points']]
    retained=[r for r in rows if r['id'] in kept]
    good_kept=sum(r['score']['all_points'] for r in retained)
    groups={r['group'] for r in rows};covered={r['group'] for r in retained if r['score']['all_points']}
    return {'total':len(rows),'known_correct':len(correct),'known_wrong':len(wrong),'retained':len(retained),'retained_correct':good_kept,'retained_wrong':len(retained)-good_kept,'dropped_correct':len(correct)-good_kept,'false_keep_rate':(len(retained)-good_kept)/len(wrong) if wrong else None,'false_drop_rate':(len(correct)-good_kept)/len(correct) if correct else None,'correct_fraction_retained':good_kept/len(retained) if retained else None,'groups_total':len(groups),'groups_with_correct_retained':len(covered),'unprocessed':0}
def execute():
    inputs,targets,groups=build();refs={x['id']:x for x in targets};rows=[]
    for item in inputs:
        result=score(item['code'],refs[item['id']]['expected_values'])
        assert result['all_points']==refs[item['id']]['authored_correct']
        rows.append({**item,'style_score':style_score(item['code']),'score':result})
    kept=choose(rows)
    for row in rows:row['retained_by']={name:row['id'] in ids for name,ids in kept.items()}
    reports={name:{'all':summarize(rows,ids),'splits':{s:summarize([r for r in rows if r['split']==s],ids) for s in ['train','validation','test']},'styles':{s:summarize([r for r in rows if r['style']==s],ids) for s in ['compact','documented','renamed','parenthesized']}} for name,ids in kept.items()}
    report={'schema':'seed-code-companion-report-v1','python':platform.python_version(),'inputs':704,'semantic_groups':88,'syntax_and_contract_valid':sum(r['score']['valid_contract'] for r in rows),'independent_truth_agreement':True,'source_sha256':{n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in SOURCE_FILES},'policy':'style_ge7 fixed before execution; contract_oracle sees independent targets; matched_hash_sample matches style retained count within each split','split_meaning':'constant extrapolation: train b=-10..4 even, validation b=6, test b=8/10; all slopes shared','teacher_model_calls':0,'neural_training_runs':0,'hardware_speed_measurements':0,'strategies':reports}
    files={'inputs.jsonl':lines(inputs),'targets.jsonl':lines(targets),'groups.json':dump(groups),'details.jsonl':lines(rows),'report.json':dump(report),'mechanisms.json':dump(mechanisms(json.loads((ROOT/'fixtures.json').read_text('utf8'))))}
    return files,report
def main():
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path);args=p.parse_args()
    if args.out is not None and args.out.exists():raise FileExistsError('output already exists; choose a new directory')
    files,report=execute()
    if args.out is not None:
        args.out.mkdir(parents=True,exist_ok=False)
        for name,raw in files.items():(args.out/name).write_bytes(raw)
        manifest={n:{'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b)} for n,b in files.items()}
        (args.out/'manifest.json').write_bytes(dump(manifest))
    print(json.dumps({'status':'passed','inputs':report['inputs'],'strategies':{n:r['all'] for n,r in report['strategies'].items()},'output':str(args.out) if args.out else None},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
