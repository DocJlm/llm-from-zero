from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'output/playwright/replication1703-formal';OUT.mkdir(parents=True,exist_ok=False)
OLD=ROOT/'output/playwright/research1702-formal'
def save(name,text):
    with (OUT/name).open('x',encoding='utf-8') as f:f.write(text)
def common(text):
    return text.replace('research1702-formal','replication1703-formal').replace('4191','4192')
init=common((OLD/'init.js').read_text(encoding='utf-8')).replace('reading-research-evidence','reproducing-a-specific-claim')
init=init.replace('.re-lab','.rt-lab').replace('dataset.evidenceMode','dataset.replicationMode').replace('counts.math===37','counts.math===32')
save('init.js',init)
reading=common((OLD/'reading.js').read_text(encoding='utf-8'))
reading=reading.replace('从一句结论找到它真正的依据','复现之前，先固定要检查的那条结论').replace('reading-research-evidence','reproducing-a-specific-claim')
reading=reading.replace('先写清楚，这次研究要回答什么','从一句结论找到它真正的依据').replace('formulating-research-questions','reading-research-evidence').replace('1701 forward link','1702 forward link')
save('reading.js',reading)
search=common((OLD/'search.js').read_text(encoding='utf-8'))
search=search.replace('从一句结论找到它真正的依据','复现之前，先固定要检查的那条结论').replace('reading-research-evidence','reproducing-a-specific-claim')
search=search.replace('zzq1702','zzq1703').replace('语义判断要分别记录','同一个有问题的函数').replace('#_3-3-','#_2-2-').replace('3.3 文件摘要能固定字节，不能保证解释正确','2.2 自己重新实现，能提供什么不同的检查')
save('search.js',search)
navigation=common((OLD/'navigation.js').read_text(encoding='utf-8'))
navigation=navigation.replace('把一句话连回它实际采用的证据','用固定实现检查一条有限结论').replace('/labs/evidence-reading','/labs/replication-target').replace('reading-research-evidence','reproducing-a-specific-claim').replace('课程中的两个互动','课程中的结果互动').replace('lab.code===1','lab.code===4')
save('navigation.js',navigation)
downloads=common((OLD/'downloads.js').read_text(encoding='utf-8'))
start=downloads.index('  const assets=');end=downloads.index(';\n',start)
assets=json.loads((ROOT/'research/replication-target-formal-v1/downloads.json').read_text(encoding='utf-8'))
checksum=ROOT/'docs/public/labs/117-replication-target/SHA256SUMS.txt';b=checksum.read_bytes()
assets.append({'site':'/labs/117-replication-target/SHA256SUMS.txt','bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()})
downloads=downloads[:start]+'  const assets='+json.dumps(assets,ensure_ascii=False)+downloads[end:]
downloads=downloads.replace('把一句话连回它实际采用的证据','用固定实现检查一条有限结论').replace('/labs/evidence-reading','/labs/replication-target').replace('/labs/116-evidence-reading/','/labs/117-replication-target/').replace('课程中的两个互动','课程中的结果互动').replace('reading-research-evidence','reproducing-a-specific-claim')
save('downloads.js',downloads)
runner=(ROOT/'research/run-research-evidence-browser-v1.py').read_text(encoding='utf-8').replace('research1702-formal','replication1703-formal').replace('research1702formal','replication1703formal')
target=ROOT/'research/run-replication-target-browser-v1.py'
assert not target.exists();target.write_text(runner,encoding='utf-8')
print(json.dumps({'scripts':5,'runner_created':True,'download_checks':len(assets)}))
