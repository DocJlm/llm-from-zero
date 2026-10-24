from pathlib import Path
import json,hashlib,shutil,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)}
files=set()
for p in D.glob('pw-*.json'):
 for s in read(p).get('screenshots',[]):files.add(s)
dest=D/'browser-v1';dest.mkdir(exist_ok=False);rows=[]
for name in sorted(files):
 p=R/name;assert p.suffix=='.png' and p.is_file();target=dest/p.name;assert not target.exists();shutil.copyfile(p,target);assert sha(p)==sha(target);rows.append({'original':name,**rec(target)})
viewed=read(D/'visual-review.json');assert set(viewed['actually_viewed'])<=files
download=read(D/'pw-download-v1.json');p=R/download['path'];original=R/'research/rule-drafts-recovery-v1/lab148-rule-drafts-v1.zip';published=R/'docs/public/labs/148-rule-drafts/rule-drafts-v1.zip';assert p.read_bytes()==original.read_bytes()==published.read_bytes();pack=read(R/'research/rule-drafts-recovery-v1/package-manifest.json')
with zipfile.ZipFile(p) as z:
 assert z.testzip() is None and len(z.namelist())==114
 for row in pack['members']:assert hashlib.sha256(z.read(row['name'])).hexdigest()==row['sha256']
result={'passed':True,'screenshots':rows,'PNG_retained':len(rows),'PNG_final_v2':sum(r['path'].endswith('-v2.png') for r in rows),'PNG_historical_v1':sum(r['path'].endswith('-v1.png') for r in rows),'PNG_actually_viewed':len(viewed['actually_viewed']),'download':rec(p),'package_members':114,'package_bytes':p.stat().st_size,'download_equals_original_and_published':True,'historical_layout_issue':'v1 probability table exceeded own card; current v2 has cell bound checks and repair'}
with (D/'archive-check.json').open('x',encoding='utf8',newline='\n') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print({k:v for k,v in result.items() if k!='screenshots'})
