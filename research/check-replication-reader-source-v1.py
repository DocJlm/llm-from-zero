from pathlib import Path
import hashlib,json,os,subprocess,sys
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/replication-target-reader-source-v1';OUT.mkdir(exist_ok=False)
target=ROOT/'.references/lab117-reader-validation-v1'
assert not target.exists()
env=os.environ.copy();env['HTTPS_PROXY']='http://127.0.0.1:7897'
argv=[sys.executable,'-X','utf8','labs/117-replication-target/fetch_source_v1.py','--output-dir',str(target)]
result=subprocess.run(argv,cwd=ROOT,env=env,capture_output=True)
(OUT/'stdout.txt').write_bytes(result.stdout);(OUT/'stderr.txt').write_bytes(result.stderr)
assert result.returncode==0,result.stderr.decode('utf-8',errors='replace')
records=json.loads((target/'sources.json').read_text(encoding='utf-8'))
for row in records:
    raw=(target/row['file']).read_bytes();assert hashlib.sha256(raw).hexdigest()==row['sha256']
    original=ROOT/'.references/adaptation-primary/microsoft/LoRA'/('loralib/layers.py' if row['file']=='layers.py' else 'LICENSE.md')
    assert raw==original.read_bytes()
report={'passed':True,'scope':'one real reader downloader invocation; code and license match existing upstream bytes; no downloaded-code execution in this step',
        'argv':argv,'exit_code':result.returncode,'transport':'explicit existing local HTTPS proxy for this check only','files':records,'upstream_snapshots_ignored':True}
(OUT/'validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'passed':True,'source_files':2,'source_identity_matches':True,'executed_downloaded_code':False}))
