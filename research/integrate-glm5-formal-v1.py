from pathlib import Path
import re
R=Path(__file__).resolve().parents[1];D=R/'research/glm5-primary-v1'
def new(p,s):p=R/p;assert not p.exists();p.write_bytes(s.encode())
def edit(p,fn):p=R/p;s=p.read_bytes().decode();v=fn(s);assert s!=v,p;p.write_bytes(v.encode())
ids={'model':'model-glm5','paper':'paper-glm5','lab':'lab-glm5-async-credit'}
common='''prerequisites:
  - id: course-ppo-clipping
    title: PPO究竟截断了什么：旧回答、概率比与裁剪
    link: /zh-cn/course/11-reinforcement/ppo-clipping
related:
  - model-glm5
  - paper-glm5
  - lab-glm5-async-credit
  - model-glm45
  - course-agent-control-loop
sources:
  - title: GLM-5原报告v2
    url: https://arxiv.org/abs/2602.15763v2
    version: 2026-02-24，40页全文及13图13表
  - title: 固定GLM-5发布配置
    url: https://huggingface.co/zai-org/GLM-5/blob/c183ef8c61faee82855eca1ed9bb3a9a7ce3b0b2/config.json
    version: 配置与选定配套实际读取，未运行模型
  - title: 固定slime损失函数
    url: https://github.com/THUDM/slime/blob/18868a79b0b083a093798a94ed0f8cb4f71b9c14/slime/utils/ppo_utils.py
    version: 选定区段，十月代码不等于二月训练快照
'''
metas={
'model':'''id: model-glm5
title: GLM-5：一段任务跨过几次模型更新
description: 从等待工具返回的长任务出发，理解DSA、MTP、异步强化学习、动作概率记录和工程评测。
kind: model
part: 开放权重模型的现代演进
order: 125
family: GLM
versions:
  - GLM-5
  - GLM-5-FP8
sourceChecked: 2026-10-22
''',
'paper':'''id: paper-glm5
title: 带读GLM-5：公式里的权重，还要不要再求一次导？
description: 拆开旧权重与计算后端，比较硬mask、PPO和CISPO，检验同值异梯度与评测分母。
kind: paper
part: 训练过程与实验方法
order: 137
originalTitle: "GLM-5: from Vibe Coding to Agentic Engineering"
originalUrl: https://arxiv.org/abs/2602.15763v2
code: labs/131-glm5-async-credit/README.md
''',
'lab':'''id: lab-glm5-async-credit
title: 同样的权重数值，为什么会反向更新？
description: 用标量自动求导、解析式与有限差分比较五种目标，再检查token编号、轨迹版本和补组。
kind: lab
part: 开放模型与研究实验
order: 145
code: labs/131-glm5-async-credit/README.md
goals:
  - 区分目标的前向数值和梯度
  - 比较硬mask、PPO裁剪与CISPO权重截断
  - 保留token、采样概率、版本和有效分母
  - 设计CPU至多GPU的有界异步训练实验
'''}
def meta(k):return '---\n'+metas[k]+common.replace('  - '+ids[k]+'\n','')+'---\n\n'
def links(s):
 s=re.sub(r'\(../../docs/zh-cn/([^)]+)\.md\)',r'(/zh-cn/\1)',s)
 for a,b in [('(model-candidate.md)','(/zh-cn/models/glm5)'),('(paper-candidate.md)','(/zh-cn/papers/glm5)'),('(../../labs/131-glm5-async-credit/README.md)','(/zh-cn/labs/glm5-async-credit)'),('(training-design.md)','(/labs/131-glm5-async-credit/training-design-v1.txt)'),('(../../research/glm5-primary-v1/model-candidate.md)','(/zh-cn/models/glm5)'),('(../../research/glm5-primary-v1/paper-candidate.md)','(/zh-cn/papers/glm5)')]:s=s.replace(a,b)
 for a,b in [('GLM-5模型稿','GLM-5模型专题'),('原文带读稿','原文带读'),('模型专题候选稿','模型专题'),('模型稿','模型专题'),('带读稿','带读')]:s=s.replace(a,b)
 return s
for kind,folder in [('model','models'),('paper','papers')]:
 s=(D/f'{kind}-candidate.md').read_text(encoding='utf-8').split('---',2)[2].lstrip()
 s=re.sub(r'^制作状态：.*\n\n','',s,flags=re.M)
 if kind=='model':s=s.replace('## 1.','本页讨论二月发布的GLM-5。后续5.1、5.2、5.3需分别核对，不能继承本页参数和成绩。\n\n## 1.',1)
 else:
  s=s.replace('## 1.','采用2026-02-24的v2，共40页。以下标量实验解释计算图，不是GLM-5训练复现。\n\n## 1.',1)
  s=s.replace('## 6. 复制样本、中心化与分母','<Glm5AsyncLab mode="gradient" />\n\n## 6. 复制样本、中心化与分母')
 new(f'docs/zh-cn/{folder}/glm5.md',meta(kind)+links(s))
s=(R/'labs/131-glm5-async-credit/README.md').read_text(encoding='utf-8')
s=s.replace('# Lab131：同样的权重数值，为什么会反向更新？','# 同样的权重数值，为什么会反向更新？',1)
s=s.replace('在已安装PyTorch的CPU环境中运行，不需要网络、模型文件或GPU：','下载[Lab131完整练习包](/labs/131-glm5-async-credit/glm5-async-credit-v1.zip)，解压后保留目录结构。在已安装PyTorch的CPU环境中，从包根目录运行；程序不需要网络、模型文件或GPU：')
s=s.replace('python -B run.py --out my-cpu-run','python -B -X utf8 labs/131-glm5-async-credit/run.py --out labs/runs/my-cpu-run')
s=s.replace('输出目录必须不存在，避免覆盖旧证据。','可单独查看[程序文本](/labs/131-glm5-async-credit/run.py.txt)、[CPU结果](/labs/131-glm5-async-credit/cpu-reference-v2.json)、[运行环境](/labs/131-glm5-async-credit/cpu-provenance-v2.json)、[来源与许可说明](/labs/131-glm5-async-credit/source-notes-v1.txt)和[下载校验值](/labs/131-glm5-async-credit/SHA256SUMS.txt)。\n\n输出目录必须不存在，避免覆盖旧证据。')
s=re.sub(r'^\| `cpu-run-v1/`.*\n','',s,flags=re.M)
s=re.sub(r'^v2只把展示转换.*\n','参考结果JSON的SHA为`98883f1bb898d686d24e2d49d555be5ea59bca9ae2ecc04f72eca6905c906092`。它是标量实验结果，不能当成模型训练曲线。\n',s,flags=re.M)
s=s.replace('## 5. 观察哪些结果','<Glm5AsyncLab mode="trace" />\n\n## 5. 观察哪些结果',1)
new('docs/zh-cn/labs/glm5-async-credit.md',meta('lab')+links(s))
edit('docs/.vitepress/theme/index.js',lambda s:s.replace("import GlmvCurriculumLab from", "import Glm5AsyncLab from './components/Glm5AsyncLab.vue'\nimport GlmvCurriculumLab from",1).replace("    app.component('GlmvCurriculumLab', GlmvCurriculumLab)","    app.component('Glm5AsyncLab', Glm5AsyncLab)\n    app.component('GlmvCurriculumLab', GlmvCurriculumLab)",1))
for folder,kind,text in [('models','model','[GLM-5](./glm5)从长任务的等待、概率与版本记录，连接注意力设计与异步训练。'),('papers','paper','[GLM-5带读](./glm5)比较重要性权重是否求导，拆开硬mask、PPO和CISPO。'),('labs','lab','[Lab131：同样的权重数值，为什么会反向更新](./glm5-async-credit)可复算五种目标，并检查轨迹编号与分母。')]:
 def add(s):
  nl='\r\n' if '\r\n' in s else '\n';marker=f'<ContentDirectory kind="{kind}" />';assert s.count(marker)==1
  return s.replace(marker,text+nl+nl+marker,1)
 edit(f'docs/zh-cn/{folder}/index.md',add)
for p in ['docs/zh-cn/models/glm45.md','docs/zh-cn/papers/glm45.md','docs/zh-cn/course/11-reinforcement/ppo-clipping.md','docs/zh-cn/course/15-applications/agent-control-loop.md']:
 def back(s):
  nl='\r\n' if '\r\n' in s else '\n';key='related:'+nl;assert s.count(key)==1
  return s.replace(key,key+nl.join('  - '+x for x in ids.values())+nl,1)+nl+nl+'继续到[GLM-5带读](/zh-cn/papers/glm5)区分异步任务里的概率、权重和梯度，再用[Lab131](/zh-cn/labs/glm5-async-credit)复算与检查轨迹记录。'+nl
 edit(p,back)
edit('README.md',lambda s:s.replace('已集成 282 篇内容页','已集成 285 篇内容页',1))
print('three pages, two synchronous components, four backlink sources; original lab unchanged')
