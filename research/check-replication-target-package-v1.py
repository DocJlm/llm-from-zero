from pathlib import Path
import hashlib,json,math,shutil,subprocess,tempfile,time,zipfile
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/replication-target-package-v1';OUT.mkdir(exist_ok=False)
archive=ROOT/'docs/public/labs/117-replication-target/replication-target-v1.zip'
manifest=json.loads((ROOT/'research/replication-target-formal-v1/downloads.json').read_text(encoding='utf-8'))[0]
assert hashlib.sha256(archive.read_bytes()).hexdigest()==manifest['sha256']
workspace=Path(tempfile.mkdtemp(prefix='lab117-reader-')).resolve()
with zipfile.ZipFile(archive) as z:
    assert set(z.namelist())==set(manifest['members'])|{'START.txt'}
    assert not any(name.startswith(('.references/','.venv','node_modules/')) for name in z.namelist())
    for name in z.namelist():
        assert (workspace/name).resolve().is_relative_to(workspace)
        if name in manifest['members']:assert z.read(name)==(ROOT/name).read_bytes()
    z.extractall(workspace)
source=ROOT/'.references/lab117-reader-validation-v1'
destination=workspace/'.references/lab117-reader-v1';destination.mkdir(parents=True)
source_records=json.loads((source/'sources.json').read_text(encoding='utf-8'))
for item in source_records:
    b=(source/item['file']).read_bytes();assert hashlib.sha256(b).hexdigest()==item['sha256']
    shutil.copyfile(source/item['file'],destination/item['file'])
python=ROOT/'.venv-dense/Scripts/python.exe'
argv=[str(python),'-E','-s','-X','utf8','labs/117-replication-target/replicate_v1.py','--layers','.references/lab117-reader-v1/layers.py','--output','labs/117-replication-target/results/my-first-run']
start=time.perf_counter()
with (OUT/'stdout.txt').open('xb') as stdout,(OUT/'stderr.txt').open('xb') as stderr:
    process=subprocess.run(argv,cwd=workspace,stdout=stdout,stderr=stderr,timeout=90)
elapsed=time.perf_counter()-start
assert process.returncode==0
result_path=workspace/'labs/117-replication-target/results/my-first-run/report.json'
result=json.loads(result_path.read_text(encoding='utf-8'))
original=json.loads((ROOT/'labs/117-replication-target/results/reference-v1/execution/report.json').read_text(encoding='utf-8'))
assert result['passed'] and not result['paper_training_reproduced'] and len(result['cases'])==9
for key in ['upstream','fixture','protocol','harness','oracle','installed_module','installed_comparison']:
    assert result['sources'][key]['sha256']==original['sources'][key]['sha256']
protocol=json.loads((ROOT/'labs/117-replication-target/protocol-v1.json').read_text(encoding='utf-8'))
def close_rows(actual,expected,tolerance):
    assert len(actual)==len(expected)
    for arow,erow in zip(actual,expected):
        assert len(arow)==len(erow)
        for a,e in zip(arow,erow):
            assert math.isfinite(a) and math.isfinite(e)
            assert abs(a-e)<=tolerance['atol']+tolerance['rtol']*abs(e)
for new,old in zip(result['cases'],original['cases']):
    for key in ['dtype','fan_in_fan_out','merge_weights','zero_b_control','requires_grad']:assert new[key]==old[key]
    assert len(new['states'])==5
    for now,previous in zip(new['states'],old['states']):
        for key in ['operation','mode_method_return','training','merged','stored_weight_shape','flags_passed','passed']:assert now[key]==previous[key]
        for key in ['output','logical_weight']:close_rows(now[key],previous[key],protocol['comparison'][new['dtype']])
    for now,previous in zip(new['sensitivity_controls'],old['sensitivity_controls']):
        assert now['reference_variant']==previous['reference_variant']
        assert now['comparison']['passed']==previous['comparison']['passed']
assert result['sources']['fixture']['path']!=original['sources']['fixture']['path']
(OUT/'reader-report.json').write_bytes(result_path.read_bytes())
record={'passed':True,'scope':'exact ZIP members and one real reader CLI outside checkout using already acquired source; path/time preserved, numeric observations compared under declared tolerances',
        'archive_sha256':manifest['sha256'],'members':len(manifest['members'])+1,'workspace':str(workspace),'argv':argv,
        'exit_code':process.returncode,'seconds_not_benchmark':elapsed,'upstream_cases':9,'states':45,'upstream_linear_executed_for_package':True,
        'new_source_download':False,'dependency_install':False,'language_model_training':False,'gpu_used':False,'retained':True}
(OUT/'validation.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'passed':True,'members':record['members'],'reader_cli':1,'cases':9,'states':45,'old_results_unchanged':True}))
