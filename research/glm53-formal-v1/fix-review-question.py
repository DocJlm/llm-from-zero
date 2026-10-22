from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
old='为什么两次任务成功2次，还可以报告2/6或2/3？'
new='三题各尝试两次，只有前两题各成功一次，为什么会得到2/6或2/3？'
rows=[]
for name in ['docs/zh-cn/models/glm53.md','research/glm53-primary-v1/model-candidate.md']:
 p=R/name;b=p.read_bytes();backup=D/'before-question-fix'/name;backup.parent.mkdir(parents=True,exist_ok=True);backup.write_bytes(b)
 s=b.decode();assert s.count(old)==1;s=s.replace(old,new);p.write_bytes(s.encode())
 rows.append({'path':name,'before_sha256':hashlib.sha256(b).hexdigest(),'after_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'only_question_sentence_changed':True})
(D/'question-clarification.json').write_bytes((json.dumps({'old':old,'new':new,'files':rows},ensure_ascii=False,indent=2)+'\n').encode())
print('Clarified the exact three-task/two-attempt outcome in formal page and working candidate')
