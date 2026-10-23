from pathlib import Path
import hashlib,json,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;A=R/'docs/public/labs/143-reference-voice'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assets=read(D/'published-assets.json');assert len(assets)==64
for a in assets:
 p=R/a['path'];assert sha(p)==a['sha256'] and p.stat().st_size==a['bytes']
 if a['original']!='generated checksums':assert p.read_bytes()==(R/a['original']).read_bytes()
lines=(A/'SHA256SUMS.txt').read_text(encoding='utf8').splitlines();assert len(lines)==63
for line in lines:h,name=line.split('  ');assert sha(A/name)==h
package=read(R/'research/reference-voice-lab-v1/package.json');assert sha(A/'reference-voice-v1.zip')==package['sha256']
with zipfile.ZipFile(A/'reference-voice-v1.zip') as z:
 assert len(z.namelist())==57
 for name in z.namelist():assert z.read(name)==(R/'labs'/name).read_bytes()
lab=read(R/'research/reference-voice-lab-v1/lab-file-index.json');assert len(lab)==57
for x in lab:assert sha(R/x['path'])==x['sha256']
old=[]
for entry in read(R/'research/reference-voice-lab-v1/preservation-check.json')['old_cache']+[{'batch':'reference-voice-lab-v1'}]:
 rows=read(R/'research'/entry['batch']/'cache-file-index.json')
 for x in rows:assert sha(R/x['path'])==x['sha256']
 old.append({'batch':entry['batch'],'files_unchanged':len(rows)})
assert sum(x['files_unchanged'] for x in old)==1144
report={'passed':True,'assets':64,'checksums':63,'package_members':57,'package_sha256':package['sha256'],'Lab143_files_unchanged':57,'old_cache':old,'new_neural_runs':0,'new_audio_generation':0};(D/'asset-check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print({k:v for k,v in report.items() if k!='old_cache'})
