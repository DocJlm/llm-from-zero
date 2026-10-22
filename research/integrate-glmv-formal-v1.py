"""Integrate GLM-V drafts, original lab, and synchronous interactions."""
from pathlib import Path
import re
R=Path(__file__).resolve().parents[1];D=R/'research/glmv-primary-v1'
def new(path,text):
 p=R/path;assert not p.exists();p.write_bytes(text.encode())
def edit(path,fn):
 p=R/path;old=p.read_bytes().decode();changed=fn(old);assert changed!=old,path;p.write_bytes(changed.encode())
common='''prerequisites:
  - id: course-group-relative-policy-optimization
    title: 同一道题多答几次：组内相对奖励
    link: /zh-cn/course/11-reinforcement/group-relative-objectives
related:
  - model-glmv
  - paper-glmv
  - lab-glmv-curriculum-sampling
  - model-glm45
  - course-visual-evidence-evaluation
sources:
  - title: GLM-V报告v6
    url: https://arxiv.org/abs/2507.01006v6
    version: 42页全文、20图3表；2026-01-01
  - title: 固定GLM-V代码仓库
    url: https://github.com/zai-org/GLM-V/tree/933a49c79979de86cb09bf558d9beb1f10e35b76
    version: README等九文件实际阅读；非全仓
'''
metas={
'model':'''id: model-glmv
title: GLM-V：从看清一张图到筛选一组回答
description: 从收据识别出发，理解视觉编码、位置与模板、视觉工具、课程采样及评测分母。
kind: model
part: 开放权重模型的现代演进
order: 124
family: GLM
versions:
  - GLM-4.1V-9B Base与Thinking
  - GLM-4.5V
  - GLM-4.6V与Flash
sourceChecked: 2026-10-22
''',
'paper':'''id: paper-glmv
title: 带读GLM-V：奖励有差异，才有比较信号
description: 逐段读视觉表征、奖励验证、动态扩采样和跨域消融，用精确概率拆开平均够用与实际凑齐。
kind: paper
part: 训练过程与实验方法
order: 136
originalTitle: "GLM-4.5V and GLM-4.1V-Thinking: Towards Versatile Multimodal Reasoning with Scalable Reinforcement Learning"
originalUrl: https://arxiv.org/abs/2507.01006v6
code: labs/130-glmv-curriculum-sampling/README.md
''',
'lab':'''id: lab-glmv-curriculum-sampling
title: 多采一些答案，就能凑齐训练组吗
description: 用精确分数穷举检查组内差异、二项概率、EMA顺序与领域覆盖，再设计单卡至多卡的视觉RL实验。
kind: lab
part: 开放模型与研究实验
order: 144
code: labs/130-glmv-curriculum-sampling/README.md
goals:
  - 区分平均保留数和凑齐目标的概率
  - 检查倍率EMA与有效率EMA的区别
  - 保留领域、评测与分布式更新的正确分母
  - 设计有预算上限与可恢复状态的视觉训练实验
'''}
def meta(kind):return '---\n'+metas[kind]+common.replace('  - '+{'model':'model-glmv','paper':'paper-glmv','lab':'lab-glmv-curriculum-sampling'}[kind]+'\n','')+'---\n\n'
def links(s):
 s=re.sub(r'\(../../docs/zh-cn/([^)]+)\.md\)',r'(/zh-cn/\1)',s)
 for a,b in [('(model-candidate.md)','(/zh-cn/models/glmv)'),('(paper-candidate.md)','(/zh-cn/papers/glmv)'),
  ('(../../labs/130-glmv-curriculum-sampling/README.md)','(/zh-cn/labs/glmv-curriculum-sampling)'),
  ('(../../labs/130-glmv-curriculum-sampling/RESEARCH-DESIGN-V1.md)','(/labs/130-glmv-curriculum-sampling/research-design-v1.txt)'),
  ('(../manifests/glmv-primary-v1.json)','(/labs/130-glmv-curriculum-sampling/source-manifest-v1.json)'),
  ('(../reading/glmv-primary-v1.md)','(/labs/130-glmv-curriculum-sampling/source-notes-v1.txt)'),
  ('(paper-arithmetic-v1.json)','(/labs/130-glmv-curriculum-sampling/paper-arithmetic-v1.json)')]:s=s.replace(a,b)
 return s
for kind,folder in [('model','models'),('paper','papers')]:
 s=(D/f'{kind}-candidate.md').read_text(encoding='utf-8').split('---',2)[2].lstrip()
 s=re.sub(r'^制作状态：.*\n\n','',s,flags=re.M)
 # Keep paper version knowledge after removing the production-status sentence.
 if kind=='paper':s=s.replace('## 1.', '采用2026-01-01的v6，共42页。旧标题仍写4.5V与4.1V，正文已经加入4.6V。\n\n## 1.',1)
 s=links(s).replace('模型制作稿','模型专题').replace('论文制作稿','论文带读').replace('家族稿','家族专题').replace('带读稿','带读').replace('本稿','本篇')
 s=s.replace('报告采用CC-BY4.0，当前仓库LICENSE为Apache-2.0，五模型卡元数据为MIT；三者分别记录。本篇为原创解释，没有把论文图或模型权重复制进实验包。','报告采用CC-BY4.0，当前仓库LICENSE为Apache-2.0，五模型卡元数据为MIT；许可按来源分别记录。')
 if kind=='paper':s=s.replace('## 6. 训练工程与跨域收益怎样读','<GlmvCurriculumLab mode="pool" />\n\n## 6. 训练工程与跨域收益怎样读')
 new(f'docs/zh-cn/{folder}/glmv.md',meta(kind)+s)
lab=(R/'labs/130-glmv-curriculum-sampling/README.md').read_text(encoding='utf-8')
lab=lab.replace('# Lab130：多采一些答案，就能凑齐有用的训练组吗？','# 多采一些答案，就能凑齐训练组吗',1)
lab=lab.replace('在实验目录执行：','下载[Lab130完整练习包](/labs/130-glmv-curriculum-sampling/glmv-curriculum-sampling-v1.zip)，解压并保留目录结构。在解压后的包根目录执行：')
lab=lab.replace('python -B run.py --out results/my-run.json','python -B -X utf8 labs/130-glmv-curriculum-sampling/run.py --out labs/runs/my-run.json')
lab=lab.replace('`case-v1.json` 给出','也可单独查看[程序文本](/labs/130-glmv-curriculum-sampling/run.py.txt)、[构造输入](/labs/130-glmv-curriculum-sampling/case-v1.json)、[原始CPU结果](/labs/130-glmv-curriculum-sampling/cpu-reference-v1.json)与[下载校验值](/labs/130-glmv-curriculum-sampling/SHA256SUMS.txt)。\n\n`case-v1.json` 给出',1)
for a,b in [('(RESEARCH-DESIGN-V1.md)','(/labs/130-glmv-curriculum-sampling/research-design-v1.txt)'),
 ('(../../research/glmv-primary-v1/model-candidate.md)','(/zh-cn/models/glmv)'),
 ('(../../research/glmv-primary-v1/paper-candidate.md)','(/zh-cn/papers/glmv)'),
 ('(../129-glm45-reward-gradients/README.md)','(/zh-cn/labs/glm45-reward-gradients)'),
 ('(../../research/reading/glmv-primary-v1.md)','(/labs/130-glmv-curriculum-sampling/source-notes-v1.txt)'),
 ('模型制作稿','模型专题'),('论文制作稿','论文带读')]:lab=lab.replace(a,b)
lab=lab.replace('## 5. 保留组数之外，还有两种分母','<GlmvCurriculumLab mode="curriculum" />\n\n## 5. 保留组数之外，还有两种分母',1)
lab=lab.replace('本实验代码、案例与说明为本书原创，按仓库 LICENSE；','本实验代码、案例与说明为本书原创，按练习包内的 LICENSE.md；')
new('docs/zh-cn/labs/glmv-curriculum-sampling.md',meta('lab')+lab)
edit('docs/.vitepress/theme/index.js',lambda s:s.replace("import Glm45RewardLab from", "import GlmvCurriculumLab from './components/GlmvCurriculumLab.vue'\nimport Glm45RewardLab from",1).replace("    app.component('Glm45RewardLab', Glm45RewardLab)","    app.component('GlmvCurriculumLab', GlmvCurriculumLab)\n    app.component('Glm45RewardLab', Glm45RewardLab)",1))
for folder,kind,text in [('models','model','[GLM-V](./glmv)从图像表征、消息协议和视觉工具，读到课程筛样的领域覆盖。'),
 ('papers','paper','[GLM-V带读](./glmv)把平均保留组数、凑齐概率、倍率EMA与跨域证据拆开核对。'),
 ('labs','lab','[Lab130：多采一些答案，就能凑齐训练组吗](./glmv-curriculum-sampling)用精确概率和交互检查采样预算与分母。')]:
 def add(s):
  nl='\r\n' if '\r\n' in s else '\n';marker=f'<ContentDirectory kind="{kind}" />';assert s.count(marker)==1
  return s.replace(marker,text+nl+nl+marker,1)
 edit(f'docs/zh-cn/{folder}/index.md',add)
for path in ['docs/zh-cn/models/glm45.md','docs/zh-cn/papers/glm45.md','docs/zh-cn/course/11-reinforcement/group-relative-objectives.md','docs/zh-cn/course/16-multimodal/visual-evidence-evaluation.md']:
 def back(s):
  nl='\r\n' if '\r\n' in s else '\n';key='related:'+nl;assert s.count(key)==1
  s=s.replace(key,key+nl.join(['  - model-glmv','  - paper-glmv','  - lab-glmv-curriculum-sampling'])+nl,1)
  return s+nl+nl+'继续到[GLM-V带读](/zh-cn/papers/glmv)区分奖励验证、筛样与跨域证据，再用[Lab130](/zh-cn/labs/glmv-curriculum-sampling)检查有效组预算和领域占比。'+nl
 edit(path,back)
edit('README.md',lambda s:s.replace('已集成 279 篇内容页','已集成 282 篇内容页',1))
print('three formal pages, two synchronous interactions, four backlink sources integrated; scientific lab files unchanged')
