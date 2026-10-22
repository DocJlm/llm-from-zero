from pathlib import Path
import hashlib,json,re
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/137-cispo-weights';public=R/'docs/public/labs/137-cispo-weights';public.mkdir(parents=True,exist_ok=True)
def newfile(p,b):
 if p.exists():assert p.read_bytes()==b,('unexpected existing content',str(p))
 else:p.write_bytes(b)
def from_before(p,b):
 old=(D/'before'/p.relative_to(R)).read_bytes();assert p.read_bytes() in [old,b];p.write_bytes(b)
mapping={'run.py':'run.py.txt','task_data.py':'task-data.py.txt','build-data.py':'build-data.py.txt','check-data.py':'check-data.py.txt','toy_model.py':'toy-model.py.txt','check-model.py':'check-model.py.txt','resource-budget.py':'resource-budget.py.txt','requirements-cpu.txt':'requirements-cpu.txt','training-design.md':'training-design-v1.txt','training-design.json':'training-design.json','SOURCES.md':'source-notes-v1.txt','LICENSE.md':'license-v1.txt','cpu-reference-v1/results.json':'cpu-reference-v1.json','cpu-reference-v1/provenance.json':'cpu-provenance-v1.json','model-check-v2/results.json':'model-check-v2.json','model-check-v2/provenance.json':'model-provenance-v2.json','data-v1/MANIFEST.json':'data-manifest-v1.json','data-check-v2/results.json':'data-check-v2.json','design-budget-v1/resource-estimates.json':'resource-estimates-v1.json','MANIFEST.json':'package-manifest-v2.json','data-v1/worlds.jsonl':'worlds-v1.jsonl','data-v1/sft-examples.jsonl':'sft-teachers-v1.jsonl','data-v1/vocabulary.json':'vocabulary.json'}
assets=[];redirect={}
for src,dest in mapping.items():
 b=(L/src).read_bytes();newfile(public/dest,b);redirect[str((L/src).resolve())]='/labs/137-cispo-weights/'+dest;assets.append({'source':(L/src).relative_to(R).as_posix(),'path':(public/dest).relative_to(R).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()})
src=R/'research/cispo-lab-v1/lab137-cispo-weights-v2.zip';b=src.read_bytes();assert hashlib.sha256(b).hexdigest()=='2fde87c3dceaf9d4346aa4b3fa214268da8ae198bf37d6bd618e920273247ff7';dest=public/'cispo-weights-v2.zip';dest.write_bytes(b);assets.append({'source':src.relative_to(R).as_posix(),'path':dest.relative_to(R).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()})
sums=''.join(x['sha256']+'  '+Path(x['path']).name+'\n' for x in assets);p=public/'SHA256SUMS.txt';p.write_bytes(sums.encode());assets.append({'source':'generated checksum list','path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
specs=[('research/cispo-lab-v1/model-candidate.md','models/minimax-m1','model-minimax-m1','MiniMax‑M1：让长思考真正学到东西','model',129),('research/cispo-lab-v1/paper-candidate.md','papers/minimax-m1-cispo','paper-minimax-m1-cispo','带读MiniMax‑M1：一次更新之后，哪些词还能继续学习？','paper',142),('labs/137-cispo-weights/README.md','labs/cispo-weights','lab-cispo-weights','Lab137：截住权重，怎样保留学习信号？','lab',151)]
for src,slug,*_ in specs:redirect[str((R/src).resolve())]='/zh-cn/'+slug
redirect[str((R/'labs/131-glm5-async-credit/README.md').resolve())]='/zh-cn/labs/glm5-async-credit'
sources=[{'title':'MiniMax‑M1原报告v1','url':'https://arxiv.org/abs/2506.13585v1','version':'2025-06-16；22文本页/8页PNG，4图2表7式；保留评测分母与后期未公开设置'}, {'title':'MiniMax‑M1固定发布物','url':'https://github.com/MiniMax-AI/MiniMax-M1/tree/2abb4f45a9df4154b4bde024d51874bd127edcee','version':'2025-07-07提交；正文/英文指南与指定配置，远程模型命名等价映射，不是公开RL训练器'}, {'title':'M1‑40k固定配置','url':'https://huggingface.co/MiniMaxAI/MiniMax-M1-40k/blob/2d1d1c2f00c97fc1245bfce7648649b76e0a8e6e/config.json','version':'40k与80k配置/远程代码字节相同，不代表权重相同'}, {'title':'M1‑80k固定发布物','url':'https://huggingface.co/MiniMaxAI/MiniMax-M1-80k/tree/8d1494b1a260e22040d5b9b2eb332eb44500b34d','version':'仅采用模型卡/配置/代码差异与映射；未加载权重'}, {'title':'vLLM历史精度修复','url':'https://github.com/vllm-project/vllm/pull/19592','version':'a24cb916；3hunk与采用源码范围静读，未运行后端'}]
for src,slug,id,title,kind,order in specs:
 p=R/src;s=p.read_text(encoding='utf8');s=re.sub(r'^# .*','# '+title,s,count=1)
 if kind=='model':
  s=s.replace('研究候选，尚未接入正式导航。','本页讨论2025年MiniMax‑M1的40K与80K两个阶段。')
  s=s.replace('## 2. 进入RL之前，模型先学了什么？','## 2. 进入强化学习之前，模型先学了什么？')
  s=s.replace('训练重点转向推理。','训练重点转向用强化学习（RL）改善推理。').replace('接着用长回答SFT形成初始行为','接着用长回答监督微调（SFT）形成初始行为')
  s=s.replace('## 6. 同一权重，两条执行路径为何仍不一致？','<ResponseLengthLab />\n\n## 6. 同一权重，两条执行路径为何仍不一致？ {#precision-paths}')
 elif kind=='paper':
  s=s.replace('研究候选，依据','本页依据').replace('；尚未接入正式导航。','。')
  s=s.replace('CISPO保留log概率作为学习路径，','CISPO（Clipped IS-weight Policy Optimization，截断重要性权重的策略优化）保留log概率作为学习路径，')
  s=s.replace('## 4. 少写一个停止梯度，会怎样？','<CispoWeightLab />\n\n## 4. 少写一个停止梯度，会怎样？ {#stop-gradient}')
  s=s.replace('GenRM偏爱长回答时','生成式奖励模型（GenRM）偏爱长回答时')
 else:
  s=s.replace('先看一个词的更新，','先配合[模型专题](/zh-cn/models/minimax-m1)和[CISPO带读](/zh-cn/papers/minimax-m1-cispo)，看一个词的更新，')
  s=s.replace('## 2. 从四个不需要模型的命令开始','<CispoWeightLab />\n\n## 2. 从四个不需要模型的命令开始')
  s=s.replace('Python3.10以上即可。解压后进入lab137目录，','下载[Lab137完整练习包](/labs/137-cispo-weights/cispo-weights-v2.zip)，可先核[SHA256清单](/labs/137-cispo-weights/SHA256SUMS.txt)。Python3.10以上即可。解压后进入lab137目录，')
  s=s.replace('## 6. 可选：在小神经网络上核查','<ResponseLengthLab />\n\n## 6. 可选：在小神经网络上核查')
  start=s.index('## 7. 怎样接成完整训练实验？');end=s.index('## 8. 六个核对题')
  design=(L/'training-design.md').read_text(encoding='utf8').split('\n',2)[2];design=re.sub(r'^## (\d+)\. ',r'### 7.\1 ',design,flags=re.M)
  # The embedded source's links are relative to the same lab directory.
  s=s[:start]+'## 7. 怎样接成完整训练实验？\n\n'+design+'\n\n[完整设计文本](/labs/137-cispo-weights/training-design-v1.txt)、[设计配置](/labs/137-cispo-weights/training-design.json)和[资源预算结果](/labs/137-cispo-weights/resource-estimates-v1.json)均在练习包中。\n\n'+s[end:]
 def link(match):
  target=match[1]
  if re.match(r'^(https?:|#|/)',target):return match[0]
  path=(p.parent/target.split('#')[0]).resolve();key=str(path)
  if key in redirect:return ']('+redirect[key]+')'
  if path.is_relative_to(R/'docs'):return '](/'+path.relative_to(R/'docs').as_posix().removesuffix('.md')+')'
  raise ValueError((src,target))
 s=re.sub(r'\]\(([^)]+)\)',link,s)
 meta={'id':id,'title':title,'description':{'model':'从准备数据到长回答RL，分清损失、长度、精度与评测中的条件。','paper':'从一个概率比读懂CISPO的停止梯度、长度分母与离策略边界。','lab':'用确定性加法数据、标量与小模型核对权重、奖励、梯度和固定batch恢复。'}[kind],'kind':kind,'part':{'model':'开放权重模型的现代演进','paper':'训练过程与实验方法','lab':'开放模型与研究实验'}[kind],'order':order,'sourceChecked':'2026-10-23','prerequisites':[{'id':'course-policy-gradients-from-expectations','title':'从两种选择到整段回答','link':'/zh-cn/course/11-reinforcement/policy-gradients-from-expectations'}],'related':[x[2] for x in specs if x[2]!=id],'sources':sources}
 if kind=='model':meta.update(family='MiniMax',versions=['MiniMax-M1-40k','MiniMax-M1-80k'],navTitle='MiniMax‑M1')
 elif kind=='paper':meta.update(originalUrl='https://arxiv.org/abs/2506.13585v1',originalTitle='MiniMax-M1: Scaling Test-Time Compute Efficiently with Lightning Attention')
 else:meta.update(code='labs/137-cispo-weights/README.md',hardware='标准库CPU；可选PyTorch CPU诊断；完整单GPU/多GPU训练设计',goals=['区分停止梯度与概率比裁剪','先分世界再造变体，核奖励与捕获记录','检查四目标、有效分母与固定batch恢复'])
 dest=R/'docs/zh-cn'/(slug+'.md');expected='---\n'+json.dumps(meta,ensure_ascii=False,indent=2)+'\n---\n\n'+s
 if dest.exists():assert dest.read_text(encoding='utf8')==expected
 else:dest.write_text(expected,encoding='utf8')
for folder,para in [('models','[MiniMax‑M1](./minimax-m1)接续线性状态模型，解释长回答强化学习中的权重、长度与精度。'),('papers','[MiniMax‑M1/CISPO带读](./minimax-m1-cispo)用一个概率比区分停止梯度、裁剪与长度分母。'),('labs','[Lab137：截住权重](./cispo-weights)提供数据生成、奖励合同、四目标小模型检查和完整训练设计。')]:
 p=R/'docs/zh-cn'/folder/'index.md';b=(D/'before'/p.relative_to(R)).read_bytes();i=b.index(b'<ContentDirectory');from_before(p,b[:i]+(para+'\n\n').encode()+b[i:])
for name in ['ppo-clipping','group-relative-objectives']:
 p=R/'docs/zh-cn/course/11-reinforcement'/(name+'.md');from_before(p,(D/'before'/p.relative_to(R)).read_bytes()+'\n\n沿[MiniMax‑M1专题](/zh-cn/models/minimax-m1)与[CISPO带读](/zh-cn/papers/minimax-m1-cispo)继续检查概率比、停止梯度与题组分母，再用[Lab137](/zh-cn/labs/cispo-weights)核对实际梯度和恢复。\n'.encode())
p=R/'docs/zh-cn/models/minimax01.md';b=(D/'before'/p.relative_to(R)).read_bytes();marker='## 8. 六个核对题'.encode();i=b.index(marker);from_before(p,b[:i]+'接下来在[MiniMax‑M1](/zh-cn/models/minimax-m1)看同一架构怎样进入长回答强化学习，并用[CISPO带读](/zh-cn/papers/minimax-m1-cispo)和[Lab137](/zh-cn/labs/cispo-weights)区分训练权重、长度与精度。\n\n'.encode()+b[i:])
p=R/'docs/.vitepress/theme/index.js';b=(D/'before'/p.relative_to(R)).read_bytes();needle=b"import Layout from './Layout.vue'";assert needle in b;b=b.replace(needle,b"import CispoWeightLab from './components/CispoWeightLab.vue'\nimport ResponseLengthLab from './components/ResponseLengthLab.vue'\n"+needle,1);needle=b"    app.component('ChapterIntroduction', ChapterIntroduction)";assert needle in b;b=b.replace(needle,b"    app.component('CispoWeightLab', CispoWeightLab)\n    app.component('ResponseLengthLab', ResponseLengthLab)\n"+needle,1);from_before(p,b)
(D/'published-assets.json').write_text(json.dumps(assets,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps({'formal_pages':3,'assets':len(assets),'final_package_bytes':324900}))
