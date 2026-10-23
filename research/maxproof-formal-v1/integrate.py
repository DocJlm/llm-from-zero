from pathlib import Path
import hashlib,json,re,zipfile,shutil
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/144-proof-population';A=R/'docs/public/labs/144-proof-population';A.mkdir(parents=True,exist_ok=False)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,value):
 with p.open('x',encoding='utf8',newline='\n') as f:f.write(value)
def once(s,old,new):
 assert s.count(old)==1,(old,s.count(old));return s.replace(old,new,1)
package=R/'research/proof-population-online-v1/lab144-online-v1.zip';package_check=json.loads((package.parent/'package-check.json').read_text(encoding='utf8'));assert sha(package)==package_check['sha256']
mapping={}
with zipfile.ZipFile(package) as z:
 manifest=json.loads(z.read('PACKAGE-MANIFEST.json'));assert len(z.namelist())==121
 for row in manifest['files']:
  data=z.read(row['path']);assert hashlib.sha256(data).hexdigest()==row['sha256']==sha(L/row['path'])
 for name in z.namelist():
  data=z.read(name);dest=name+'.txt' if Path(name).suffix in ['.py','.md','.jsonl'] else name;target=A/dest;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data);mapping[name]=dest
shutil.copyfile(package,A/'proof-population-v1.zip')
shutil.copyfile(D/'arithmetic-reference.json',A/'interactive-reference-v1.json')
shutil.copyfile(R/'docs/.vitepress/theme/utils/proof-population.mjs',A/'interactive-calculation.mjs.txt')
shutil.copyfile(R/'research/maxproof-outputs-v1/witness-check-v2.json',A/'appendix-witnesses-v2.json')
outside=json.loads((R/'research/proof-population-online-v1/outside-check.json').read_text(encoding='utf8'))
summary={'scope':'Public summary of bounded CPU execution; full machine-local paths remain in maintenance records','source_record':'research/proof-population-online-v1/outside-check.json','source_record_sha256':sha(R/'research/proof-population-online-v1/outside-check.json'),'members_verified':outside['members_verified'],'archive_sha256':outside['archive_sha256'],'commands':[{'label':r['label'],'exit_code':r['exit_code']} for r in outside['commands']],'commands_succeeded':outside['commands_succeeded'],'byte_identical_outputs':outside['byte_identical_outputs'],'byte_identical_count':outside['byte_identical_count'],'recreated_training_states':outside['recreated_training_states'],'GPU_execution':False,'neural_generation_limit':16,'model_quality_evaluation':False}
write(A/'execution-summary-v1.json',json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
write(A/'asset-map-v1.json',json.dumps(mapping,ensure_ascii=False,indent=2)+'\n')
assetfiles=sorted(p for p in A.rglob('*') if p.is_file());write(A/'SHA256SUMS.txt',''.join(sha(p)+'  '+p.relative_to(A).as_posix()+'\n' for p in assetfiles))
assets=[{'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(A.rglob('*')) if p.is_file()]
write(D/'published-assets.json',json.dumps(assets,ensure_ascii=False,indent=2)+'\n');write(D/'asset-mapping.json',json.dumps(mapping,ensure_ascii=False,indent=2)+'\n')
source=(R/'research/maxproof-outputs-v1/paper-candidate.md').read_text(encoding='utf8');_,front,body=source.split('---',2);meta=json.loads(front);meta.pop('draftState');meta.update(sourceChecked='2026-10-23',related=['lab-proof-population','paper-minimax-m1-cispo','model-minimax-m3'])
body=once(body,'M3报告称先训练生成、验证、修补三种能力，再合入发布模型；MaxProof在推理时调用这些能力。','报告称，M3先分别训练生成、验证、修补能力，再合入发布模型；MaxProof在推理时调用这些能力。')
body=once(body,'## 3. 取最低分，能解决哪一种问题','## 3. 取最低分之前，先问有没有共同盲点 {#judge-agreement}')
addition=r'''下面的四次是教学设定，不与训练管线的三个裁判混为同一处配置。为了观察共同盲点，本书另设一个混合模型：概率α进入“所有裁判共用一次结果”的状态，其余情况独立判断。全部同意才接收时：

$$
P_{\alpha}(\text{错误被接收})=\alpha p+(1-\alpha)p^k.
$$

α不是从报告或模型输出估出的相关系数。交互还允许改成严格多数接收，用来比较假接收与假拒绝的取舍。

<JudgeAgreementLab />

'''
body=once(body,'## 4. 裁判也要学会指出哪一步错了',addition+'## 4. 裁判也要学会指出哪一步错了')
body=once(body,'## 5. 修补、重写和保留档案','## 5. 修补、重写和保留档案 {#search-archive}')
body=once(body,'## 6. 读成绩时，先找分母和对照','用四份原创短证书试一次：更换裁判、只修一处错误，或改变比较括号。先选再揭示独立检查，观察分数、候选池与最终答案的区别。这里的评分与偏好都是教学规则。实际程序见[Lab144](/zh-cn/labs/proof-population)。\n\n<ProofSelectionLab />\n\n## 6. 读成绩时，先找分母和对照 {#read-scores}')
body=once(body,'若十轮全跑、每轮四父代各两子代，共有32+10×4×2=112份候选。','若十轮全跑、每轮四父代各两子代，共有32+10×4×2=112份候选。')
body=once(body,'真实token数还取决于证明、批评、摘要和上下文长度；早停、失败与重试都会改变总量。','真实token数还取决于证明、批评、摘要和上下文长度；早停、失败与重试都会改变总量。Lab144在线版把摘要改为确定的CPU结构提取，因此同条件下是112×5+9=569次模型角色请求，不能将两种计数当成同一配置的实测。')
body=once(body,'## 7. 用能自己核验的小问题学搜索','## 7. 用能自己核验的小问题学搜索 {#bounded-proofs}')
body=once(body,'## 8. 六个自查问题','可继续运行[Lab144](/zh-cn/labs/proof-population#search-and-replay)，或查看[有限见证](/labs/144-proof-population/appendix-witnesses-v2.json)与[交互独立参考](/labs/144-proof-population/interactive-reference-v1.json)。小模型短诊断、规则算例和作者比赛分数分别记账，不互相替代。\n\n## 8. 六个自查问题')
write(R/'docs/zh-cn/papers/maxproof.md','---\n'+json.dumps(meta,ensure_ascii=False,indent=2)+'\n---\n'+body)
labmeta={'id':'lab-proof-population','title':'Lab144：证明被接收，究竟通过了什么检查','description':'从候选证书、批评和局部修改，追踪选择、预算、恢复与独立验证。','kind':'lab','part':'开放模型与研究实验','order':158,'sourceChecked':'2026-10-23','prerequisites':[{'id':'paper-maxproof','title':'MaxProof候选池与最终选择','link':'/zh-cn/papers/maxproof'}],'related':['paper-maxproof','course-answer-verifiers','paper-minimax-m1-cispo'],'sources':meta['sources'],'code':'labs/144-proof-population/README.md','hardware':'标准库CPU；可选PyTorch；完整CPU至8GPU设计及实现边界','goals':['区分步骤正确、裁判接收和最终选择','验证局部PATCH与数据划分','核对预算、断点恢复和无模型回放']}
lab=(D/'lab-body.md').read_text(encoding='utf8');design=(L/'training-design.md').read_text(encoding='utf8');design=design[design.index('## 1.'):].replace('## ','### ')
design=re.sub(r'\n当前方法研究、报告71页文字阅读[\s\S]*$', '\n按上述设计扩展时，分别保存方法假设、实现入口与实际运行范围。完整训练与GPU设计不构成已执行结果；公开包中的短诊断只支持对应的有限合同。\n',design)
design=design.replace('完整命令见neural/README.md第4节。','完整命令见包内neural/README.md第4节。').replace('命令分别见neural/README.md与neural/ONLINE.md。','命令分别见包内neural/README.md与neural/ONLINE.md。')
design=design.replace('报告形状无早停且父代足够时C=112，四候选单淘汰三场三票，总681角色调用；该数不包含隐藏重试，也不是费用。','含每候选一次模型摘要的假设下，C=112时总681角色调用。在线实验采用CPU结构摘要，同条件下569次模型请求；这些数都不包含隐藏重试，不是费用。')
lab=once(lab,'<!-- FULL_DESIGN -->',design.strip());write(R/'docs/zh-cn/labs/proof-population.md','---\n'+json.dumps(labmeta,ensure_ascii=False,indent=2)+'\n---\n\n'+lab)
p=R/'docs/.vitepress/theme/index.js';s=p.read_bytes().decode();nl='\r\n' if '\r\n' in s else '\n';anchor="import AffineDensityLab from './components/AffineDensityLab.vue'";s=once(s,anchor,anchor+nl+"import JudgeAgreementLab from './components/JudgeAgreementLab.vue'"+nl+"import ProofSelectionLab from './components/ProofSelectionLab.vue'");anchor="    app.component('AffineDensityLab', AffineDensityLab)";s=once(s,anchor,anchor+nl+"    app.component('JudgeAgreementLab', JudgeAgreementLab)"+nl+"    app.component('ProofSelectionLab', ProofSelectionLab)");p.write_bytes(s.encode())
notes={'papers/index.md':'[MaxProof带读](./maxproof)从共同盲点和局部修补，追到候选池、比较括号与最终选择。','labs/index.md':'[Lab144：证明候选与独立检查](./proof-population)记录每步证书、裁判分数、真实token预算、恢复与回放。','models/minimax-m3.md':'[MaxProof带读](/zh-cn/papers/maxproof)继续拆开M3证明能力训练与推理时搜索；[Lab144](/zh-cn/labs/proof-population)把作者分数、规则算例和短模型诊断分开核对。','papers/minimax-m1-cispo.md':'继续读[MaxProof](/zh-cn/papers/maxproof)，观察CISPO遇到长证明与生成式裁判时，错误定位、保守聚合和std过滤各自依赖什么假设。','course/11-reinforcement/answer-verifiers.md':'[MaxProof带读](/zh-cn/papers/maxproof#judge-agreement)用共同盲点说明重复判断为何未必独立；[Lab144](/zh-cn/labs/proof-population#selection)将裁判接收与精确证书核验分开。'}
insertions=[]
for name,note in notes.items():
 p=R/'docs/zh-cn'/name;before=p.read_bytes();s=before.decode();match=re.search(r'\r?\n<ContentDirectory' if name.endswith('/index.md') else r'\r?\n## 8\.',s);assert match,name;nl='\r\n' if match.group().startswith('\r') else '\n';addition=nl+note+nl;s=s[:match.start()]+addition+s[match.start():];p.write_bytes(s.encode());assert s.replace(addition,'',1).encode()==before;insertions.append({'path':p.relative_to(R).as_posix(),'addition':addition,'old_sha256':hashlib.sha256(before).hexdigest()})
write(D/'backlink-insertions.json',json.dumps(insertions,ensure_ascii=False,indent=2)+'\n');print({'new_pages':2,'widgets':2,'assets':len(assets),'checksums':len(assets)-1})
