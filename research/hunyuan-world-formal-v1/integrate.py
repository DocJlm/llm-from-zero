from pathlib import Path
import json,re,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;C=R/'research/hunyuan-world-revisions-v1/candidates'
names=['model-hunyuan-world','paper-hunyuan-world1','paper-worldmirror','paper-worldplay','paper-hunyuan-world2']
ids=names+['lab-doorway-world'];slugs=['models/hunyuan-world','papers/hunyuan-world1','papers/worldmirror','papers/worldplay','papers/hunyuan-world2','labs/doorway-world']
sources=[{'title':'HunyuanWorld1.0 v2','url':'https://arxiv.org/abs/2507.21809v2','version':'22页；全景、分层资产与实验'},
 {'title':'WorldMirror v1','url':'https://arxiv.org/abs/2510.10726v1','version':'21页原始方法'},
 {'title':'WorldMirror v2','url':'https://arxiv.org/abs/2510.10726v2','version':'后修订选段采用，15页文字/12页图，不宣称全文'},
 {'title':'WorldPlay v1','url':'https://arxiv.org/abs/2512.14614v1','version':'18页原始动作、记忆与上下文蒸馏'},
 {'title':'WorldPlay v2','url':'https://arxiv.org/abs/2512.14614v2','version':'后修订选段采用，12页文字/10页图，不宣称全文'},
 {'title':'HY-World1.5系统技术报告','url':'https://3d-models.hunyuan.tencent.com/world/world1_5/HYWorld_1.5_Tech_Report.pdf','version':'20页；与WorldPlay研究论文分列，WorldCompass独立正文未纳入'},
 {'title':'HY-World2.0 v1','url':'https://arxiv.org/abs/2604.14268v1','version':'44页；生成关键视图、重建与逐场景优化'},
 {'title':'HY-World2.0固定源码','url':'https://github.com/Tencent-Hunyuan/HY-World-2.0/tree/df9988efb87bfc0f4947eb3889411cf957478b06','version':'采用坐标、先验、RoPE、对齐与高斯优化范围'}]
pages=[]
for i,name in enumerate(names):
 text=(C/(name+'.md')).read_text('utf8');text=re.sub(r'^---\n.*?\n---\n\n','',text,count=1,flags=re.S)
 for n,slug in zip(names,slugs):text=text.replace(n+'.md','/zh-cn/'+slug)
 text=text.replace('../../../docs/zh-cn/','/zh-cn/').replace('.md)',')')
 if i==0:
  at=text.index('## 3.');text=text[:at]+'''先在原创[Lab155：门后还有什么](/zh-cn/labs/doorway-world)里看同一入口的两种答案。下面只移动观察位置，并手动改变一份概率；图片来自解析房间，不是HY-World生成效果。

<HiddenBranchLab />

'''+text[at:]
  at=text.index('## 8.');text=text[:at]+'''再检查能保存的资产：先看入口，再去侧面。以下解析正负对照与两项真实短诊断分开标注；回访差为零，不替代完整几何和碰撞门。

<PersistentWorldLab />

'''+text[at:]
 elif i in [1,2]:
  at=text.index('## 5.' if i==1 else '## 6.')
  text=text[:at]+'''用[Lab155](/zh-cn/labs/doorway-world)的成对房间区分这两种情形：只从入口猜，或补看真实侧面。这个原创算例解释观测与不确定性，不是上游模型的推理演示。

<HiddenBranchLab />

'''+text[at:]
 else:
  at=text.index('## 7.');text=text[:at]+'''把“回到同一个错误”变成可检查的小例子：[Lab155](/zh-cn/labs/doorway-world)保存静态资产，再独立回读与评分。它不运行论文中的视频或重建大模型；解析对照与短诊断输出各自标明。

<PersistentWorldLab />

'''+text[at:]
 assert len(re.findall(r'^## ',text,re.M))==8 and text.count('<details class="check-question">')==6
 pages.append(text)
pages.append((D/'lab-body.md').read_text('utf8'))
descriptions=['按任务追踪World1、WorldMirror、WorldPlay与World2，区分生成假设、真实观测、静态资产和交互代理。',
 '从全景方向图、遮挡补全到分层深度与网格，区分可见表面、生成背面和独立测量。',
 '理解可选相机/深度先验、缺失与错误输入、多任务一致性和前馈/优化评价。',
 '沿动作条件、历史检索、上下文蒸馏和回访协议，核对一致性、几何与响应延迟的边界。',
 '追踪关键帧记忆、位置归一化、深度对齐、高斯门控与资源和指标口径。',
 '原创门后书架实验：成对观测、概率、M/S/V、持久PLY、独立评分、恢复队列与CPU至多GPU设计。']
links='继续阅读：[混元世界专题](/zh-cn/models/hunyuan-world)、[World1带读](/zh-cn/papers/hunyuan-world1)、[WorldMirror带读](/zh-cn/papers/worldmirror)、[WorldPlay带读](/zh-cn/papers/worldplay)、[World2带读](/zh-cn/papers/hunyuan-world2)与[门后世界实验](/zh-cn/labs/doorway-world)。还可对照[混元三维](/zh-cn/models/hunyuan-3d)、[视频中的时间证据](/zh-cn/course/16-multimodal/video-time-evidence)和[资源记录](/zh-cn/resources/memory-ledger)。'
for i,text in enumerate(pages):
 title=re.match(r'# (.+)',text)[1]
 selected=sources if i in [0,5] else [sources[0]] if i==1 else sources[1:3] if i==2 else sources[3:6] if i==3 else sources[6:]
 meta={'id':ids[i],'title':title,'description':descriptions[i],'kind':'model' if i==0 else 'lab' if i==5 else 'paper','part':'世界生成与重建',
       'order':[152,163,164,165,166,169][i],'sourceChecked':'2026-10-25',
       'prerequisites':[{'id':'course-video-time-evidence','title':'视频中的时间证据','link':'/zh-cn/course/16-multimodal/video-time-evidence'},
                        {'id':'model-hunyuan-3d','title':'混元三维','link':'/zh-cn/models/hunyuan-3d'}],
       'related':[x for x in ids if x!=ids[i]]+['model-hunyuan-video','model-hunyuan-image','lab-star-surface','resource-memory-ledger'],'sources':selected}
 if i==0:meta.update(family='Hunyuan',versions=['World1.0','WorldMirror','WorldPlay / World1.5','World2.0'],navTitle='混元世界')
 elif i<5:meta.update(originalTitle=['HunyuanWorld1.0','WorldMirror','WorldPlay','HY-World2.0'][i-1],originalUrl=selected[0]['url'])
 else:meta.update(code='labs/155-doorway-world/README.md',hardware='CPU诊断/恢复与独立评分已核；完整训练和多GPU为执行设计，DDP/BF16运行时未实现',
                  goals=['区分观察与生成假设','保存一个场景再回读几何与碰撞','固定失败分母与成对布局汇总'])
 p=R/'docs/zh-cn'/(slugs[i]+'.md');assert not p.exists();p.write_text('---\n'+json.dumps(meta,ensure_ascii=False,indent=2)+'\n---\n\n'+text.rstrip()+'\n\n'+links+'\n','utf8')
theme=R/'docs/.vitepress/theme/index.js';raw=(D/'before/docs/.vitepress/theme/index.js').read_bytes();assert theme.read_bytes()==raw
nl=b'\r\n' if b'\r\n' in raw else b'\n';anchor=b"    app.component('OneParameterLab', OneParameterLab)";assert raw.count(anchor)==1
for name in ['HiddenBranchLab','PersistentWorldLab']:
 raw=raw.replace(anchor,b"    app.component('"+name.encode()+b"', defineAsyncComponent(() => import('./components/"+name.encode()+b".vue')))"+nl+anchor)
theme.write_bytes(raw)
subprocess.run(['node',str(D/'link-related.mjs')],cwd=R,check=True)
print('Six formal pages and two lazy interactive components integrated')
