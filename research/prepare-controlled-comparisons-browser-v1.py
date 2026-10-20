from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'output/playwright/comparisons1704-formal';OUT.mkdir(parents=True,exist_ok=False)
OLD=ROOT/'output/playwright/replication1703-formal'
def save(name,s):
    with (OUT/name).open('x',encoding='utf-8') as f:f.write(s)
def common(s):
    return s.replace('replication1703-formal','comparisons1704-formal').replace('4192','4193').replace('reproducing-a-specific-claim','designing-controlled-comparisons').replace('复现之前，先固定要检查的那条结论','怎样把对照、消融和随机性放进同一项研究')
init=common((OLD/'init.js').read_text(encoding='utf-8')).replace('.rt-lab','.cc-lab').replace('dataset.replicationMode','dataset.comparisonMode').replace('counts.h3===36','counts.h3===35').replace('counts.math===32','counts.math===30')
save('init.js',init)
reading=common((OLD/'reading.js').read_text(encoding='utf-8'))
reading=reading.replace('从一句结论找到它真正的依据','复现之前，先固定要检查的那条结论').replace('reading-research-evidence','reproducing-a-specific-claim').replace('1702 forward link','1703 forward link')
save('reading.js',reading)
search=common((OLD/'search.js').read_text(encoding='utf-8'))
search=search.replace('zzq1703','zzq1704').replace('同一个有问题的函数','事后打乱CSV行').replace('#_2-2-','#_4-4-').replace('2.2 自己重新实现，能提供什么不同的检查','4.4 执行顺序可以随机，条件身份不能随机丢失')
save('search.js',search)
navigation=common((OLD/'navigation.js').read_text(encoding='utf-8')).replace('用固定实现检查一条有限结论','用四种条件检查一个比较设计').replace('/labs/replication-target','/labs/controlled-comparisons').replace('lab.code===4','lab.code===1')
save('navigation.js',navigation)
downloads=common((OLD/'downloads.js').read_text(encoding='utf-8'))
start=downloads.index('  const assets=');end=downloads.index(';\n',start)
assets=json.loads((ROOT/'research/controlled-comparisons-formal-v1/downloads.json').read_bytes())
p=ROOT/'docs/public/labs/118-controlled-comparisons/SHA256SUMS.txt';b=p.read_bytes()
assets.append({'site':'/labs/118-controlled-comparisons/SHA256SUMS.txt','bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()})
downloads=downloads[:start]+'  const assets='+json.dumps(assets,ensure_ascii=False)+downloads[end:]
downloads=downloads.replace('用固定实现检查一条有限结论','用四种条件检查一个比较设计').replace('/labs/replication-target','/labs/controlled-comparisons').replace('/labs/117-replication-target/','/labs/118-controlled-comparisons/')
save('downloads.js',downloads)
runner=(ROOT/'research/run-replication-target-browser-v1.py').read_text(encoding='utf-8').replace('replication1703-formal','comparisons1704-formal').replace('replication1703formal','comparisons1704formal')
p=ROOT/'research/run-controlled-comparisons-browser-v1.py'
assert not p.exists();p.write_text(runner,encoding='utf-8')
print(json.dumps({'scripts':5,'runner_created':True,'assets':len(assets)}))
