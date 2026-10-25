from pathlib import Path
import json,re,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;C=R/'research/hunyuan-mt-code-v1/candidates'
slugs=['models/hunyuan-mt','papers/hunyuan-mt1','papers/hy-mt15','papers/hy-mt2','labs/reservation-translation']
ids=['model-hunyuan-mt','paper-hunyuan-mt1','paper-hy-mt15','paper-hy-mt2','lab-reservation-translation']
sources=[{'title':'Hunyuan-MT v2','url':'https://arxiv.org/abs/2509.05209v2','version':'固定报告版本，三阶段奖励及候选融合范围分列'},
 {'title':'HY-MT1.5 v1','url':'https://arxiv.org/abs/2512.24092v1','version':'固定报告版本，训练路径、反向KL与原表范围'},
 {'title':'Hy-MT2 v2','url':'https://arxiv.org/abs/2605.22064v2','version':'固定报告版本，语言组教师、两方向KL与量化'},
 {'title':'WMT25官方总结','url':'https://aclanthology.org/2025.wmt-1.22/','version':'采用官方自动榜、人评、方向和领先簇口径'},
 {'title':'Shy-hunyuan-MT比赛系统','url':'https://aclanthology.org/2025.wmt-1.36/','version':'比赛设置与公开技术报告分开'},
 {'title':'Hy-MT2固定源码','url':'https://github.com/Tencent-Hunyuan/Hy-MT2/tree/ff1903ecaa724e10951a23c16817a2413c752b35','version':'实际采用范围：评分、SFT目标mask、模板及配置；不称完整FCPT实现'}]
pages=[]
for i,name in enumerate(['hunyuan-mt','hunyuan-mt1','hy-mt15','hy-mt2']):
 text=(C/(name+'.md')).read_text('utf8');text=re.sub(r'^---\n.*?\n---\n\n','',text,count=1,flags=re.S)
 for n,s in zip(['hunyuan-mt','hunyuan-mt1','hy-mt15','hy-mt2'],slugs):text=text.replace('('+n+'.md)','(/zh-cn/'+s+')')
 text=text.replace('(../experiment-design.md)','(/zh-cn/labs/reservation-translation)').replace('<details>','<details class="check-question">')
 if i==0:
  start=text.index('CPU小模型用于观察学习和验证恢复机制；');end=text.index('\n\n## 8.',start)
  text=text[:start]+'''[Lab156：预约通知翻译](/zh-cn/labs/reservation-translation)已经实现数据、独立语义评分、教师/学生短训练、四候选融合、真实int4/int8打包及恢复队列。当前六种FP32/量化条件均为0/16严格联合通过；这证明流程和误差检查可运行，不证明翻译能力或量化无损。完整CPU三seed与GPU扩展给出设计，未填作实测。

<TranslationContractLab />

下面用一份假想矩阵逐项算文件预算。它与Lab156实测包的数字分开，帮助解释为何位宽不能直接替代运行内存。

<TranslationPackedLab />'''+text[end:]
 elif i==1:
  at=text.index('## 8.');text=text[:at]+'''在[Lab156](/zh-cn/labs/reservation-translation)中，四个提供者和F都有独立计数，规则选择不读真值；真实短模型尚未建立融合收益。先用手写反例观察：格式门全部通过，仍可能漏掉否定错误。

<TranslationContractLab />

'''+text[at:]
 elif i==2:
  at=text.index('## 4.');text=text[:at]+'''拖动学生分布，分别查看两个方向的代价。这里只算一个固定前缀的三候选概率，不运行模型，也不把滑块当训练过程。

<TranslationKlLab />

'''+text[at:]
  text=text.replace('配套[原创实验](/zh-cn/labs/reservation-translation)先用有限语法的教师与学生比较监督路径，再分别统计数字、否定、术语和占位符错误。','配套[原创实验](/zh-cn/labs/reservation-translation)已分别实现参考监督、教师前缀和学生前缀路径。诊断教师验证仍0/8，未达到90%门槛，因此短运行只能检查机制，不能比较蒸馏收益；数字、否定、术语与占位符错误分别统计。')
 else:
  at=text.index('## 4.');text=text[:at]+'''两次蒸馏的差别可以先用三候选算例观察，再回到各自的教师输入与训练前缀。算例不复现论文的完整RG-OPD。

<TranslationKlLab />

'''+text[at:]
  at=text.index('## 7.');text=text[:at]+'''再把存储开销单独算清。[Lab156](/zh-cn/labs/reservation-translation)使用明确的int4/int8教学PTQ，并独立回读；它不是Sherry的1.25bit编码或QAT内核。下面是假想矩阵的预算。

<TranslationPackedLab />

'''+text[at:]
  text=text.replace('公开训练入口目前可确认的是','固定commit中核对的训练入口是')
 assert len(re.findall(r'^## ',text,re.M))==8 and text.count('<details class="check-question">')==6
 pages.append(text)
pages.append((D/'lab-body.md').read_text('utf8'))
descriptions=['从多候选融合、学生前缀蒸馏到语言组教师，分开检查忠实性、约束和存储成本。','沿数据、翻译强化学习和Chimera融合理解一代模型，并核对WMT25自动与人评范围。',
 '用前缀分布和反向KL理解1.8B学生，并检查量化、速度和翻译约束。','区分两次蒸馏的KL方向、翻译质量与约束评分，拆解1.25bit受限编码。',
 '原创双语通知实验：独立评分、SFT与蒸馏、四候选融合、真实量化打包、恢复队列和CPU至多GPU设计。']
links='继续阅读：[混元翻译专题](/zh-cn/models/hunyuan-mt)、[Hunyuan-MT带读](/zh-cn/papers/hunyuan-mt1)、[HY-MT1.5带读](/zh-cn/papers/hy-mt15)、[Hy-MT2带读](/zh-cn/papers/hy-mt2)与[预约通知实验](/zh-cn/labs/reservation-translation)。还可对照[可恢复SFT](/zh-cn/course/10-finetuning/small-sft-training)、[量化方法](/zh-cn/course/13-inference-deployment/quantization-methods)和[内存账本](/zh-cn/resources/memory-ledger)。'
for i,text in enumerate(pages):
 title=re.match(r'# (.+)',text)[1];selected=sources if i in [0,4] else [sources[0],sources[3],sources[4]] if i==1 else [sources[1],sources[5]] if i==2 else [sources[2],sources[5]]
 meta={'id':ids[i],'title':title,'description':descriptions[i],'kind':'model' if i==0 else 'lab' if i==4 else 'paper','part':'翻译与专用模型','order':[153,167,168,169,170][i],
 'sourceChecked':'2026-10-26','prerequisites':[{'id':'model-hunyuan-dense','title':'混元稠密基座','link':'/zh-cn/models/hunyuan-dense'},
 {'id':'course-small-sft-training','title':'完成一次可恢复SFT','link':'/zh-cn/course/10-finetuning/small-sft-training'}],
 'related':[x for x in ids if x!=ids[i]]+['model-hunyuan-dense','course-small-sft-training','course-inference-quantization-methods','course-designing-task-evaluation','resource-memory-ledger'],'sources':selected}
 if i==0:meta.update(family='Hunyuan',versions=['Hunyuan-MT','HY-MT1.5','Hy-MT2'],navTitle='混元翻译')
 elif i<4:meta.update(originalTitle=['Hunyuan-MT','HY-MT1.5','Hy-MT2'][i-1],originalUrl=selected[0]['url'])
 else:meta.update(code='labs/156-reservation-translation/README.md',hardware='CPU短训练、独立评分、PTQ回读与恢复已核；完整CPU三seed与单/多GPU为实验设计',goals=['分别检查源意与输出合同','区分前缀来源和KL方向','真实打包低位权重并保留完整分母'])
 p=R/'docs/zh-cn'/(slugs[i]+'.md');assert not p.exists();p.write_text('---\n'+json.dumps(meta,ensure_ascii=False,indent=2)+'\n---\n\n'+text.rstrip()+'\n\n'+links+'\n',encoding='utf8',newline='\n')
theme=R/'docs/.vitepress/theme/index.js';raw=(D/'before/docs/.vitepress/theme/index.js').read_bytes();assert theme.read_bytes()==raw
nl=b'\r\n' if b'\r\n' in raw else b'\n';anchor=b"    app.component('OneParameterLab', OneParameterLab)";assert raw.count(anchor)==1
for name in ['TranslationContractLab','TranslationKlLab','TranslationPackedLab']:
 raw=raw.replace(anchor,b"    app.component('"+name.encode()+b"', defineAsyncComponent(() => import('./components/"+name.encode()+b".vue')))"+nl+anchor)
theme.write_bytes(raw)
subprocess.run(['node',str(D/'link-related.mjs')],cwd=R,check=True)
print('Five formal translation pages and three original teaching components integrated')
