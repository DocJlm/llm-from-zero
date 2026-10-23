from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/139-workflow-selection';A=R/'docs/public/labs/139-workflow-selection';assert not A.exists();A.mkdir(parents=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,s):assert not p.exists();p.write_text(s,encoding='utf8',newline='\n')
def once(s,a,b):assert s.count(a)==1,a;return s.replace(a,b,1)
assets=[];mapping={}
for rel in [x['path'] for x in json.loads((L/'MANIFEST.json').read_bytes())['files']]+['MANIFEST.json']:
 p=Path(rel)
 if len(p.parts)==1:name=p.name+'.txt' if p.suffix=='.py' else p.stem+'-v1.txt' if p.suffix=='.md' else 'MANIFEST-v1.json' if p.name=='MANIFEST.json' else p.name
 else:name='--'.join(p.parts)+('.txt' if p.suffix=='.jsonl' else '')
 assert name not in mapping.values();mapping[rel]=name;src=L/rel;dest=A/name;dest.write_bytes(src.read_bytes());assets.append({'path':dest.relative_to(R).as_posix(),'original':src.relative_to(R).as_posix(),'bytes':dest.stat().st_size,'sha256':sha(dest)})
for src,name in [(R/'research/selection-lab-v1/lab139-workflow-selection-v1.zip','workflow-selection-v1.zip'),(R/'research/minimax-m2-followups-v1/contract-check-v1/results.json','upstream-template-contract-v1.json')]:
 dest=A/name;dest.write_bytes(src.read_bytes());assets.append({'path':dest.relative_to(R).as_posix(),'original':src.relative_to(R).as_posix(),'bytes':dest.stat().st_size,'sha256':sha(dest)})
write(A/'SHA256SUMS.txt',''.join(x['sha256']+'  '+Path(x['path']).name+'\n' for x in assets));assets.append({'path':(A/'SHA256SUMS.txt').relative_to(R).as_posix(),'original':'generated checksums for58assets','bytes':(A/'SHA256SUMS.txt').stat().st_size,'sha256':sha(A/'SHA256SUMS.txt')})
write(D/'published-assets.json',json.dumps(assets,ensure_ascii=False,indent=2)+'\n');write(D/'asset-mapping.json',json.dumps(mapping,ensure_ascii=False,indent=2)+'\n')
prefix='/labs/139-workflow-selection/'
sources=[{'title':'M2.1独立发布文','url':'https://www.minimax.io/news/minimax-m21','version':'2025-12-23正文；固定HF cd97f591与Git5acd9f34差异另核，发布图/模型卡分数差异保留'},
 {'title':'M2.5独立发布文','url':'https://www.minimax.io/news/minimax-m25','version':'2026-02-12正文与评测附录；固定HF f710177d、Git0fe00c84；深浅图冲突未擅自消解'},
 {'title':'M2.7独立发布文','url':'https://www.minimax.io/news/minimax-m27-en','version':'2026-03-18正文；固定HF d494266a、Git1e267c3e；技能/框架/权重与评测统计分开'},
 {'title':'M2系列原报告v2','url':'https://arxiv.org/abs/2605.26494v2','version':'另见Forge带读；系列报告不替代各版本独立发布物审阅'}]
specs=[('model','models/minimax-m2-followups','model-minimax-m2-followups','M2.1到M2.7：分数提高时，到底改了什么','从模板、评测条件到工作流程，拆开模型版本变化与分数来源。',131),('lab','labs/workflow-selection','lab-workflow-selection','Lab139：改工作流程，还是改模型','用档案更正、开发集选优和两步CPU诊断，核对分母、证据与恢复。',153)]
for kind,slug,id,title,description,order in specs:
 meta={'id':id,'title':title,'description':description,'kind':kind,'part':'开放权重模型的现代演进' if kind=='model' else '开放模型与研究实验','order':order,'sourceChecked':'2026-10-23','prerequisites':[{'id':'model-minimax-m2','title':'MiniMax‑M2：把一次回答接成完整任务','link':'/zh-cn/models/minimax-m2'}],'related':['lab-workflow-selection','paper-minimax-m2-forge'] if kind=='model' else ['model-minimax-m2-followups','lab-prefix-requests'],'sources':sources}
 if kind=='model':
  meta.update(family='MiniMax',versions=['MiniMax-M2.1','MiniMax-M2.5','MiniMax-M2.7'],navTitle='MiniMax M2后续版本')
  text=(R/'research/minimax-m2-followups-v1/model-candidate.md').read_text(encoding='utf8')
  text=once(text,text.splitlines()[0],'# '+title)
  text=once(text,next(line for line in text.splitlines() if line.startswith('> 研究候选')),'先读[MiniMax‑M2专题](/zh-cn/models/minimax-m2)与[Forge带读](/zh-cn/papers/minimax-m2-forge)，再用[Lab139](/zh-cn/labs/workflow-selection)检查工作流程与选择规则。这里比较固定的历史发布物，不把后来模型卡当成首发时的同一次评测。')
  for a,b in [('check-arithmetic.py',prefix+mapping['probability.py']),('arithmetic-v1.json',prefix+mapping['probability-v1/results.json']),('contract-check-v1/results.json',prefix+'upstream-template-contract-v1.json'),('experiment-design.md','/zh-cn/labs/workflow-selection#full-design')]:text=text.replace(']('+a+')',']('+b+')')
  text=once(text,'## 3. M2.5：效率数字要先写出分母','## 3. M2.5：效率数字要先写出分母 {#time-denominators}')
  text=once(text,'两个式子分母不同。','<DenominatorLab />\n\n两个式子分母不同。')
  text=once(text,'## 6. 一个不需要模型的“越试越好”算例','## 6. 一个不需要模型的“越试越好”算例 {#selection-bias}')
  text=once(text,'这些是[精确概率结果]', '<SelectionBiasLab />\n\n这些是[精确概率结果]')
 else:
  meta.update(code='labs/139-workflow-selection/README.md',hardware='标准库CPU；可选PyTorch CPU诊断；完整CPU至8GPU设计',goals=['把数据、模板、流程与权重分开','冻结开发选择再检查测试结果','核世界级计分、梯度累加及断点恢复'])
  text=(L/'README.md').read_text(encoding='utf8');text=once(text,text.splitlines()[0],'# '+title)
  text=once(text,'## 1. 先看一个更正问题','配合[M2.1到M2.7对照](/zh-cn/models/minimax-m2-followups)，从一个有证据的更正问题开始。\n\n## 1. 先看一个更正问题')
  text=once(text,'进入本目录，使用Python3.10或更新版本。','下载[Lab139完整练习包]('+prefix+'workflow-selection-v1.zip)，解压后进入目录，使用Python3.10或更新版本。可核对[SHA256清单]('+prefix+'SHA256SUMS.txt)，或先读[完整运行说明]('+prefix+mapping['README.md']+')、[来源与许可]('+prefix+mapping['SOURCES.md']+')。')
  text=once(text,'这不是对真实候选相关性的估计，也不指控任何模型团队泄漏。','这不是对真实候选相关性的估计，也不指控任何模型团队泄漏。\n\n<SelectionBiasLab />\n\n[精确概率结果]('+prefix+mapping['probability-v1/results.json']+')和[标准库计算程序]('+prefix+mapping['probability.py']+')可以独立复算。')
  text=once(text,'## 4. 读懂保存的程序控制结果','## 4. 读懂保存的程序控制结果 {#world-level-score}')
  text=once(text,'这些数字只验证了我们写出的教师、故障和策略如何组合。','可查看[开发汇总]('+prefix+mapping['control-v1/development.json']+')、[测试前封存选择]('+prefix+mapping['control-v1/selection-before-test.json']+')、[访问顺序事件]('+prefix+mapping['control-v1/events.json']+')和[有效测试结果]('+prefix+mapping['control-v1/test-valid.json']+')。\n\n这些数字只验证了我们写出的教师、故障和策略如何组合。')
  text=once(text,'保存的秒数是Python流程开销，不是模型推理速度。','保存的秒数是Python流程开销，不是模型推理速度。讨论时间变化时，仍需分别写出两个分母：\n\n<DenominatorLab />')
  text=once(text,'梯度累加以全批有效回答词元总数归一化，不能把不同长度的微批均值直接相加。','梯度累加以全批有效回答词元总数归一化，不能把不同长度的微批均值直接相加。设第b条回答含T_b个计分词元，采用的目标是：\n\n$$\n\\mathcal L=\\frac{\\sum_{b=1}^{B}\\sum_{t=1}^{T_b}-\\log p_\\theta(y_{b,t}\\mid x_b,y_{b,<t})}{\\sum_{b=1}^{B}T_b}.\n$$\n\n本实验选择逐回答词元平均，因此长回答有更大总权重；这与[Lab138](/zh-cn/labs/prefix-requests)的逐请求平均不同。关键是比较微批方案时保持同一个目标，不能把两种权重约定混用。')
  text=once(text,'没有自由生成答案，没有完成100步训练。','没有自由生成答案，没有完成100步训练。[实际模型诊断]('+prefix+mapping['model-check-v2/results.json']+')与[检查程序]('+prefix+mapping['check-model.py']+')保留条件和计数。')
  a=text.index('## 6. 下一阶段的完整训练');b=text.index('## 7. 合同、文件和复现边界')
  design=(L/'training-design.md').read_text(encoding='utf8');design=design[design.index('## 1.'):].replace('## ','### ')
  text=text[:a]+'## 6. 完整训练与资源设计 {#full-design}\n\n下面保留完整方案。若要实际执行100步三seed训练、自由生成或GPU路线，需按这些条件继续实现并记录；现有两步诊断不替代完整实验。也可下载[独立设计]('+prefix+mapping['training-design.md']+')与[资源容量算术]('+prefix+mapping['budget-v1/results.json']+')。\n\n'+design+'\n'+text[b:]
  text=once(text,'原始数据、答案表、候选注册、选择封存与逐请求结果都可检查。','原始数据、答案表、候选注册、选择封存与逐请求结果都可检查。例如[训练请求]('+prefix+mapping['requests-train-v1/requests.jsonl']+')、[数据合同检查]('+prefix+mapping['data-check-v1/results.json']+')和[输出结构]('+prefix+mapping['response.schema.json']+')。')
 write(R/'docs/zh-cn'/Path(slug+'.md'),'---\n'+json.dumps(meta,ensure_ascii=False,indent=2)+'\n---\n\n'+text)
p=R/'docs/.vitepress/theme/index.js';s=p.read_text(encoding='utf8');s=once(s,"import SharedPrefixLab from './components/SharedPrefixLab.vue'","import SharedPrefixLab from './components/SharedPrefixLab.vue'\nimport DenominatorLab from './components/DenominatorLab.vue'\nimport SelectionBiasLab from './components/SelectionBiasLab.vue'");s=once(s,"    app.component('SharedPrefixLab', SharedPrefixLab)","    app.component('SharedPrefixLab', SharedPrefixLab)\n    app.component('DenominatorLab', DenominatorLab)\n    app.component('SelectionBiasLab', SelectionBiasLab)");p.write_text(s,encoding='utf8',newline='\n')
notes={'models/index.md':'[MiniMax M2.1到M2.7](./minimax-m2-followups)区分模型、工作流程与评测设置，保留图文冲突和时间分母。','labs/index.md':'[Lab139：工作流程选择](./workflow-selection)用原创档案、开发集选优与CPU恢复诊断，检查成绩的来源。','models/minimax-m2.md':'继续读[M2.1到M2.7](/zh-cn/models/minimax-m2-followups)，分别核对后续独立发布物、模板与评测条件，再用[Lab139](/zh-cn/labs/workflow-selection)检查流程选择。','papers/minimax-m2-forge.md':'[M2.1到M2.7对照](/zh-cn/models/minimax-m2-followups)进一步分开工作流程改进与参数学习；[Lab139](/zh-cn/labs/workflow-selection)补充开发选优、世界级计分和恢复实验。','labs/prefix-requests.md':'接着做[Lab139](/zh-cn/labs/workflow-selection)，比较历史保留、格式重试及开发集选择；注意两实验使用的损失加权约定不同。'}
for rel,note in notes.items():
 p=R/'docs/zh-cn'/rel;s=p.read_text(encoding='utf8');marker='\n## 8.' if '\n## 8.' in s else '\n<ContentDirectory';assert marker in s;s=s.replace(marker,'\n'+note+'\n'+marker,1);p.write_text(s,encoding='utf8',newline='\n')
print(json.dumps({'new_pages':2,'components':2,'assets':len(assets),'checksum_entries':58}))
