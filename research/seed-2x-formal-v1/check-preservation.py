from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
counts={}
for label,rel in [('Lab159','research/belief-query-data-v1/lab-source-lock.json'),('Lab158','research/two-counter-run-v1/lab-source-lock.json'),('Lab157','research/warehouse-route-queue-v1/lab-source-lock.json')]:
    obj=json.loads((R/rel).read_bytes())
    for row in obj['files']:assert hashlib.sha256((R/row['path']).read_bytes()).hexdigest()==row['sha256'],row['path']
    counts[label]=len(obj['files'])
tracked=subprocess.check_output(['git','ls-files','-z','labs/124-research-reporting'],cwd=R).decode('utf8').split('\0')
for rel in filter(None,tracked):assert (R/rel).read_bytes()==subprocess.check_output(['git','show','HEAD:'+rel],cwd=R),rel
counts['existing_Lab124_files']=len(list(filter(None,tracked)))
for rel in ['research/manifests/seed-2x-primary-v1.json','research/manifests/seed-21-primary-v1.json']:
    obj=json.loads((R/rel).read_bytes());rows=obj['primary_sources']+obj['derived_files']
    for row in rows:assert hashlib.sha256((R/row['path']).read_bytes()).hexdigest()==row['sha256'],row['path']
    counts[rel]=len(rows)
assert not subprocess.check_output(['git','ls-files','.references'],cwd=R).strip()
(D/'preservation-check.json').write_text(json.dumps({'passed':True,'counts':counts},ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
print(json.dumps(counts,ensure_ascii=False))
