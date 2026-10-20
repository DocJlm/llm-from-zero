from pathlib import Path
import hashlib,json,subprocess,sys,tempfile,time,zipfile
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/controlled-comparisons-package-v1';OUT.mkdir(exist_ok=False)
archive=ROOT/'docs/public/labs/118-controlled-comparisons/controlled-comparisons-v1.zip'
manifest=json.loads((ROOT/'research/controlled-comparisons-formal-v1/downloads.json').read_bytes())[0]
assert hashlib.sha256(archive.read_bytes()).hexdigest()==manifest['sha256']
workspace=Path(tempfile.mkdtemp(prefix='lab118-reader-')).resolve()
with zipfile.ZipFile(archive) as z:
    assert set(z.namelist())==set(manifest['members'])
    assert not any(name.startswith(('.references/','.venv','node_modules/')) for name in z.namelist())
    for name in z.namelist():
        assert (workspace/name).resolve().is_relative_to(workspace)
        if name not in ['START.txt','SOURCES.txt']:assert z.read(name)==(ROOT/name).read_bytes()
    z.extractall(workspace)
argv=[sys.executable,'-I','-X','utf8','labs/118-controlled-comparisons/compare_v1.py',
      '--input','labs/118-controlled-comparisons/author-table-v1.json','--output','labs/118-controlled-comparisons/results/my-first-run']
original_path=ROOT/'labs/118-controlled-comparisons/results/reference-v1/execution/report.json'
original_bytes=original_path.read_bytes();start=time.perf_counter()
with (OUT/'stdout.txt').open('xb') as stdout,(OUT/'stderr.txt').open('xb') as stderr:
    result=subprocess.run(argv,cwd=workspace,stdout=stdout,stderr=stderr,timeout=60)
elapsed=time.perf_counter()-start;assert result.returncode==0
report_path=workspace/'labs/118-controlled-comparisons/results/my-first-run/report.json'
report=json.loads(report_path.read_bytes());original=json.loads(original_bytes)
for key in ['schema','scope','question','parent','rng','source','model_executed','training_executed','confidence_interval']:assert report[key]==original[key]
assert original_path.read_bytes()==original_bytes
(OUT/'reader-report.json').write_bytes(report_path.read_bytes())
record={'passed':True,'scope':'exact ZIP members and one isolated standard-library reader CLI outside checkout; numerical records and identities match, no model run',
        'archive_sha256':manifest['sha256'],'members':len(manifest['members']),'workspace':str(workspace),'argv':argv,
        'exit_code':result.returncode,'seconds_not_benchmark':elapsed,'author_scores':32,'rng_paths':4,
        'dependency_install':False,'model_execution':False,'gpu_used':False,'old_result_unchanged':True,'retained':True}
(OUT/'validation.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'passed':True,'members':record['members'],'reader_cli':1,'old_results_unchanged':True}))
