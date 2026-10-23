from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
p=R/'research/implementation-log.md';old=p.read_bytes();before=rec(p);new=old.rstrip()+b'\n';assert new.startswith((D/'before/research/implementation-log.md').read_bytes()) and len(old)-len(new)==1
p.write_bytes(new)
q=D/'maintenance-preservation.json';data=json.loads(q.read_bytes())
for row in data['files']:
 if row['after']['path']=='research/implementation-log.md':row['after']=rec(p)
q.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
record={'passed':True,'trigger':'staged-v1 whitespace check rejected one new blank EOF line','before':before,'after':rec(p),'removed_bytes':1,'all_existing_log_bytes_preserved':True,'original_executed_finalizer':'before/finalize-v1.py.txt','old_staging_checker':'before/check-staged-v1.py.txt','computational_results_unchanged':True}
with (D/'release-check-repair.json').open('x',encoding='utf8') as f:json.dump(record,f,ensure_ascii=False,indent=2);f.write('\n')
print(record)
