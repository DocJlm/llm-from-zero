from pathlib import Path
import hashlib,json,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[1]
LAB=ROOT/'labs/121-small-lm-project'
OUT=ROOT/'research/small-lm-project-public-intake-v1'
source=LAB/'public_data_v1.py'
target=ROOT/'.references/research-methods/small-lm-public-data-v1'
assert not target.exists() and not (OUT/'acquire.json').exists()
args=[sys.executable,'-X','utf8',str(source),'acquire','--lock',str(LAB/'source-lock-v1.json'),'--output',str(target)]
started=time.perf_counter()
with (OUT/'acquire-inputs.json').open('x',encoding='utf-8') as f:
    json.dump({'argv':args,'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
               'lock_sha256':hashlib.sha256((LAB/'source-lock-v1.json').read_bytes()).hexdigest(),
               'upstream_directory_ignored':True,'expected_source_bytes':1943728838},f,indent=2);f.write('\n')
with (OUT/'acquire.stdout').open('x',encoding='utf-8') as stdout,(OUT/'acquire.stderr').open('xb') as stderr:
    process=subprocess.Popen(args,cwd=ROOT,stdout=subprocess.PIPE,stderr=stderr,text=True,encoding='utf-8')
    for line in process.stdout:
        stdout.write(line);stdout.flush();print(line.rstrip(),flush=True)
    code=process.wait()
report={'argv':args,'exit_code':code,'process_seconds':time.perf_counter()-started,'target':target.relative_to(ROOT).as_posix(),
        'source_unchanged':hashlib.sha256(source.read_bytes()).hexdigest()==json.loads((OUT/'acquire-inputs.json').read_bytes())['source_sha256'],
        'semantic_full_reading':False,'model_scored':False}
if code==0:
    receipt=(target/'acquisition.json').read_bytes()
    with (OUT/'acquisition-receipt.json').open('xb') as f:f.write(receipt)
with (OUT/'acquire.json').open('x',encoding='utf-8') as f:json.dump(report,f,indent=2);f.write('\n')
print(json.dumps(report),flush=True)
raise SystemExit(code)
