from pathlib import Path
import subprocess,json,hashlib,sys,time
ROOT=Path(__file__).resolve().parents[1];lab=ROOT/'labs/115-research-question';out=lab/'results/reference-v1';out.mkdir(parents=True,exist_ok=False)
commands=[('tests',[sys.executable,'-X','utf8','-m','unittest','discover','-s',str(lab),'-p','test_summary_v1.py','-v'],0),('summary',[sys.executable,'-X','utf8',str(lab/'summarize_v1.py'),'--input',str(lab/'author-cases-v1.json'),'--output',str(out/'summary')],0)]
records=[]
for name,args,expected in commands:
    start=time.perf_counter();r=subprocess.run(args,cwd=ROOT,capture_output=True)
    (out/(name+'.stdout')).write_bytes(r.stdout);(out/(name+'.stderr')).write_bytes(r.stderr)
    records.append({'name':name,'argv':args,'exit_code':r.returncode,'elapsed_seconds':time.perf_counter()-start});assert r.returncode==expected,r.stderr.decode('utf-8',errors='replace')
summary=json.loads((out/'summary/report.json').read_text(encoding='utf-8'))
assert summary['question_weighted_difference']=='3/8' and summary['equal_parent_difference']=='1/3'
before={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (out/'summary').iterdir()}
r=subprocess.run(commands[1][1],cwd=ROOT,capture_output=True);(out/'existing-output.stdout').write_bytes(r.stdout);(out/'existing-output.stderr').write_bytes(r.stderr)
assert r.returncode!=0 and before=={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (out/'summary').iterdir()}
records.append({'name':'existing_output_refused','argv':commands[1][1],'exit_code':r.returncode,'expected_failure':True,'prior_bytes_unchanged':True})
sources=[]
for name in ['author-cases-v1.json','study-question-v1.json','summarize_v1.py','test_summary_v1.py']:
    b=(lab/name).read_bytes();(out/name).write_bytes(b);sources.append({'path':(lab/name).relative_to(ROOT).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()})
report={'passed':True,'scope':'8 tests, one original author-table summary, existing-output refusal; no model or population inference','python':sys.version,'commands':records,'sources':sources,'summary':summary,'model_execution':False}
(out/'validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(json.dumps({'passed':True,'tests':8,'commands':len(records),'question_difference':summary['question_weighted_difference'],'parent_difference':summary['equal_parent_difference'],'model_execution':False}))
