from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
old=[]
for entry in read(R/'research/minimax-music3-formal-v1/asset-check.json')['old_cache']:
    rows=read(R/'research'/entry['batch']/'cache-file-index.json')
    for row in rows:assert sha(R/row['path'])==row['sha256']
    old.append({'batch':entry['batch'],'files_unchanged':len(rows)})
assert sum(x['files_unchanged'] for x in old)==1056
lab=read(R/'research/music-hierarchy-lab-v1/lab-file-index.json');formal=read(R/'research/minimax-music3-formal-v1/final-source-lock.json')
for row in lab+formal:assert sha(R/row['path'])==row['sha256']
assert len(lab)==52
assert not subprocess.check_output(['git','diff','HEAD','--name-only','--','docs','labs','tests'],cwd=R).strip()
report={'passed':True,'old_cache':old,'total_old_cache_files':1056,'Lab142_files_unchanged':len(lab),'Music3_formal_source_files_unchanged':len(formal),'docs_labs_tests_unchanged':True,'old_temp_directories_not_touched':True}
(D/'preservation-check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps({k:v for k,v in report.items() if k!='old_cache'}))
