from pathlib import Path
import hashlib,json,subprocess,time
ROOT=Path(__file__).resolve().parents[1]
LAB=ROOT/'labs/121-small-lm-project'
OUT=ROOT/'research/small-lm-project-public-intake-v1'
PY=ROOT/'.venv-dense/Scripts/python.exe'
study=json.loads((OUT/'study-material.json').read_bytes())
assert study['effect_comparison_enabled'] is False and study['arms_identical_token_streams'] is True
prepared=ROOT/study['prepared_cache_directory']
target=ROOT/'.references/research-methods/must-not-run-degenerate-study-v1'
assert not target.exists()
argv=[str(PY),'-X','utf8',str(LAB/'train_distributed_v1.py'),'--profile','single_gpu_research','--purpose','research',
      '--study-material',str(OUT/'study-material.json'),'--prepared',str(prepared),
      '--expected-manifest-sha256',study['prepared_manifest_sha256'],'--output',str(target)]
started=time.perf_counter()
with (OUT/'research-refusal.stdout').open('xb') as out,(OUT/'research-refusal.stderr').open('xb') as err:
    r=subprocess.run(argv,cwd=ROOT,stdout=out,stderr=err)
stderr=(OUT/'research-refusal.stderr').read_text(encoding='utf-8')
assert r.returncode!=0 and 'deduplication comparison is degenerate; do not run effect study' in stderr
assert not target.exists()
code="""from pathlib import Path
import json,sys
sys.path.insert(0,sys.argv[1])
from train_distributed_v1 import verify_distinct_training_streams
try:
    verify_distinct_training_streams(Path(sys.argv[2]))
except ValueError as e:
    print(json.dumps({'actual_stream_check_rejected':True,'error':str(e)}))
else:
    raise AssertionError('identical real streams were accepted')
"""
live=subprocess.run([str(PY),'-X','utf8','-c',code,str(LAB),str(prepared)],cwd=ROOT,capture_output=True)
with (OUT/'actual-stream-refusal.stdout').open('xb') as f:f.write(live.stdout)
with (OUT/'actual-stream-refusal.stderr').open('xb') as f:f.write(live.stderr)
assert live.returncode==0 and json.loads(live.stdout)['actual_stream_check_rejected']
report={'passed':True,'argv':argv,'expected_refusal_exit_code':r.returncode,
        'process_seconds':time.perf_counter()-started,'output_not_created':True,
        'actual_stream_equality_gate_rejected':True,'model_optimized':False,'CUDA_initialized':False,
        'source_sha256':hashlib.sha256((LAB/'train_distributed_v1.py').read_bytes()).hexdigest(),
        'study_material_sha256':hashlib.sha256((OUT/'study-material.json').read_bytes()).hexdigest()}
with (OUT/'research-stop-check.json').open('x',encoding='utf-8') as f:json.dump(report,f,indent=2);f.write('\n')
print(json.dumps(report),flush=True)
