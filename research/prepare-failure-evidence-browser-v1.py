from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'output/playwright/failure1705-formal';OUT.mkdir(parents=True,exist_ok=False)
OLD=ROOT/'output/playwright/comparisons1704-formal'
def save(name,s):
    with (OUT/name).open('x',encoding='utf-8') as f:f.write(s)
expected="The resource http://127.0.0.1:4194/llm-from-zero/assets/inter-roman-latin.Di8DUHzh.woff2 was preloaded using link preload but not used within a few seconds from the window's load event. Please make sure it has an appropriate `as` value and it is preloaded intentionally."
guard="(page.researchQA.errors.length===0&&page.researchQA.failedRequests.length===0&&page.researchQA.badResponses.length===0&&page.researchQA.console.every(m=>m.type==='warning'&&m.text==="+json.dumps(expected)+")&&await page.evaluate(()=>document.fonts.status==='loaded'&&document.fonts.check('16px Inter','ABC 0123')))"
def common(s):
    return s.replace('comparisons1704-formal','failure1705-formal').replace('4193','4194').replace('designing-controlled-comparisons','learning-from-failed-experiments').replace('怎样把对照、消融和随机性放进同一项研究','实验没有达到预期，下一步查什么').replace('Object.values(page.researchQA).every(a=>!a.length)',guard)
init=common((OLD/'init.js').read_text(encoding='utf-8')).replace('.cc-lab','.fe-lab').replace('dataset.comparisonMode','dataset.failureMode').replace('counts.h3===35','counts.h3===36').replace('counts.math===30','counts.math===27')
save('init.js',init)
reading=common((OLD/'scripts-before-font-classification/reading.js').read_text(encoding='utf-8'))
reading=reading.replace('复现之前，先固定要检查的那条结论','怎样把对照、消融和随机性放进同一项研究').replace('reproducing-a-specific-claim','designing-controlled-comparisons').replace('1703 forward link','1704 forward link')
save('reading.js',reading)
search=common((OLD/'scripts-before-font-classification/search.js').read_text(encoding='utf-8'))
search=search.replace('zzq1704','zzq1705').replace('事后打乱CSV行','磁盘文件没变').replace('#_4-4-','#_2-3-').replace('4.4 执行顺序可以随机，条件身份不能随机丢失','2.3 身份检查通过，也可能是检查对象漏了一部分')
save('search.js',search)
navigation=common((OLD/'scripts-before-font-classification/navigation.js').read_text(encoding='utf-8')).replace('用四种条件检查一个比较设计','给没有达到预期的实验写证据笔记').replace('/labs/controlled-comparisons','/labs/failure-evidence').replace('课程中的结果互动','课程中的存档查看器')
save('navigation.js',navigation)
downloads=common((OLD/'downloads.js').read_text(encoding='utf-8'))
start=downloads.index('  const assets=');end=downloads.index(';\n',start)
assets=json.loads((ROOT/'research/failure-evidence-formal-v1/downloads.json').read_bytes())
p=ROOT/'docs/public/labs/119-failure-evidence/SHA256SUMS.txt';b=p.read_bytes()
assets.append({'site':'/labs/119-failure-evidence/SHA256SUMS.txt','bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()})
downloads=downloads[:start]+'  const assets='+json.dumps(assets,ensure_ascii=False)+downloads[end:]
downloads=downloads.replace('用四种条件检查一个比较设计','给没有达到预期的实验写证据笔记').replace('/labs/controlled-comparisons','/labs/failure-evidence').replace('/labs/118-controlled-comparisons/','/labs/119-failure-evidence/').replace('课程中的结果互动','课程中的存档查看器').replace('observed.length===4','observed.length===5')
save('downloads.js',downloads)
save('finish.js',common((OLD/'finish.js').read_text(encoding='utf-8')))
runner=(ROOT/'research/run-controlled-comparisons-browser-v1.py').read_text(encoding='utf-8').replace('comparisons1704-formal','failure1705-formal').replace('comparisons1704formal','failure1705formal')
with (ROOT/'research/run-failure-evidence-browser-v1.py').open('x',encoding='utf-8') as f:f.write(runner)
(OUT/'diagnostic-policy.json').write_text(json.dumps({'scope':'Carry only previously observed exact Inter preload warning, with loaded font checks; retain every message and reject all others','exact_warning':expected,'prior_evidence':'research/reading/controlled-comparisons-formal-v1.md','root_cause_fixed':False},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'scripts':6,'runner_created':True,'assets':len(assets)}))
