from pathlib import Path
import hashlib,json,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[1];LAB=ROOT/'labs/121-small-lm-project'
OUT=LAB/'results/data-stage-v2';OUT.mkdir(parents=True,exist_ok=False)
def sha(b):return hashlib.sha256(b).hexdigest()
paths=sorted(p for p in LAB.rglob('*') if p.is_file() and 'results' not in p.relative_to(LAB).parts and '__pycache__' not in p.parts)
sources=[{'path':p.relative_to(ROOT).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())} for p in paths]
(OUT/'before-execution-sources.json').write_text(json.dumps(sources,indent=2)+'\n',encoding='utf-8')
records=[]
def run(name,args,expected,cwd=ROOT):
    start=time.perf_counter()
    with (OUT/(name+'.stdout')).open('xb') as stdout,(OUT/(name+'.stderr')).open('xb') as stderr:
        result=subprocess.run(args,cwd=cwd,stdout=stdout,stderr=stderr,timeout=60)
    records.append({'name':name,'argv':args,'cwd':str(cwd),'exit_code':result.returncode,'expected_exit_code':expected,'seconds_not_model_performance':time.perf_counter()-start})
    (OUT/'commands.json').write_text(json.dumps(records,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    assert result.returncode==expected,records[-1];print(json.dumps({'phase':name,'exit_code':result.returncode}),flush=True)
run('tests',[sys.executable,'-X','utf8','-m','unittest','test_prepare_v1.py'],0,LAB)
index=LAB/'data/author-v1/records.jsonl';prepared=OUT/'prepared'
argv=[sys.executable,'-X','utf8',str(LAB/'prepare_v1.py'),'--index',str(index),'--output',str(prepared)]
run('prepare',argv,0)
before={p.name:sha(p.read_bytes()) for p in prepared.iterdir()}
run('independent-audit',[sys.executable,'-I','-X','utf8',str(LAB/'verify_prepared_v1.py'),'--index',str(index),'--prepared',str(prepared),'--output',str(OUT/'independent-audit.json')],0,OUT)
run('existing-refusal',argv,1)
assert before=={p.name:sha(p.read_bytes()) for p in prepared.iterdir()}
assert all(sha((ROOT/r['path']).read_bytes())==r['sha256'] for r in sources)
report={'passed':True,'scope':'author fixture data stage only; ten standard-library checks, one preparation, one independent reconstruction, one existing-directory refusal',
        'tests':10,'commands':records,'statistics':json.loads((prepared/'report.json').read_bytes())['statistics'],
        'prepared_files':len(before),'original_output_unchanged':True,'sources_unchanged':True,
        'model_executed':False,'GPU_used':False,'scientific_results_observed':False,
        'pending':['public data importer','model/training/evaluation','checkpoint resume audit','GPU/DDP design implementation','course and formal site acceptance']}
(OUT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'passed':True,'tests':10,'prepared_files':len(before),'statistics':report['statistics'],'model_executed':False},ensure_ascii=False))
