from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def write(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
for label in ['design-review-v2','candidates-v2']:assert read(D/(label+'.status.json'))['exit_code']==0
c=read(D/'candidate-check-v2.json');assert c['passed'] and c['strict_display_formulas']==9
for row in c['files']:assert rec(R/row['path'])['sha256']==row['sha256']
review=read(D/'design-review-v2.json');assert review['passed'] and review['changed_source_sha256']==rec(D/'experiment-design.md')['sha256']
lock=[rec(R/row['path']) for row in read(D/'final-draft-source-lock.json')]+[rec(D/'design-review-v2.json')];assert len(lock)==11;write(D/'final-draft-source-lock.json',lock)
p=R/'research/manifests/hunyuan-hy4-primary-v1.json';v=read(p);v['source_lock']=lock;v['design_revision']=2;v['design_review']=rec(D/'design-review-v2.json');write(p,v)
p=R/'research/hunyuan-hy4-primary-acceptance-v1.json';v=read(p);del v['evidence']['candidate-check-v1'];v['evidence']['candidate-check-v2']=rec(D/'candidate-check-v2.json');v['evidence']['design-review-v2']=rec(D/'design-review-v2.json');v['design_revision']=2;v['original_draft_and_validation_preserved']='hunyuan-hy4-primary-v1/before-final-review';write(p,v)
p=R/'research/reading/hunyuan-hy4-primary-v1.md'
with p.open('a',encoding='utf8',newline='\n') as f:f.write('\n## 设计最终复核v2\n\n发现v1设计中P4永远缺失，可能按编号猜NA；v2改为每册从六个包裹编号抽四个已定义，各编号在15种集合中存在10种/缺失5种，实际生成后还须检查各划分覆盖。原设计、原检查和原验收/清单已存before-final-review。主四组固定索引KL系数0.1，再单列0消融，避免未训练索引器与已训练索引器混口径。v2重新通过8节结构/九公式/15本地链接检查；仍是设计审查，没有生成新数据或模型运行。当前11文件候选锁包含这次修订记录。\n')
result={'passed':True,'design_revision':2,'source_lock_count':len(lock),'current_candidate_check':'candidate-check-v2.json','prior_design_and_claim_records_preserved':True,'formal_content':330,'Goal':'active'}
with (D/'final-review-status.json').open('x',encoding='utf8',newline='\n') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print(result)
