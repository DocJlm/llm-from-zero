from pathlib import Path
import hashlib,json,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;A=R/'docs/public/labs/142-music-hierarchy'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assets=read(D/'published-assets.json')
for x in assets:
 assert sha(R/x['path'])==x['sha256']
 if x['original']!='generated checksums':assert (R/x['path']).read_bytes()==(R/x['original']).read_bytes()
checksums=(A/'SHA256SUMS.txt').read_text().splitlines();assert len(checksums)==len(assets)-1==58
for line in checksums:
 h,name=line.split('  ');assert sha(A/name)==h
package=read(R/'research/music-hierarchy-lab-v1/package.json');assert sha(A/'music-hierarchy-v1.zip')==package['sha256']
with zipfile.ZipFile(A/'music-hierarchy-v1.zip') as z:assert len(z.namelist())==52
for x in read(R/'research/music-hierarchy-lab-v1/lab-file-index.json'):assert sha(R/x['path'])==x['sha256']
old=[]
for x in read(R/'research/music-hierarchy-lab-acceptance-v1.json')['old_cache']:
 files=read(R/'research'/x['batch']/'cache-file-index.json')
 for f in files:assert sha(R/f['path'])==f['sha256']
 old.append({'batch':x['batch'],'files_unchanged':len(files)})
assert sum(x['files_unchanged'] for x in old)==1056
result={'passed':True,'assets':len(assets),'checksums':58,'package_members':52,'package_sha256':package['sha256'],'Lab142_files_unchanged':52,'old_cache':old,'new_neural_runs':0,'new_audio_generation':0}
(D/'asset-check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps({k:v for k,v in result.items() if k!='old_cache'}))
