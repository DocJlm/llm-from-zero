from pathlib import Path,PurePosixPath
import json,re,hashlib,zipfile,shutil
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;P=R/'research/index-reuse-recovery-v1';L=R/'labs/149-index-reuse';A=R/'docs/public/labs/149-index-reuse'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,s):
 with p.open('x',encoding='utf8',newline='\n') as f:f.write(s)
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)}
pack=read(P/'package-complete-v1.json');archive=R/pack['archive']['path'];assert sha(archive)==pack['archive']['sha256'];A.mkdir(parents=True,exist_ok=False);mapping={}
with zipfile.ZipFile(archive) as z:
 assert len(z.namelist())==119 and z.testzip() is None
 for row in pack['members']:
  member=PurePosixPath(row['member']);assert member.parts[0]=='149-index-reuse' and '..' not in member.parts and not member.is_absolute();name=PurePosixPath(*member.parts[1:]);data=z.read(row['member']);assert hashlib.sha256(data).hexdigest()==row['sha256']==sha(R/row['path']);assert '.pt' not in name.name
  dest=str(name)+'.txt' if name.suffix in ['.py','.md','.jsonl','.log'] else str(name);target=A/dest;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data);mapping[name.as_posix()]=dest
shutil.copyfile(archive,A/'index-reuse-v1.zip');shutil.copyfile(D/'interactive-reference.json',A/'interactive-reference.json');shutil.copyfile(R/'docs/.vitepress/theme/utils/hy4-paths.mjs',A/'interactive-calculation.mjs.txt');shutil.copyfile(R/'LICENSE.md',A/'BOOK-LICENSE.md.txt');(A/'references').mkdir()
for name in ['benchmark-conditions.json','benchmarks-transcribed.json']:shutil.copyfile(R/'research/hunyuan-hy4-primary-v1'/name,A/'references'/name)
shutil.copyfile(P/'run-summary.json',A/'references/run-summary.json');shutil.copyfile(P/'greedy-recovery-v2.json',A/'references/greedy-recovery-v2.json')
write(A/'asset-map.json',json.dumps(mapping,ensure_ascii=False,indent=2)+'\n');write(A/'SHA256SUMS.txt',''.join(sha(p)+'  '+p.relative_to(A).as_posix()+'\n' for p in sorted(A.rglob('*')) if p.is_file()));write(D/'published-assets.json',json.dumps([rec(p) for p in sorted(A.rglob('*')) if p.is_file()],ensure_ascii=False,indent=2)+'\n')
sources=[{'title':'Hy4 preview固定发布说明','url':'https://github.com/Tencent-Hunyuan/Hy4-preview/tree/509799be8cc7bfeb63353e7322b2daddf7f73a28','version':'2026-08-28发布材料；中英卡、采用图与提示文本分别登记'}, {'title':'Hy4官方发布文章','url':'https://hy.tencent.com/research/hy4-preview','version':'发布正文和采用图表；科学案例是作者报告'}, {'title':'Hy4 BF16固定配置与模板','url':'https://huggingface.co/tencent/Hy4-preview/tree/705d81ee51566a186d645b74c974d642ef2828fe','version':'主模型、词表、模板与MTP计数范围分开'}, {'title':'Hy4 FP8固定配置与模板','url':'https://huggingface.co/tencent/Hy4-preview-FP8/tree/4215ec29de873a998e849cee902654490c7ff4d1','version':'MXFP8与排除项；模板末尾重试条件有差异'}, {'title':'Transformers固定Hy4实现','url':'https://github.com/huggingface/transformers/blob/50e35cc0ca18ec19b80653690de553e6decf74f5/src/transformers/models/hy_v4/modeling_hy_v4.py','version':'主干全读，缓存/损失/映射按采用范围；小张量CPU适配不等于原生完整框架'}, {'title':'IndexCache原报告','url':'https://arxiv.org/abs/2603.12201','version':'沿用既有完整阅读；区分训练无关与训练感知的索引复用'}]
catalog=read(R/'docs/.vitepress/theme/data/catalog.json');prereq=[{k:p[k] for k in ['id','title','link']} for p in catalog if p['id'] in ['course-causal-attention','course-latent-attention']];assert len(prereq)==2
slugs=['models/hunyuan-hy4','papers/hunyuan-hy4','labs/index-reuse'];ids=['model-hunyuan-hy4','paper-hunyuan-hy4','lab-index-reuse'];descriptions=['区分压缩KV、稀疏选址与四流残差，沿固定源码核对Hy4的结构与协议。','把模型卡、MLA配置、索引复用、四流算子与评测脚注放回各自证据范围。','用跨册档案任务拆开选址和读值，检查完整训练状态、生成恢复及独立评分。']
intro='从[因果Attention](/zh-cn/course/06-transformer/causal-attention)与[MLA主线](/zh-cn/course/09-modern-architectures/latent-attention)进入本组：[Hy4专题](/zh-cn/models/hunyuan-hy4)、[原文带读](/zh-cn/papers/hunyuan-hy4)、[Lab149](/zh-cn/labs/index-reuse)。\n\n'
replacements={'../../docs/zh-cn/models/hunyuan-hy3.md':'/zh-cn/models/hunyuan-hy3','../../docs/zh-cn/labs/rule-drafts.md':'/zh-cn/labs/rule-drafts','../../labs/149-index-reuse/README.md':'/zh-cn/labs/index-reuse','paper-candidate.md':'/zh-cn/papers/hunyuan-hy4','model-candidate.md':'/zh-cn/models/hunyuan-hy4','experiment-design.md':'/zh-cn/labs/index-reuse#full-design','training-design.md':'/zh-cn/labs/index-reuse#full-design','SOURCES.md':'/labs/149-index-reuse/SOURCES.md.txt','../hunyuan-hy4-primary-v1/benchmark-conditions.json':'/labs/149-index-reuse/references/benchmark-conditions.json','../hunyuan-hy4-primary-v1/benchmarks-transcribed.json':'/labs/149-index-reuse/references/benchmarks-transcribed.json'}
for i,slug in enumerate(slugs):
 body=(D/['model-candidate.md','paper-candidate.md'][i]).read_text(encoding='utf8') if i<2 else (L/'README.md').read_text(encoding='utf8');body=re.sub(r'(?m)^> [^\n]*\n','',body,count=1)
 for a,b in replacements.items():body=body.replace(']('+a+')',']('+b+')')
 body=body.replace('本批带读','原文带读').replace('本次固定[GitHub','本篇使用固定[GitHub').replace('本次完整读完，不能以“字段太长”跳过。','也应逐项核对，不能只记一个总数。').replace('本次沿用，不给相同PDF第二份通读计数。','此处沿用已有阅读，继续追踪Hy4中的具体计算对象。').replace('本次加载真实tokenizer.json','对真实tokenizer.json的加载检查').replace('本次有限检查','固定模板检查').replace('本次短训练','这次短训练')
 if i==0:
  body=body.replace('## 5. 四路残差怎样理解到合适的深度','先把每条记录缩成一张卡，观察同一份位置清单在不同层读出不同结果。\n\n<Hy4IndexPathLab />\n\n## 5. 四路残差怎样理解到合适的深度')
  body=body.replace('## 6. 上下文变长后，工具消息更需要准确关联','下面的标量例子保留动态读门、写门和恒等旁路，逐个改变偏置观察变化。\n\n<Hy4FourStreamsLab />\n\n## 6. 上下文变长后，工具消息更需要准确关联')
  body=body.replace('完整状态恢复成功不等于模型学会档案推理。','完整状态恢复成功不等于模型学会档案推理。交互的指定矩阵与所有参数组合见[独立计算对照](/labs/149-index-reuse/interactive-reference.json)。')
 elif i==1:
  body=body.replace('## 4. 四路信息不是四倍模型','把每一层所需的位置与实际沿用的位置并排核对，再回到论文中的质量与效率消融。\n\n<Hy4IndexPathLab />\n\n## 4. 四路信息不是四倍模型')
  body=body.replace('## 5. 沿一条消息追踪模板，而不是只看聊天示例','用下面的受控标量例子检查：如果读门各自增加，读入总和会不会仍然等于1？\n\n<Hy4FourStreamsLab />\n\n## 5. 沿一条消息追踪模板，而不是只看聊天示例')
  body=body.replace('下一步按[采用清单](adoption-next.md)进入具体算子，再执行[原创实验设计](/zh-cn/labs/index-reuse#full-design)。','下一步到[Lab149](/zh-cn/labs/index-reuse)逐条检查生成恢复与失败评分，再按[完整实验设计](/zh-cn/labs/index-reuse#full-design)比较四组模型。')
 else:
  body=body.replace('## 4. 模型怎样先选址再读值','## 4. 模型怎样先选址再读值 {#model-contract}')
  body=body.replace('## 5. 用六条命令重做核心检查','先在记录卡上检查选址，再在标量例子中检查读写门；二者只展示机制，不预测训练成绩。\n\n<Hy4IndexPathLab />\n\n<Hy4FourStreamsLab />\n\n## 5. 下载并重做完整流程 {#download}')
  body=body.replace('在有CPU版PyTorch的Python环境中进入本目录。','[下载完整Lab149实验包](/labs/149-index-reuse/index-reuse-v1.zip)（119个文件，含代码、数据与真实运行记录）。下载后解压，进入`149-index-reuse`目录。\n\n[源码与采用范围](/labs/149-index-reuse/SOURCES.md.txt) · [实验许可](/labs/149-index-reuse/LICENSE.md.txt) · [校验值](/labs/149-index-reuse/SHA256SUMS.txt) · [交互计算源码](/labs/149-index-reuse/interactive-calculation.mjs.txt) · [独立计算对照](/labs/149-index-reuse/interactive-reference.json)。\n\n在有CPU版PyTorch的Python环境中进入这个目录。')
  body=body.replace('## 6. 缓存为什么要有所有者','## 6. 已提交的词元怎样恢复 {#committed-recovery}')
  body=body.replace('11个评分控制使用明确的合成输出','可查看[真实逐请求评分](/labs/149-index-reuse/score-greedy-v1/scores.json)、[训练恢复检查](/labs/149-index-reuse/training-check-v1/results.json)、[随机恢复检查](/labs/149-index-reuse/generation-check-v1/results.json)与[贪心恢复检查](/labs/149-index-reuse/references/greedy-recovery-v2.json)。\n\n11个评分控制使用明确的合成输出')
  design=(P/'experiment-design.md').read_text(encoding='utf8');design=design[design.index('## 1.'):].replace('## ','### ')
  for a,b in replacements.items():design=design.replace(']('+a+')',']('+b+')')
  design=design.replace('采用源码的具体缺口见[下一步清单](adoption-next.md)。完整实验设计不等于已实现，短CPU检查不等于完整学习，私有推送不等于整书验收。Hy4正式页面、混元其他语言/多模态、其他家族、Datawhale真实通读及整书公开发布仍属于总Goal。','可先核对[固定源码采用范围](/labs/149-index-reuse/SOURCES.md.txt)，再执行四组学习计划。完整CPU流程已经实现；当前六步诊断只验证流程，1000步×三seed、多GPU、质量与速度对照仍待按计划实际运行。')
  body=body.replace('## 8. 自查与下一步','<a id="full-design"></a>\n\n下面列出完整学习与CPU至八卡的实验设计，所有未执行结果保持为空。\n\n'+design.strip()+'\n\n## 8. 自查与下一步')
  write(D/'lab-body.md',body)
 title=body.splitlines()[0][2:];body=body.replace(body.splitlines()[0]+'\n',body.splitlines()[0]+'\n\n'+intro,1);kind=['model','paper','lab'][i]
 meta={'id':ids[i],'title':title,'description':descriptions[i],'kind':kind,'part':'开放模型与研究实验' if kind=='lab' else '架构与系统' if kind=='paper' else '稀疏专家与长上下文','order':[146,150,163][i],'sourceChecked':'2026-10-24','prerequisites':prereq,'related':[x for x in ids if x!=ids[i]]+['model-hunyuan-hy3','lab-rule-drafts'],'sources':sources}
 if kind=='model':meta.update(family='Hunyuan',versions=['Hy4-preview 2026-08'],navTitle='混元Hy4选址与四流')
 if kind=='paper':meta.update(originalTitle='Hy4 preview release materials and adopted implementation',originalUrl='https://hy.tencent.com/research/hy4-preview')
 if kind=='lab':meta.update(code='labs/149-index-reuse/README.md',hardware='标准库CPU；PyTorch CPU参考；单至8GPU完整扩展设计',goals=['区分共享位置与本层KV/读值','核对四流sigmoid读写与恒等旁路','验证完整训练及已提交词元恢复，独立保留失败分母'])
 write(R/('docs/zh-cn/'+slug+'.md'),'---\n'+json.dumps(meta,ensure_ascii=False,indent=2)+'\n---\n\n'+body)
notes={'models/index.md':'[Hy4选址与四流](/zh-cn/models/hunyuan-hy4)把压缩KV、稀疏选址、跨层位置复用和残差流拆开，说明哪些开销仍然存在。','papers/index.md':'[Hy4原文带读](/zh-cn/papers/hunyuan-hy4)沿固定配置、主干实现、模板与评测脚注逐项核对，不用一张总表代替消融。','labs/index.md':'[Lab149](/zh-cn/labs/index-reuse)用跨册档案比较选址复用与四路残差，提供完整CPU训练、生成恢复和独立评分。','models/hunyuan-hy3.md':'继续读[Hy4专题](/zh-cn/models/hunyuan-hy4)，区分MLA压缩、跨层选址复用与四流残差；再用[Lab149](/zh-cn/labs/index-reuse)核对实际读值与状态恢复。','labs/rule-drafts.md':'[Lab149](/zh-cn/labs/index-reuse#committed-recovery)回到普通生成，把每个已提交词元、当前选址与末步logits绑定，比较位置复用与四流更新。','course/06-transformer/causal-attention.md':'在[Hy4选址交互](/zh-cn/models/hunyuan-hy4)中，只读有效因果位置，并把没有值向量的sink放回softmax分母；[Lab149](/zh-cn/labs/index-reuse#model-contract)给出完整小模型合同。','course/09-modern-architectures/latent-attention.md':'[Hy4专题](/zh-cn/models/hunyuan-hy4)把压缩KV和稀疏选址分别计数：S层沿用位置清单，但仍保留自己的主KV；[Lab149](/zh-cn/labs/index-reuse)可检查这个区别。'}
insertions=[]
for name,note in notes.items():
 p=R/'docs/zh-cn'/name;before=p.read_bytes();s=before.decode();matches=list(re.finditer(r'\r?\n<ContentDirectory' if name.endswith('/index.md') else r'\r?\n## [^\n]+',s));assert matches,name;m=matches[0] if name.endswith('/index.md') else matches[-1];nl='\r\n' if m.group().startswith('\r') else '\n';addition=nl+note+nl;s=s[:m.start()]+addition+s[m.start():];assert s.replace(addition,'',1).encode()==before;p.write_bytes(s.encode());insertions.append({'path':p.relative_to(R).as_posix(),'addition':addition,'old_sha256':hashlib.sha256(before).hexdigest()})
write(D/'backlink-insertions.json',json.dumps(insertions,ensure_ascii=False,indent=2)+'\n')
p=R/'docs/.vitepress/theme/index.js';s=p.read_bytes().decode();s=s.replace("import DraftVerificationLab from './components/DraftVerificationLab.vue'","import DraftVerificationLab from './components/DraftVerificationLab.vue'\nimport Hy4IndexPathLab from './components/Hy4IndexPathLab.vue'\nimport Hy4FourStreamsLab from './components/Hy4FourStreamsLab.vue'",1);s=s.replace("    app.component('DraftVerificationLab', DraftVerificationLab)","    app.component('DraftVerificationLab', DraftVerificationLab)\n    app.component('Hy4IndexPathLab', Hy4IndexPathLab)\n    app.component('Hy4FourStreamsLab', Hy4FourStreamsLab)",1);assert s.count("app.component('Hy4IndexPathLab'")==1;p.write_bytes(s.encode())
print({'pages':3,'widgets':2,'backlinks':len(insertions),'assets':len([p for p in A.rglob('*') if p.is_file()]),'formal_target_content':333})
