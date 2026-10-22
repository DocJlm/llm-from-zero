from pathlib import Path
import hashlib,json,re
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;lab=R/'labs/136-lightning-state';public=R/'docs/public/labs/136-lightning-state';assert not public.exists();public.mkdir(parents=True)
mapping={'run.py':'run.py.txt','score-responses.py':'score-responses.py.txt','make-requests.py':'make-requests.py.txt','resource-budget.py':'resource-budget.py.txt','training-config.json':'training-config.json','training-design.md':'training-design-v1.txt','SOURCES.md':'source-notes-v1.txt','MANIFEST.json':'package-manifest-v2.json','cpu-run-v1/results.json':'cpu-reference-v1.json','cpu-run-v1/provenance.json':'cpu-provenance-v1.json','design-budget-v1/resource-estimates.json':'resource-estimates-v1.json'}
asset_map={};assets=[]
for src,dest in mapping.items():
 b=(lab/src).read_bytes();(public/dest).write_bytes(b);asset_map[str((lab/src).resolve())]='/labs/136-lightning-state/'+dest
 assets.append({'source':(lab/src).relative_to(R).as_posix(),'path':(public/dest).relative_to(R).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()})
src=R/'research/lightning-lab-v1/lab136-lightning-state-v2.zip';b=src.read_bytes();assert hashlib.sha256(b).hexdigest()=='426ba5de5839152ea20387c5b31a883dd4a140fa960a2c3af2248df06983abb1';(public/'lightning-state-v2.zip').write_bytes(b);assets.append({'source':src.relative_to(R).as_posix(),'path':(public/'lightning-state-v2.zip').relative_to(R).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()})
sums=''.join(x['sha256']+'  '+Path(x['path']).name+'\n' for x in assets);(public/'SHA256SUMS.txt').write_text(sums,encoding='utf8');assets.append({'source':'generated checksum list','path':(public/'SHA256SUMS.txt').relative_to(R).as_posix(),'bytes':(public/'SHA256SUMS.txt').stat().st_size,'sha256':hashlib.sha256((public/'SHA256SUMS.txt').read_bytes()).hexdigest()})
sources=[{'title':'MiniMax‑01原报告v1','url':'https://arxiv.org/abs/2501.08313v1','version':'68页文本、48页图像与1细节；arXiv非独占许可，具体视觉范围见研究记录'},
 {'title':'固定Text远程代码','url':'https://huggingface.co/MiniMaxAI/MiniMax-Text-01/blob/a7351bf2bee0e1253919d349f1ad304e6dac13e9/modeling_minimax_text_01.py','version':'a7351bf2，1701行累计全文及有界CPU检查'},
 {'title':'固定VL处理与合并','url':'https://huggingface.co/MiniMaxAI/MiniMax-VL-01/blob/308b79934be140a43a0fb80f82b4e20d0ebe3cb8/modeling_minimax_vl_01.py','version':'308b7993；三核心文件全文、CLIP采用850行；CPU注意力参考替代与语言捕获边界另列'},
 {'title':'Transformers内置MiniMax固定实现','url':'https://github.com/huggingface/transformers/blob/360d22e2d1183af882ad437bfc74ce3337065f5d/src/transformers/models/minimax/modeling_minimax.py','version':'360d22e2；889行全文、随机小模型检查，保留缓存失败'},
 {'title':'MR‑NIAH数据与评分','url':'https://github.com/MiniMax-AI/MiniMax-01/tree/57cf223b177e99636c7711a0f179e9fdc9c38e8a/evaluation/MR-NIAH','version':'固定57cf223b；中英2048档60条结构核、各首样本全文；合成控制不作模型成绩'}]
specs=[('research/lightning-lab-v1/model-candidate.md','models/minimax01','model-minimax01','MiniMax‑01：线性状态与长上下文','model',128),('research/lightning-lab-v1/paper-candidate.md','papers/minimax01','paper-minimax01','带读MiniMax‑01：长窗口为什么还会找错答案','paper',141),('labs/136-lightning-state/README.md','labs/lightning-state','lab-lightning-state','Lab136：线性状态、分块与历史回答','lab',150)]
redirect={str((R/p).resolve()):'/zh-cn/'+slug for p,slug,*_ in specs}
for p in ['research/minimax01-primary-v1/paper-candidate.md']:redirect[str((R/p).resolve())]='/zh-cn/papers/minimax01'
redirect[str((R/'research/minimax01-code-v1/code-study.md').resolve())]='/zh-cn/models/minimax01#text-code'
redirect[str((R/'research/minimax01-vision-v1/vision-study.md').resolve())]='/zh-cn/models/minimax01#image-tokens'
redirect.update(asset_map)
for src,slug,id,title,kind,order in specs:
 p=R/src;s=p.read_text(encoding='utf8');s=re.sub(r'^# .*', '# '+title,s,count=1)
 if kind=='model':
  s=s.replace('[原报告带读候选]', '[原报告带读]')
  s=re.sub(r'^研究候选，.*\n','本页聚焦2025年发布的MiniMax‑Text‑01与MiniMax‑VL‑01：为什么把线性状态和softmax放进同一个模型，长窗口、视觉词元与运行接口又分别约束什么。\n',s,flags=re.M)
  s=s.replace('## 5. 同一篇论文，为什么能有不同的运行边界？','## 5. 同一篇论文，为什么能有不同的运行边界？ {#text-code}')
  s=s.replace('## 6. 长窗口与视觉结果分别证明什么？','## 6. 长窗口与视觉结果分别证明什么？ {#image-tokens}')
  s=s.replace('详见[代码伴读](../minimax01-code-v1/code-study.md)。','例如，两个样本交换位置时，逐词K/V和线性状态都必须随之交换；只重排其中一种，形状可能正确，内容却来自另一份历史。固定内置版本的reorder/reset遗漏了线性状态，已用随机小张量与整段重算对照。')
  s=s.replace('详见[视觉伴读](../minimax01-vision-v1/vision-study.md)。','下面把这份位置预算拆开。')
  extra='''

每个336像素图块按14像素patch得到24×24特征，再加一个CLS；固定配置选择末层并去掉CLS，两层投影把1024维变成6144维，不改变特征数。模型把局部图块拼回二维网格，按原图宽高比对称裁边；整数边距可能多保留一行/列。若保留H行W列，最终为576＋H×(W＋1)：前576来自缩略图，括号中的1来自每行的换行向量。

<MiniMaxImageBudget />

联合处理器可以先展开image标记，也可以由旧式合并路径展开。两条路径的有效嵌入已对照；但多图片少标记可能静默遗漏后面的图片，标记数、图片数与特征长度必须一起检查。完整快/慢分词器在所测标记上相同，不能只凭added_tokens附属文件的旧字符串断言实际编码错误。

这部分CPU视觉检查用分段普通注意力替代缺失的Flash内核，语言端只捕获输入张量，未执行完整VL模型。它核对排列与边界，不验证GPU性能或识图质量。文本内置实现还保留rotary_dim=64字段却实际旋转128维；没有核完权重转换器，不能从配置消费差异直接推断转换后语义质量。

'''
  s=s.replace('## 7. 怎样把这个专题变成可复做的实验？',extra+'## 7. 怎样把这个专题变成可复做的实验？')
  s=re.sub(r'，见\[研究记录\]\([^)]*\)。','，分别保留其原声明。',s)
 elif kind=='paper':
  s=re.sub(r'^研究候选稿，.*\n','原文是[MiniMax‑01 v1](https://arxiv.org/abs/2501.08313v1)。本页从因果算例读到混合架构、训练与评测口径，再与[模型专题](/zh-cn/models/minimax01)和[Lab136](/zh-cn/labs/lightning-state)对照。\n',s,flags=re.M)
  s=s.replace('## 4. 为什么还保留softmax层？','<LightningStateLab />\n\n## 4. 为什么还保留softmax层？')
  s=re.sub(r'^来源与状态：.*','来源为固定v1报告、公开配置和代码。数值程序、结果、训练扩展及来源校验值均在[Lab136](/zh-cn/labs/lightning-state)；文本缓存与视觉接口的已知边界见[模型专题](/zh-cn/models/minimax01)。',s,flags=re.M)
 else:
  para='下载[Lab136完整练习包](/labs/136-lightning-state/lightning-state-v2.zip)，解压后进入lab136目录，再运行下面的命令。可以单独查看[程序文本](/labs/136-lightning-state/run.py.txt)、[CPU结果](/labs/136-lightning-state/cpu-reference-v1.json)与[下载校验值](/labs/136-lightning-state/SHA256SUMS.txt)。\n\n'
  s=s.replace('## 1. 不下载模型，先跑一个完整算例\n\n','## 1. 不下载模型，先跑一个完整算例\n\n'+para)
  s=s.replace('## 3. 不足一块、续算和状态合成','<LightningStateLab />\n\n## 3. 不足一块、续算和状态合成')
  design=(lab/'training-design.md').read_text(encoding='utf8').split('\n',2)[2]
  design=re.sub(r'^## (\d+)\. ',r'### 6.\1 ',design,flags=re.M)
  start=s.index('## 6. 训练与资源扩展从哪里开始？');end=s.index('## 7. 看清实验的边界')
  s=s[:start]+'## 6. 训练与资源扩展从哪里开始？\n\n'+design+'\n\n完整[训练设计文本](/labs/136-lightning-state/training-design-v1.txt)、[设计配置](/labs/136-lightning-state/training-config.json)与[预算结果](/labs/136-lightning-state/resource-estimates-v1.json)也包含在练习包中。\n\n'+s[end:]
  s=s.replace('先把三个数写进状态，再看它们怎样分块计算。','先读[模型专题](/zh-cn/models/minimax01)与[原报告带读](/zh-cn/papers/minimax01)，再把三个数写进状态，看它们怎样分块计算。')
 def link(m):
  target=m.group(1)
  if re.match(r'^(https?:|#|/)',target):return m.group(0)
  path=(p.parent/target.split('#')[0]).resolve();key=str(path)
  if key in redirect:return ']('+redirect[key]+')'
  if path.is_relative_to(R/'docs'):return '](/'+path.relative_to(R/'docs').as_posix().removesuffix('.md')+')'
  raise ValueError((src,target))
 s=re.sub(r'\]\(([^)]+)\)',link,s)
 s=re.sub(r'^    (python .+)$',lambda m:'```bash\n'+m[1]+'\n```',s,flags=re.M)
 meta={'id':id,'title':title,'description':{'model':'沿线性状态、混合注意力、长窗口与视觉词元，区分架构选择和真实运行边界。','paper':'用可手算状态与信息丢失反例阅读MiniMax‑01，保留缩放、数据和长上下文评测的条件。','lab':'用精确分数检查状态与分块，严格关联历史问答响应，并设计CPU至多GPU对照。'}[kind],'kind':kind,'part':{'model':'开放权重模型的现代演进','paper':'训练过程与实验方法','lab':'开放模型与研究实验'}[kind],'order':order,'sourceChecked':'2026-10-23','prerequisites':[{'id':'course-causal-attention','title':'亲手算一次因果Attention','link':'/zh-cn/course/06-transformer/causal-attention'}],'related':[x[2] for x in specs if x[2]!=id],'sources':sources}
 if kind=='model':meta.update(family='MiniMax',versions=['MiniMax-Text-01','MiniMax-VL-01'],navTitle='MiniMax‑01')
 elif kind=='paper':meta.update(originalUrl='https://arxiv.org/abs/2501.08313v1',originalTitle='MiniMax-01: Scaling Foundation Models with Lightning Attention')
 else:meta.update(code='labs/136-lightning-state/README.md',hardware='CPU；单GPU与多GPU训练扩展设计另列',goals=['核对逐词、分块与前缀恢复','按稳定ID关联模型响应，区分控制答案与模型成绩','理解三种注意力对照与资源预算'])
 dest=R/'docs/zh-cn'/(slug+'.md');assert not dest.exists();dest.write_text('---\n'+json.dumps(meta,ensure_ascii=False,indent=2)+'\n---\n\n'+s,encoding='utf8')
for folder,text in [('models','[MiniMax‑01](./minimax01)把线性状态、softmax历史缓存与视觉位置预算放在一起，分清长窗口与找对答案。'),('papers','[MiniMax‑01带读](./minimax01)从三步状态、分块与信息丢失反例，读到长上下文训练与评测分母。'),('labs','[Lab136：线性状态与历史回答](./lightning-state)提供精确分数、严格响应关联和CPU至多GPU训练设计。')]:
 p=R/'docs/zh-cn'/folder/'index.md';b=p.read_bytes();marker=b'<ContentDirectory';i=b.find(marker);assert i!=-1;p.write_bytes(b[:i]+(text+'\n\n').encode()+b[i:])
for name in ['linear-attention-and-state','hybrid-attention']:
 p=R/'docs/zh-cn/course/09-modern-architectures'/(name+'.md');p.write_bytes(p.read_bytes()+'\n\n沿[MiniMax‑01专题](/zh-cn/models/minimax01)看70个线性层与10个softmax层怎样组合，再用[原报告带读](/zh-cn/papers/minimax01)和[Lab136](/zh-cn/labs/lightning-state)核对状态、分块与历史回答。\n'.encode())
(D/'published-assets.json').write_text(json.dumps(assets,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps({'formal_pages':3,'public_assets':len(assets),'package_bytes':62187}))
