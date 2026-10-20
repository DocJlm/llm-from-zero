from pathlib import Path
import json
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'output/playwright/smalllm1707-formal';OUT.mkdir(parents=True,exist_ok=False)
OLD=ROOT/'output/playwright/records1706-formal'
def save(name,text):
    with (OUT/name).open('x',encoding='utf-8') as f:f.write(text)
def common(text):
    return (text.replace('records1706-formal','smalllm1707-formal').replace('4195','4196')
            .replace('linking-results-runs-and-resources','small-language-model-project')
            .replace('让结果、运行和资源重新对应','从原始语料训练一个能复查的小语言模型')
            .replace('page.researchQA','page.smallLmQA'))
s=common((OLD/'init.js').read_text(encoding='utf-8'))
s=s.replace('.rr-lab','.slm-lab').replace('dataset.recordMode','dataset.smallLmMode').replace('counts.h3===36','counts.h3===38').replace('counts.math===35','counts.math===48')
save('init.js',s)
s=common((OLD/'reading.js').read_text(encoding='utf-8'))
s=s.replace('实验没有达到预期，下一步查什么','让结果、运行和资源重新对应').replace('learning-from-failed-experiments','linking-results-runs-and-resources').replace('1705 forward link','1706 forward link')
s=s.replace("assert(await page.locator('.vp-doc details[open]').count()===6,'six answers open')","assert(await answers.evaluateAll(es=>es.length===6&&es.every(e=>e.parentElement.open)),'six answers open')")
save('reading.js',s)
s=common((OLD/'search.js').read_text(encoding='utf-8'))
s=s.replace('zzq1706','zzq1707').replace('独立保存的值本身','第一次前向已经裁掉44个').replace('#_7-2-','#_5-5-').replace('7.2 清单与文件一起改变，内部一致性仍可能通过','5.5 字节、文字和可用回答之间还有距离')
save('search.js',s)
s=common((OLD/'navigation.js').read_text(encoding='utf-8'))
s=s.replace('交出一份能核对来源与资源的记录包','从原始短文走到可复查的小语言模型项目').replace('/labs/research-records','/labs/small-lm-project').replace('课程中的记录查看器','课程的生成查看器').replace('lab.code===2','lab.code===6')
save('navigation.js',s)
s=common((OLD/'downloads.js').read_text(encoding='utf-8'))
start=s.index('  const assets=');end=s.index(';\n',start)
assets=json.loads((ROOT/'research/small-lm-project-formal-v1/downloads.json').read_bytes())
assets=[{k:x[k] for k in ['site','bytes','sha256']} for x in assets]
s=s[:start]+'  const assets='+json.dumps(assets,ensure_ascii=False)+s[end:]
s=s.replace('交出一份能核对来源与资源的记录包','从原始短文走到可复查的小语言模型项目').replace('/labs/research-records','/labs/small-lm-project').replace('课程中的记录查看器','课程的生成查看器').replace('/labs/120-research-records/','/labs/121-small-lm-project/').replace('observed.length===5','observed.length===6')
save('downloads.js',s)
save('finish.js',common((OLD/'finish.js').read_text(encoding='utf-8')))
policy=json.loads((OLD/'diagnostic-policy.json').read_bytes())
policy['exact_warning']=policy['exact_warning'].replace('4195','4196')
policy['prior_evidence']='research/reading/research-records-formal-v1.md'
save('diagnostic-policy.json',json.dumps(policy,ensure_ascii=False,indent=2)+'\n')
snapshot=ROOT/'.playwright-cli/page-2026-10-20T15-04-25-222Z.yml'
with (OUT/'initial-observed-snapshot.yml').open('xb') as f:f.write(snapshot.read_bytes())
print(json.dumps({'common_scripts':6,'downloads':len(assets),'first_snapshot_saved':True}))
