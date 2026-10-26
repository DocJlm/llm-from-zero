from pathlib import Path
import hashlib,json,subprocess,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/113-unified-multimodal/seed-vision-v1'
report=L/'reference-run/results.json';before=hashlib.sha256(report.read_bytes()).hexdigest()
retry=subprocess.run([sys.executable,'-B','-X','utf8',str(L/'run.py'),'--out',str(L/'reference-run')],capture_output=True,text=True,encoding='utf-8')
assert retry.returncode!=0 and hashlib.sha256(report.read_bytes()).hexdigest()==before
bad=D/'bad-rehashed-result-v2';bad.mkdir()
r=json.loads(report.read_bytes());r['budgets'][0]['result']['maximumFrames']+=1
raw=(json.dumps(r,ensure_ascii=False,indent=2)+'\n').encode('utf-8');(bad/'results.json').write_bytes(raw)
m=json.loads((L/'reference-run/manifest.json').read_bytes());m['report_sha256']=hashlib.sha256(raw).hexdigest()
(bad/'manifest.json').write_text(json.dumps(m,indent=2)+'\n',encoding='utf-8')
reject=subprocess.run([sys.executable,'-B','-X','utf8',str(L/'verify_saved.py'),str(bad)],capture_output=True,text=True,encoding='utf-8')
assert reject.returncode!=0 and 'budget ' in reject.stderr
out={'passed':True,'existing_directory_rejected_without_overwrite':True,'rehashed_semantic_error_rejected':True,
 'retry':{'exit_code':retry.returncode,'stderr':retry.stderr},'wrong_arithmetic':{'exit_code':reject.returncode,'stderr':reject.stderr},
 'model_calls':0,'training_updates':0,'reference_sha256':before}
with (D/'companion-controls.json').open('x',encoding='utf-8',newline='\n') as f:json.dump(out,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'passed':True,'negative_controls':2,'reference_unchanged':True}))
