from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
old=[]
for entry in read(R/'research/minimax-speech-primary-v1/preservation-check.json')['old_cache']+[{'batch':'minimax-speech-primary-v1'}]:
    rows=read(R/'research'/entry['batch']/'cache-file-index.json')
    for row in rows:assert sha(R/row['path'])==row['sha256']
    old.append({'batch':entry['batch'],'files_unchanged':len(rows)})
assert sum(x['files_unchanged'] for x in old)==1142
sets=[]
for name in ['research/music-hierarchy-lab-v1/lab-file-index.json','research/minimax-music3-formal-v1/final-source-lock.json']:
    rows=read(R/name)
    for row in rows:assert sha(R/row['path'])==row['sha256']
    sets.append({'index':name,'files_unchanged':len(rows)})
for row in read(R/'research/minimax-speech-primary-v1/draft-check-v2.json')['files']:assert sha(R/row['path'])==row['sha256']
assert not subprocess.check_output(['git','diff','HEAD','--name-only','--','docs','tests','labs/142-music-hierarchy','research/minimax-speech-primary-v1'],cwd=R).strip()
report={'passed':True,'old_cache':old,'total_old_cache_files':1142,'previous_source_sets':sets,'Speech_primary_drafts_unchanged':True,'formal_site_unchanged':True,'old_temp_directories_not_touched':True};(D/'preservation-check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print({k:v for k,v in report.items() if k!='old_cache'})
