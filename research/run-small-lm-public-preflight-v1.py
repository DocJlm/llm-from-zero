from pathlib import Path
import hashlib,json,subprocess,time
ROOT=Path(__file__).resolve().parents[1]
LAB=ROOT/'labs/121-small-lm-project'
OUT=ROOT/'research/small-lm-project-public-intake-v1'
OUT.mkdir(exist_ok=False)
sources=[{'path':p.relative_to(ROOT).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size}
         for p in [LAB/'public_data_v1.py',LAB/'test_public_data_v1.py',LAB/'prepare_v1.py',LAB/'verify_prepared_v1.py',LAB/'source-lock-v1.json']]
(OUT/'preflight-inputs.json').write_text(json.dumps(sources,indent=2)+'\n',encoding='utf-8')
started=time.perf_counter()
args=['python','-X','utf8','-m','unittest','test_public_data_v1.py']
with (OUT/'preflight.stdout').open('xb') as out,(OUT/'preflight.stderr').open('xb') as err:
    result=subprocess.run(args,cwd=LAB,stdout=out,stderr=err)
report={'argv':args,'cwd':str(LAB),'exit_code':result.returncode,'process_seconds':time.perf_counter()-started,
        'scope':'seven test methods on original local format fixtures and loopback HTTP; no public file download or semantic reading'}
(OUT/'preflight.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print(json.dumps(report))
raise SystemExit(result.returncode)
