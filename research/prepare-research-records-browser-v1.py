from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'output/playwright/records1706-formal';OUT.mkdir(parents=True,exist_ok=False)
OLD=ROOT/'output/playwright/failure1705-formal'
def save(name,s):
    with (OUT/name).open('x',encoding='utf-8') as f:f.write(s)
def common(s):
    return s.replace('failure1705-formal','records1706-formal').replace('4194','4195').replace('learning-from-failed-experiments','linking-results-runs-and-resources').replace('实验没有达到预期，下一步查什么','让结果、运行和资源重新对应')
save('init.js',common((OLD/'init.js').read_text(encoding='utf-8')).replace('.fe-lab','.rr-lab').replace('dataset.failureMode','dataset.recordMode').replace('counts.math===27','counts.math===35'))
s=common((OLD/'reading.js').read_text(encoding='utf-8')).replace('怎样把对照、消融和随机性放进同一项研究','实验没有达到预期，下一步查什么').replace('designing-controlled-comparisons','learning-from-failed-experiments').replace('1704 forward link','1705 forward link')
save('reading.js',s)
s=common((OLD/'search.js').read_text(encoding='utf-8')).replace('zzq1705','zzq1706').replace('磁盘文件没变','独立保存的值本身').replace('#_2-3-','#_7-2-').replace('2.3 身份检查通过，也可能是检查对象漏了一部分','7.2 清单与文件一起改变，内部一致性仍可能通过')
save('search.js',s)
s=common((OLD/'navigation.js').read_text(encoding='utf-8')).replace('给没有达到预期的实验写证据笔记','交出一份能核对来源与资源的记录包').replace('/labs/failure-evidence','/labs/research-records').replace('课程中的存档查看器','课程中的记录查看器').replace('lab.code===1','lab.code===2')
save('navigation.js',s)
s=common((OLD/'downloads.js').read_text(encoding='utf-8'))
start=s.index('  const assets=');end=s.index(';\n',start)
assets=json.loads((ROOT/'research/research-records-formal-v1/downloads.json').read_bytes())
p=ROOT/'docs/public/labs/120-research-records/SHA256SUMS.txt';b=p.read_bytes()
assets.append({'site':'/labs/120-research-records/SHA256SUMS.txt','bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()})
s=s[:start]+'  const assets='+json.dumps(assets,ensure_ascii=False)+s[end:]
s=s.replace('给没有达到预期的实验写证据笔记','交出一份能核对来源与资源的记录包').replace('/labs/failure-evidence','/labs/research-records').replace('/labs/119-failure-evidence/','/labs/120-research-records/').replace('课程中的存档查看器','课程中的记录查看器')
save('downloads.js',s);save('finish.js',common((OLD/'finish.js').read_text(encoding='utf-8')))
runner=(ROOT/'research/run-failure-evidence-browser-v1.py').read_text(encoding='utf-8').replace('failure1705-formal','records1706-formal').replace('failure1705formal','records1706formal')
with (ROOT/'research/run-research-records-browser-v1.py').open('x',encoding='utf-8') as f:f.write(runner)
policy=json.loads((OLD/'diagnostic-policy.json').read_bytes())
policy['exact_warning']=policy['exact_warning'].replace('4194','4195')
policy['prior_evidence']='research/reading/failure-evidence-formal-v1.md'
save('diagnostic-policy.json',json.dumps(policy,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'scripts':6,'runner_created':True,'assets':len(assets)}))
