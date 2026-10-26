"""Re-score copies; never let the upstream preprocessor overwrite raw snapshots."""
from pathlib import Path
import collections,contextlib,csv,hashlib,importlib.util,io,json,shutil
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
C=R/'.references/cola-code-v1/reference-output';W=R/'.references/cola-code-v1/reference-scoring-work'
W.mkdir(exist_ok=False);out=D/'reference-rescore-v1.json';assert not out.exists()
source=R/'.references/cola-code-v1/repo/scripts/acc_calc.py'
spec=importlib.util.spec_from_file_location('cola_saved_output_scorer',source);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
saved={x['task']:float(x['default']) for x in csv.DictReader((R/'.references/cola-code-v1/repo/eval_output/accuracy_summary.csv').read_text().splitlines())}
rows=[];derived=[];log=io.StringIO()
for path in sorted(C.glob('*.jsonl')):
    raw=path.read_bytes();before=hashlib.sha256(raw).hexdigest();task=path.stem
    data=[];invalid=0
    for line in raw.decode('utf-8').splitlines():
        if not line.strip():continue
        try:data.append(json.loads(line))
        except json.JSONDecodeError:invalid+=1
    ids=[x.get('id') for x in data if x.get('id') is not None]
    counts=collections.Counter(ids)
    profile={'parsed_records':len(data),'invalid_JSON_lines':invalid,
        'missing_id':sum(x.get('id') is None for x in data),
        'duplicate_id_occurrences':sum(n-1 for n in counts.values()),
        'missing_generate':sum('generate' not in x for x in data),
        'empty_generate':sum(not str(x.get('generate','')).strip() for x in data),
        'missing_gold':sum('ground_truth' not in x and 'answer' not in x for x in data),
        'empty_gold':sum(not str(x.get('ground_truth',x.get('answer',''))).strip() for x in data),
        'rows_with_choices':sum(bool(x.get('choices')) for x in data)}
    target=W/path.name;shutil.copyfile(path,target)
    with contextlib.redirect_stdout(log):stats,rem,id_correct,id_rem=m.process_single_file(str(target),1.,write_detail_files=False)
    assert hashlib.sha256(path.read_bytes()).hexdigest()==before
    assert stats['total']==len(data) and stats['correct']+stats['wrong']==len(data)
    rows.append({'task':task,'source_sha256':before,'profile':profile,'current_public_scorer':stats,
                 'published_CSV_accuracy':saved[task],
                 'difference_pp':stats['accuracy']-saved[task],
                 'scope':'Re-score saved outputs; no model rerun and no row-by-row manual reading'})
    b=target.read_bytes();derived.append({'path':target.relative_to(R).as_posix(),'bytes':len(b),
        'sha256':hashlib.sha256(b).hexdigest(),'kind':'processed_copy_of_saved_output',
        'reading_status':'machine_processed_not_manually_read_row_by_row'})
payload={'status':'passed','repository_commit':'7d1daeea1455a6cb9e23ddd4f06b8a2e59e63a8c',
    'rows':rows,'total_saved_records':sum(x['profile']['parsed_records'] for x in rows),
    'rescored_macro_accuracy':sum(x['current_public_scorer']['accuracy'] for x in rows)/len(rows),
    'published_CSV_macro_accuracy':saved['tasks_average'],'derived_files':derived,
    'scorer_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'new_model_calls':0,
    'raw_sources_unchanged':True}
out.write_text(json.dumps(payload,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
(D/'reference-rescore-raw.log').write_text(log.getvalue(),encoding='utf-8',newline='\n')
print(json.dumps({k:payload[k] for k in ['status','total_saved_records','rescored_macro_accuracy','published_CSV_macro_accuracy','new_model_calls']},ensure_ascii=False))
for x in rows:print(x['task'],x['profile']['parsed_records'],x['current_public_scorer']['correct'],x['current_public_scorer']['accuracy'],x['published_CSV_accuracy'])
