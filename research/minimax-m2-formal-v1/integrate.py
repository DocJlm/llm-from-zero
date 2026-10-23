from pathlib import Path
import hashlib,json,re
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/138-prefix-requests';A=R/'docs/public/labs/138-prefix-requests';assert not A.exists();A.mkdir(parents=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,text):
 assert not p.exists();p.write_text(text,encoding='utf8',newline='\n')
def replace_once(text,old,new):
 assert text.count(old)==1,old;return text.replace(old,new,1)
manifest=json.loads((L/'MANIFEST.json').read_bytes());assets=[];mapping={}
for rel in [x['path'] for x in manifest['files']]+['MANIFEST.json']:
 p=Path(rel)
 if len(p.parts)==1:
  name=p.name+'.txt' if p.suffix=='.py' else p.stem+'-v1.txt' if p.suffix=='.md' else 'MANIFEST-v1.json' if p.name=='MANIFEST.json' else p.name
 else:name=p.parent.name+'-'+p.name+('.txt' if p.suffix=='.jsonl' else '')
 assert name not in mapping.values();mapping[rel]=name;src=L/rel;dest=A/name;dest.write_bytes(src.read_bytes());assets.append({'path':dest.relative_to(R).as_posix(),'original':src.relative_to(R).as_posix(),'bytes':dest.stat().st_size,'sha256':sha(dest)})
zip_src=R/'research/prefix-lab-v1/lab138-prefix-requests-v1.zip';zip_dest=A/'prefix-requests-v1.zip';zip_dest.write_bytes(zip_src.read_bytes());assets.append({'path':zip_dest.relative_to(R).as_posix(),'original':zip_src.relative_to(R).as_posix(),'bytes':zip_dest.stat().st_size,'sha256':sha(zip_dest)})
checks=''.join(x['sha256']+'  '+Path(x['path']).name+'\n' for x in assets);write(A/'SHA256SUMS.txt',checks)
assets.append({'path':(A/'SHA256SUMS.txt').relative_to(R).as_posix(),'original':'generated checksums for28assets','bytes':(A/'SHA256SUMS.txt').stat().st_size,'sha256':sha(A/'SHA256SUMS.txt')})
write(D/'published-assets.json',json.dumps(assets,ensure_ascii=False,indent=2)+'\n');write(D/'asset-mapping.json',json.dumps(mapping,ensure_ascii=False,indent=2)+'\n')
prefix='/labs/138-prefix-requests/'
sources=[{'title':'MiniMax‑M2系列原报告v2','url':'https://arxiv.org/abs/2605.26494v2','version':'2026-07-30；35文本页与18页图像，含10图4表10式；不把后续版本成绩归入首发M2'},
 {'title':'MiniMax‑M2固定发布物','url':'https://github.com/MiniMax-AI/MiniMax-M2/tree/2e575efec12773cdc5d811341089512452bfb468','version':'2025-11-13提交；发布正文、许可与采用的英文指南'},
 {'title':'固定配置、远程源码与聊天模板','url':'https://huggingface.co/MiniMaxAI/MiniMax-M2/tree/757303d492a50514c312788b5247a4f696a4c6a3','version':'模型707行、配置类200行、模板165行与token配置；不代表完整权重或其他推理后端已验证'},
 {'title':'M2首发说明','url':'https://www.minimax.io/news/minimax-m2','version':'历史首发正文与9媒体；保留采样参数和价格的时间范围'},
 {'title':'M2.1后训练经验','url':'https://www.minimax.io/news/post-training-experience-and-insights-for-agent-models','version':'2026-01-22；正文与14媒体；保留图文统计单位、scaffold和引用图来源差异'}]
specs=[('model','models/minimax-m2','model-minimax-m2','MiniMax‑M2：把一次回答接成完整任务','从全层注意力、工具历史到Forge，理解长任务如何改变数据与训练。',130,'model-candidate.md'),('paper','papers/minimax-m2-forge','paper-minimax-m2-forge','带读M2系列：任务跑得快，训练就更好吗？','用窗口取样和前缀树，检查系统改动有没有改变样本与损失。',143,'paper-candidate.md'),('lab','labs/prefix-requests','lab-prefix-requests','Lab138：同一段历史，怎样少算而不漏学？','从512份教师请求到三路径小模型，核对原始状态、损失权重与恢复。',152,None)]
ids=[x[2] for x in specs]
for kind,slug,id,title,description,order,candidate in specs:
 meta={'id':id,'title':title,'description':description,'kind':kind,'part':{'model':'开放权重模型的现代演进','paper':'训练过程与实验方法','lab':'开放模型与研究实验'}[kind],'order':order,'sourceChecked':'2026-10-23','prerequisites':[{'id':'model-minimax-m1','title':'MiniMax‑M1：长思考与强化学习','link':'/zh-cn/models/minimax-m1'}],'related':[x for x in ids if x!=id],'sources':sources}
 if kind=='model':meta.update(family='MiniMax',versions=['MiniMax-M2（首发）','M2系列报告v2（历史分析）'],navTitle='MiniMax‑M2')
 elif kind=='paper':meta.update(originalUrl='https://arxiv.org/abs/2605.26494v2',originalTitle='The MiniMax-M2 Series: Mini Activations Unleashing Max Real-World Intelligence')
 else:meta.update(code='labs/138-prefix-requests/README.md',hardware='标准库CPU；可选PyTorch CPU诊断；完整CPU至8GPU设计',goals=['保存真实请求、祖先和工具关联','共享计算时保留每份损失','核三路径梯度、五步更新和固定状态恢复'])
 if candidate:
  text=(R/'research/prefix-lab-v1'/candidate).read_text(encoding='utf8')
  text=text.replace('(../../docs/zh-cn/models/minimax-m1.md)','(/zh-cn/models/minimax-m1)').replace('(../../docs/zh-cn/papers/minimax-m1-cispo.md)','(/zh-cn/papers/minimax-m1-cispo)').replace('(model-candidate.md)','(/zh-cn/models/minimax-m2)').replace('(paper-candidate.md)','(/zh-cn/papers/minimax-m2-forge)').replace('(../../labs/138-prefix-requests/README.md)','(/zh-cn/labs/prefix-requests)').replace('(../minimax-m2-primary-v1/arithmetic-v1/results.json)','('+prefix+mapping['arithmetic-v1/results.json']+')').replace('(../minimax-m2-primary-v1/check-forge.py)','('+prefix+mapping['run.py']+')')
  if kind=='model':
   text=text.replace('研究候选，尚未进入正式导航。','')
   text=replace_once(text,'## 6. 任务一长，训练系统会怎样改变数据？','## 6. 任务一长，训练系统会怎样改变数据？ {#task-order}')
   text=replace_once(text,'窗口限制插队范围，并没有保证每个小批都与原始分布完全一致。','窗口限制插队范围，并没有保证每个小批都与原始分布完全一致。\n\n<WindowFifoLab />')
  else:
   text=text.replace('研究候选，依据','本页依据')
   text=replace_once(text,'## 5. 窗口究竟限制了什么？','## 5. 窗口究竟限制了什么？ {#oldest-window}')
   text=replace_once(text,'消耗后面的任务不会使h立即前移；最老任务未交卷，窗口右边界仍然被它约束。','消耗后面的任务不会使h立即前移；最老任务未交卷，窗口右边界仍然被它约束。用P表示未消费任务集合，候选范围是：\n\n$$\n\\mathcal E=\\{i\\in P:h\\le i<h+W\\},\\qquad h=\\min P.\n$$\n\n<WindowFifoLab />')
   text=replace_once(text,'## 6. 共享前缀为什么不能删掉重复损失？','## 6. 共享前缀为什么不能删掉重复损失？ {#prefix-loss}')
   text=replace_once(text,'16组对照还用精确分数有限差分核导数。','16组对照还用精确分数有限差分核导数。四样本等权，第i个样本有Tᵢ个预测目标，前缀均值记为x̄ᵢₜ：\n\n$$\n\\mathcal L=\\sum_{i=1}^{4}\\frac{1}{4T_i}\\sum_{t=1}^{T_i}\\frac{(\\theta\\bar x_{i,t}-y_{i,t})^2}{2}.\n$$\n\n对唯一参数求导得到：\n\n$$\n\\frac{\\partial\\mathcal L}{\\partial\\theta}=\\sum_{i=1}^{4}\\frac{1}{4T_i}\\sum_{t=1}^{T_i}(\\theta\\bar x_{i,t}-y_{i,t})\\bar x_{i,t}.\n$$\n\n<SharedPrefixLab />')
 else:
  text=(L/'README.md').read_text(encoding='utf8').replace('# Lab138：同一段历史，怎样少算而不漏学？','# '+title,1)
  text=text.replace('[训练与资源设计](training-design.md)','[训练与资源设计]('+prefix+mapping['training-design.md']+')')
  text=replace_once(text,'一项任务先生成一段回答，收到观察后继续，再把历史改写成短摘要。','配合[MiniMax‑M2专题](/zh-cn/models/minimax-m2)和[Forge带读](/zh-cn/papers/minimax-m2-forge)，把一次请求和多轮任务分开看。\n\n一项任务先生成一段回答，收到观察后继续，再把历史改写成短摘要。')
  text=replace_once(text,'## 3. 从标准库检查开始','<SharedPrefixLab />\n\n## 3. 从标准库检查开始')
  text=replace_once(text,'解压后打开此文件夹里的终端。','下载[Lab138完整练习包]('+prefix+'prefix-requests-v1.zip)，也可核[SHA256清单]('+prefix+'SHA256SUMS.txt)。包里包括源代码、数据、设计与参考结果。Python3.10以上可运行标准库部分。解压后打开此文件夹里的终端。')
  text=replace_once(text,'它们是教师构造的控制数据，不能当成模型已会做加法的成绩。','它们是教师构造的控制数据，不能当成模型已会做加法的成绩。\n\n可直接查看[请求示例集]('+prefix+mapping['data-v1/requests.jsonl']+')、[严格数据检查结果]('+prefix+mapping['data-check-v1/results.json']+')与[数据构造程序]('+prefix+mapping['build-data.py']+')。')
  text=replace_once(text,'长回答不会仅因词多而自动获得更大世界权重。','长回答不会仅因词多而自动获得更大世界权重。设每个世界四请求，回答长度为T，负log概率就是逐词预测损失：\n\n$$\n\\mathcal L=\\frac18\\sum_{g=1}^{8}\\frac14\\sum_{r=1}^{4}\\frac{1}{T_{g,r}}\\sum_{t=1}^{T_{g,r}}-\\log p_\\theta(y_{g,r,t}\\mid x_{g,r,t}).\n$$')
  text=replace_once(text,'当前实现用密集的祖先注意力矩阵，树变大后矩阵开销可能抵消重复前缀的节省；因此本实验的合同检查不能支持“更快”的结论。','当前实现用密集的祖先注意力矩阵，树变大后矩阵开销可能抵消重复前缀的节省；因此本实验的合同检查不能支持“更快”的结论。\n\n固定32请求的CPU诊断把621个输入位置合并为418个唯一节点，271个计分项保留。三seed两精度核全部19参数张量；FP32梯度最大差约4.47×10⁻⁸，FP64约1.11×10⁻¹⁶，五步FP64后的三路径参数最大差约1.78×10⁻¹⁵。数值门槛与所有条件见[模型检查结果]('+prefix+mapping['model-check-v3/results.json']+')和[实际检查程序]('+prefix+mapping['check-model.py']+')，不能把随机教师诊断当模型能力成绩。\n\n<WindowFifoLab />')
  a=text.index('## 7. 从CPU安排到多GPU');b=text.index('## 8. 六个核对题')
  design=(L/'training-design.md').read_text(encoding='utf8');design=design[design.index('## 1.'):].replace('## ','### ')
  text=text[:a]+'## 7. 完整训练与资源设计\n\n下面保留实验的完整定义，便于改变计算路径时检查自己是否仍在比较同一目标。独立设计文件、[资源整数预算]('+prefix+mapping['design-budget-v1/resource-estimates.json']+')、[运行说明]('+prefix+mapping['README.md']+')与[来源/许可]('+prefix+mapping['SOURCES.md']+')也包含在练习包中。\n\n'+design+'\n'+text[b:]
 write(R/'docs/zh-cn'/Path(slug+'.md'),'---\n'+json.dumps(meta,ensure_ascii=False,indent=2)+'\n---\n\n'+text)
index=R/'docs/.vitepress/theme/index.js';text=index.read_text(encoding='utf8');text=replace_once(text,"import ResponseLengthLab from './components/ResponseLengthLab.vue'","import ResponseLengthLab from './components/ResponseLengthLab.vue'\nimport WindowFifoLab from './components/WindowFifoLab.vue'\nimport SharedPrefixLab from './components/SharedPrefixLab.vue'");text=replace_once(text,"    app.component('ResponseLengthLab', ResponseLengthLab)","    app.component('ResponseLengthLab', ResponseLengthLab)\n    app.component('WindowFifoLab', WindowFifoLab)\n    app.component('SharedPrefixLab', SharedPrefixLab)");index.write_text(text,encoding='utf8',newline='\n')
additions={'models/index.md':'[MiniMax‑M2](./minimax-m2)把全层注意力、工具历史与长任务训练接起来，保留首发和系列报告的时间边界。','papers/index.md':'[MiniMax‑M2/Forge带读](./minimax-m2-forge)用窗口取样和共享前缀，追踪系统改动是否改变训练目标。','labs/index.md':'[Lab138：共享前缀](./prefix-requests)核实际请求、祖先mask、每份损失和三路径小模型恢复。','models/minimax-m1.md':'继续读[MiniMax‑M2](/zh-cn/models/minimax-m2)，看后续路线为何采用全层注意力，并把训练对象扩展为可执行的长任务。','papers/minimax-m1-cispo.md':'沿[MiniMax‑M2/Forge带读](/zh-cn/papers/minimax-m2-forge)继续检查任务顺序、真实请求状态和共享前缀是否保持原损失。','labs/cispo-weights.md':'[Lab138](/zh-cn/labs/prefix-requests)沿用本实验的世界划分与普通注意力规格，进一步比较独立请求、普通批处理和前缀树的梯度与恢复。'}
for rel,note in additions.items():
 p=R/'docs/zh-cn'/rel;text=p.read_text(encoding='utf8');marker='\n## 8.' if '\n## 8.' in text else '\n<ContentDirectory'
 if marker in text:text=text.replace(marker,'\n'+note+'\n'+marker,1)
 else:text=text.rstrip()+'\n\n'+note+'\n'
 p.write_text(text,encoding='utf8',newline='\n')
print(json.dumps({'new_pages':3,'components':2,'published_assets_including_checksums':len(assets),'checksummed_assets':28}))
