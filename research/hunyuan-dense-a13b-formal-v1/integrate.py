from pathlib import Path
import json,re,hashlib,zipfile,shutil
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;P=R/'research/mode-boundaries-lab-v1';L=R/'labs/146-mode-boundaries';A=R/'docs/public/labs/146-mode-boundaries'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,s):
 with p.open('x',encoding='utf8',newline='\n') as f:f.write(s)
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)}
def once(s,a,b):assert s.count(a)==1,(a,s.count(a));return s.replace(a,b,1)
assert not A.exists() or not any(A.iterdir());A.mkdir(parents=True,exist_ok=True);pack=read(P/'package-manifest-v2.json');archive=R/pack['archive'];assert sha(archive)==pack['sha256'];mapping={}
with zipfile.ZipFile(archive) as z:
 assert len(z.namelist())==68 and z.testzip() is None
 for row in pack['members']:
  name=row['name'];assert '..' not in Path(name).parts and not Path(name).is_absolute()
  zipped=name;data=z.read(zipped);assert hashlib.sha256(data).hexdigest()==row['sha256']==sha(L/name)
  dest=name+'.txt' if Path(name).suffix in ['.py','.md','.jsonl'] else name
  target=A/dest;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data);mapping[name]=dest
shutil.copyfile(archive,A/'mode-boundaries-v2.zip');shutil.copyfile(D/'interactive-reference.json',A/'interactive-reference.json');shutil.copyfile(R/'docs/.vitepress/theme/utils/mode-boundaries.mjs',A/'interactive-calculation.mjs.txt')
summary={'scope':'Original Lab146 short CPU runs; no original model weights or capability reproduction','parameters':732544,'longest_continuous_training_updates':6,'requests':12,'worlds_in_short_generation':1,'generated_tokens':143,'correct':0,'parseable':0,'training_6_vs_2_plus_4_payload_exact':True,'generation_pause13_resume143_payload_and_output_exact':True,'data_v2_unique_initial_quadruples':1024,'v1_data_retired_due_to_overlap':True,'data_checks':{'base_cross_split_groups':0,'normalized_cross_split_prompts':0},'portable_commands':11,'portable_expected_refusals':1,'portable_identical_files':13,'portable_training_payload_exact':True,'full_training_GPU_executed':False,'package_sha256':sha(archive),'lab_acceptance_sha256':sha(R/'research/mode-boundaries-lab-acceptance-v1.json')}
write(A/'execution-summary.json',json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
write(A/'asset-map.json',json.dumps(mapping,ensure_ascii=False,indent=2)+'\n')
write(A/'SHA256SUMS.txt',''.join(sha(p)+'  '+p.relative_to(A).as_posix()+'\n' for p in sorted(A.rglob('*')) if p.is_file()))
write(D/'published-assets.json',json.dumps([rec(p) for p in sorted(A.rglob('*')) if p.is_file()],ensure_ascii=False,indent=2)+'\n')
sources=[{'title':'0124固定发布仓库','url':'https://github.com/Tencent-Hunyuan/Tencent-Hunyuan-7B-0124/tree/e79ba85e925e2d6ee7c8ffe4ca3228979af37645','version':'一月发布与后续修改分开；未下载原模型权重'}, {'title':'七月Dense固定发布仓库','url':'https://github.com/Tencent-Hunyuan/Hunyuan-7B/tree/49c25a00ec7e9cd57b9914408eecad9754c77462','version':'采用README、模板、分词与语言代码；14个当前/历史配置独立固定'}, {'title':'A13B固定技术报告与源码','url':'https://github.com/Tencent-Hunyuan/Hunyuan-A13B/tree/2798f3c8b6a69e0ce93950b0d2417203cf950fa0','version':'GitHub报告14页全文/6原页；采用源码通读与已读基底差异映射'}, {'title':'A13B arXiv v1','url':'https://arxiv.org/abs/2609.27284v1','version':'14页与GitHub版对齐，实际读全部10差异块及2原页；不重复计全文'}, {'title':'Transformers 4.57.3原生混元实现','url':'https://github.com/huggingface/transformers/tree/v4.57.3/src/transformers/models','version':'采用hunyuan_v1_dense/hunyuan_v1_moe代码与相关位置/分词接口；非完整框架通读'}]
prereq=[{'id':'course-mixture-of-experts','title':'MoE路由、容量与参数账','link':'/zh-cn/course/09-modern-architectures/mixture-of-experts'},{'id':'course-causal-attention','title':'因果注意力与历史缓存','link':'/zh-cn/course/06-transformer/causal-attention'}]
slugs=['models/hunyuan-dense','models/hunyuan-a13b','papers/hunyuan-a13b','labs/mode-boundaries'];ids=['model-hunyuan-dense','model-hunyuan-a13b','paper-hunyuan-a13b','lab-mode-boundaries']
for i,(slug,candidate,order) in enumerate(zip(slugs,['dense-candidate.md','a13b-candidate.md','paper-candidate.md','lab-candidate.md'],[141,142,147,160])):
 body=(P/candidate).read_text(encoding='utf8');body=re.sub(r'\n> [^\n]+\n','\n',body,count=1)
 body=body.replace('[Lab146候选](lab-candidate.md)','[Lab146](/zh-cn/labs/mode-boundaries)').replace('[完整训练设计](experiment-design.md)','[完整训练设计](/zh-cn/labs/mode-boundaries#full-design)').replace('[training-design.md](experiment-design.md)','[完整训练设计](#full-design)').replace('[SOURCES.md](../../labs/146-mode-boundaries/SOURCES.md)','[来源与原创改动](/labs/146-mode-boundaries/SOURCES.md.txt)')
 body=body.replace('具体HF revisions、历史树、字段矩阵与实际检查见本批研究记录；模板检查没有实例化分词器或运行模型。','[14份固定身份与形状](/labs/146-mode-boundaries/source-contracts.json)记录各HF revision与配置校验值。模板渲染检查只比较字符串；后续真实分词与随机小模型诊断另有独立范围。')
 body=body.replace('具体模板、版本映射和算例范围见本批台账；没有加载原模型权重。','[固定身份与形状](/labs/146-mode-boundaries/source-contracts.json)和[原创运行摘要](/labs/146-mode-boundaries/execution-summary.json)可分别核对；没有加载原模型权重。')
 body=body.replace('14份配置/模板的SHA、表格转录、对齐差异和运行范围保存在两批研究台账；本批新增源码与CPU证据，未重计原报告通读。','[14份固定身份](/labs/146-mode-boundaries/source-contracts.json)与[原创实验运行摘要](/labs/146-mode-boundaries/execution-summary.json)分别保留版本和执行口径。报告版本对齐不重复计为新的全文阅读。')
 body=body.replace('小模型将显式允许','小模型显式允许').replace('Lab146会把辅助系数','Lab146把辅助系数').replace('详见Dense候选的两个底数式','详见[Dense专题的位置边界](/zh-cn/models/hunyuan-dense#position-boundary)').replace('格式闭合和工具样式等维度分开','格式闭合等维度分开')
 title=body.splitlines()[0][2:];kind=['model','model','paper','lab'][i]
 meta={'id':ids[i],'title':title,'description':['从0124到七月Dense，检查版本身份、显式头维、缓存和模板模式。','沿64选8、训练阶段和快慢模式，分清参数、预算与评测分母。','对齐两个报告版本，从图表和源码检查输入边界、数值与未知条件。','用原创整数世界检查模式输入、严格解析、无丢弃路由、恢复与独立评分。'][i],'kind':kind,'part':'开放模型与研究实验' if kind=='lab' else '架构与系统' if kind=='paper' else '稀疏专家与长上下文','order':order,'sourceChecked':'2026-10-24','prerequisites':prereq,'related':[x for x in ids if x!=ids[i]]+['model-hunyuan-large'],'sources':sources}
 if kind=='model':meta.update(family='Hunyuan',versions=['Dense 0124','Dense 2025-07'] if i==0 else ['A13B 2025'],navTitle='混元Dense版本与模式' if i==0 else '混元A13B多专家与模式')
 if kind=='paper':meta.update(originalTitle='Hunyuan-A13B Technical Report',originalUrl=sources[3]['url'])
 if kind=='lab':meta.update(code='labs/146-mode-boundaries/README.md',hardware='标准库CPU；可选PyTorch单CPU/CUDA；2/4/8GPU完整扩展设计',goals=['把模式指令、用户文字、可信预填和新输出分开','核显式头维、逐层缓存、因果路由与辅助损失','对真实失败输出独立计分，验证训练和生成中途恢复'])
 intro='先读[MoE主线](/zh-cn/course/09-modern-architectures/mixture-of-experts)与[因果注意力](/zh-cn/course/06-transformer/causal-attention)。本组互链：[Dense版本](/zh-cn/models/hunyuan-dense)、[A13B专题](/zh-cn/models/hunyuan-a13b)、[原文带读](/zh-cn/papers/hunyuan-a13b)、[Lab146](/zh-cn/labs/mode-boundaries)。\n\n'
 body=body.replace(body.splitlines()[0]+'\n',body.splitlines()[0]+'\n\n'+intro,1)
 if i==0:
  body=once(body,'## 3. 参数小了，历史缓存为什么仍然大','<HeadGeometryLab />\n\n## 3. 参数小了，历史缓存为什么仍然大 {#position-boundary}')
  body=once(body,'## 6. 看尺寸成绩时，保留不单调的行','下面把题面的引用、程序预填和新输出分开。拖动输出词元数，观察“有一个9”和“可接受的答案”何时不同。\n\n<ModeBoundaryLab />\n\n## 6. 看尺寸成绩时，保留不单调的行')
 elif i==1:
  body=once(body,'## 5. 总参数、选中参数和KV是三笔账','<ModeBoundaryLab />\n\n## 5. 总参数、选中参数和KV是三笔账 {#parameter-and-cache}')
  body=once(body,'## 6. 沿表格看优势，也保留反例','<HeadGeometryLab />\n\n## 6. 沿表格看优势，也保留反例')
 elif i==2:
  body=once(body,'## 6. 先数可比行，再数赢了几行','这个受控例子只验证解析规则；格式失败仍留在分母中，闭合但错误的答案也不得分。\n\n<ModeBoundaryLab />\n\n## 6. 先数可比行，再数赢了几行')
  body=once(body,'## 8. 六个自查问题','再用同一长度分别代入实际头维，检查资源算式是否偷换了形状。\n\n<HeadGeometryLab />\n\n## 8. 六个自查问题')
 else:
  body=once(body,'## 1. 先看一道有明确答案的题','## 1. 先看一道有明确答案的题 {#download-and-start}')
  body=once(body,'只需Python标准库就能生成数据','[下载完整Lab146 v2实验包](/labs/146-mode-boundaries/mode-boundaries-v2.zip)，解压到新建的`146-mode-boundaries`目录，再进入该目录。也可直接看[原始说明](/labs/146-mode-boundaries/README.md.txt)、[源码](/labs/146-mode-boundaries/model.py.txt)、[逐文件SHA](/labs/146-mode-boundaries/SHA256SUMS.txt)与[真实冻结评分](/labs/146-mode-boundaries/score-v2/results.json)。\n\n只需Python标准库就能生成数据')
  body=once(body,'## 4. 小模型把哪些规则写死了','<ModeBoundaryLab />\n\n## 4. 小模型把哪些规则写死了 {#model-contract}')
  body=once(body,'## 5. 用短训练验证恢复，不替完整训练报成绩','<HeadGeometryLab />\n\n## 5. 用短训练验证恢复，不替完整训练报成绩 {#training-recovery}')
  body=once(body,'## 6. 冻结参数后，把失败也写进输出','## 6. 冻结参数后，把失败也写进输出 {#generation-score}')
  body=once(body,'## 7. 资源先拆项，再谈多卡','## 7. 资源先拆项，再谈多卡 {#full-design}')
  design=(L/'training-design.md').read_text(encoding='utf8');design=design[design.index('## 1.'):].replace('## ','### ').replace('正式页/交互/下载集成待续','可从本页互链阅读模型专题与原文带读').replace('当前计划P=732544','当前实现P=732544')
  body=once(body,'## 8. 六个自查问题',design+'\n\n[运行摘要](/labs/146-mode-boundaries/execution-summary.json)保留短检查与完整训练的区别；两个交互另附[逐状态参考](/labs/146-mode-boundaries/interactive-reference.json)和[计算源码](/labs/146-mode-boundaries/interactive-calculation.mjs.txt)。\n\n## 8. 六个自查问题')
 write(R/('docs/zh-cn/'+slug+'.md'),'---\n'+json.dumps(meta,ensure_ascii=False,indent=2)+'\n---\n\n'+body)
p=R/'docs/.vitepress/theme/index.js';s=p.read_bytes().decode();nl='\r\n' if '\r\n' in s else '\n'
s=once(s,"import KVStorageLab from './components/KVStorageLab.vue'","import KVStorageLab from './components/KVStorageLab.vue'"+nl+"import HeadGeometryLab from './components/HeadGeometryLab.vue'"+nl+"import ModeBoundaryLab from './components/ModeBoundaryLab.vue'")
s=once(s,"    app.component('KVStorageLab', KVStorageLab)","    app.component('KVStorageLab', KVStorageLab)"+nl+"    app.component('HeadGeometryLab', HeadGeometryLab)"+nl+"    app.component('ModeBoundaryLab', ModeBoundaryLab)");p.write_bytes(s.encode())
notes={'models/index.md':'[混元Dense](/zh-cn/models/hunyuan-dense)核对同名版本与显式头维；[A13B](/zh-cn/models/hunyuan-a13b)继续比较64选8、快慢模式与完整参数账。','papers/index.md':'[A13B带读](/zh-cn/papers/hunyuan-a13b)把报告版本、训练阶段、模式边界和表格分母逐项对齐。','labs/index.md':'[Lab146：同题两种输出](/zh-cn/labs/mode-boundaries)提供原创整数世界、严格协议、小模型与训练/生成恢复实验。','models/hunyuan-large.md':'继续读[Dense版本与头维](/zh-cn/models/hunyuan-dense)及[A13B的64选8](/zh-cn/models/hunyuan-a13b)，不要把不同发布时间与入口的形状、路由和模板混为一套规则。','course/09-modern-architectures/mixture-of-experts.md':'[A13B专题](/zh-cn/models/hunyuan-a13b)进一步比较无丢弃TopK与依赖整组容量的分配；[Lab146](/zh-cn/labs/mode-boundaries#model-contract)给出原创因果路由和辅助损失检查。','course/06-transformer/causal-attention.md':'[Dense显式头维交互](/zh-cn/models/hunyuan-dense#position-boundary)检查Q投影与KV形状为何不总由隐藏宽度均分；[Lab146](/zh-cn/labs/mode-boundaries#training-recovery)继续验证请求绑定与缓存恢复。'}
insertions=[]
for name,note in notes.items():
 p=R/'docs/zh-cn'/name;before=p.read_bytes();s=before.decode();m=re.search(r'\r?\n<ContentDirectory' if name.endswith('/index.md') else r'\r?\n## 8\.',s);assert m,name;nl='\r\n' if m.group().startswith('\r') else '\n';add=nl+note+nl;s=s[:m.start()]+add+s[m.start():];assert s.replace(add,'',1).encode()==before;p.write_bytes(s.encode());insertions.append({'path':p.relative_to(R).as_posix(),'addition':add,'old_sha256':hashlib.sha256(before).hexdigest()})
write(D/'backlink-insertions.json',json.dumps(insertions,ensure_ascii=False,indent=2)+'\n');print({'pages':4,'widgets':2,'assets':len([p for p in A.rglob('*') if p.is_file()])})
