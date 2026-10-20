from pathlib import Path
import json

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'output/playwright/research1702-formal'
OUT.mkdir(parents=True,exist_ok=False)
def save(name,text):
    with (OUT/name).open('x',encoding='utf-8') as f:f.write(text)
old=ROOT/'output/playwright/research1701-formal'
def common(text):
    return text.replace('research1701-formal','research1702-formal').replace('4190','4191')
init=common((old/'init.js').read_text(encoding='utf-8'))
init=init.replace('formulating-research-questions','reading-research-evidence').replace('.rq-lab','.re-lab').replace('dataset.researchMode','dataset.evidenceMode').replace('counts.math===25','counts.math===37')
save('init.js',init)
reading=common((old/'reading.js').read_text(encoding='utf-8'))
reading=reading.replace('先写清楚，这次研究要回答什么','从一句结论找到它真正的依据').replace('formulating-research-questions','reading-research-evidence')
reading=reading.replace('让学习助手的图像和声音证据可以回看','先写清楚，这次研究要回答什么').replace('16-multimodal/multimodal-evidence-assistant','17-independent-research/formulating-research-questions')
save('reading.js',reading)
search=common((old/'search.js').read_text(encoding='utf-8'))
search=search.replace('先写清楚，这次研究要回答什么','从一句结论找到它真正的依据').replace('formulating-research-questions','reading-research-evidence')
search=search.replace('zzq1701','zzq1702').replace('共同预算也不等于','语义判断要分别记录').replace('#_2-2-','#_3-3-').replace('2.2 公平比较需要围绕问题定义','3.3 文件摘要能固定字节，不能保证解释正确')
save('search.js',search)
navigation=common((old/'navigation.js').read_text(encoding='utf-8'))
navigation=navigation.replace('先数清楚，你究竟比较了什么','把一句话连回它实际采用的证据').replace('/labs/research-question','/labs/evidence-reading').replace('formulating-research-questions','reading-research-evidence').replace('课程互动','课程中的两个互动').replace('lab.code===3','lab.code===1')
save('navigation.js',navigation)
downloads=common((old/'downloads.js').read_text(encoding='utf-8'))
start=downloads.index('  const assets=');end=downloads.index(';\n',start)
assets=json.loads((ROOT/'research/research-evidence-formal-v1/downloads.json').read_text(encoding='utf-8'))
downloads=downloads[:start]+'  const assets='+json.dumps(assets,ensure_ascii=False)+downloads[end:]
downloads=downloads.replace('先数清楚，你究竟比较了什么','把一句话连回它实际采用的证据').replace('/labs/research-question','/labs/evidence-reading').replace('/labs/115-research-question/','/labs/116-evidence-reading/').replace('课程互动','课程中的两个互动').replace('formulating-research-questions','reading-research-evidence')
save('downloads.js',downloads)
runner=(ROOT/'research/run-research-question-browser-v1.py').read_text(encoding='utf-8').replace('research1701-formal','research1702-formal').replace('research1701formal','research1702formal')
target=ROOT/'research/run-research-evidence-browser-v1.py'
assert not target.exists();target.write_text(runner,encoding='utf-8')
print(json.dumps({'scripts':5,'runner_created':True}))
