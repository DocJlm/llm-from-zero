"""Promote reviewed drafts and link the original CPU lab without changing scientific files."""
from pathlib import Path
R=Path(__file__).resolve().parents[1];D=R/'research/glm45-primary-v1'
def write_new(path,s):
 p=R/path;assert not p.exists();p.write_bytes(s.encode('utf-8'))
for kind,name in [('paper','papers'),('model','models')]:
 s=(D/f'{kind}-candidate.md').read_bytes().decode('utf-8')
 for a,b in [('(model-candidate.md)','(/zh-cn/models/glm45)'),('(paper-candidate.md)','(/zh-cn/papers/glm45)'),
             ('(../../labs/129-glm45-reward-gradients/README.md)','(/zh-cn/labs/glm45-reward-gradients)'),
             ('(../../labs/129-glm45-reward-gradients/RESEARCH-DESIGN-V1.md)','(/labs/129-glm45-reward-gradients/research-design-v1.txt)'),
             ('模型专题制作稿','模型专题'),('原文带读制作稿','原文带读')]:s=s.replace(a,b)
 s=s.replace('related:\n','related:\n  - lab-glm45-reward-gradients\n',1)
 if kind=='paper':
  a='## 5 “平均”两个字能改变更新方向'
  assert s.count(a)==1;s=s.replace(a,'<Glm45RewardLab mode="center" />\n\n'+a,1)
 write_new(f'docs/zh-cn/{name}/glm45.md',s)
lab=(R/'labs/129-glm45-reward-gradients/README.md').read_bytes().decode('utf-8')
lab=lab.replace('# Lab129：奖励减去均值以后，参数为什么还会动','# 奖励的平均是零，参数为什么还会动',1)
lab=lab.replace('python -B -X utf8 run.py --out results/my-first-run','python -B -X utf8 labs/129-glm45-reward-gradients/run.py --out labs/runs/my-first-run')
lab=lab.replace('python -B -X utf8 run.py --theta 0.4 --step 0.1 --out results/shifted-start','python -B -X utf8 labs/129-glm45-reward-gradients/run.py --theta 0.4 --step 0.1 --out labs/runs/shifted-start')
lab=lab.replace('已有CPU版PyTorch的环境中，在本目录运行：','下载[Lab129完整练习包](/labs/129-glm45-reward-gradients/glm45-reward-gradients-v1.zip)，解压并保留目录结构。包内包括源码、构造样本、原始CPU结果、三篇说明、后续设计及来源和许可记录。已有CPU版PyTorch的环境中，从解压后的包根目录运行：')
lab=lab.replace('输出目录必须不存在。','已有CPU结果来自Python3.13.7、PyTorch2.9.1+cpu；完整依赖并未打入ZIP，程序遇到缺少PyTorch会明确停止，不自动安装。\n\n单独查看[程序文本](/labs/129-glm45-reward-gradients/run.py.txt)、[构造样本](/labs/129-glm45-reward-gradients/case-v1.json)、[原始CPU报告](/labs/129-glm45-reward-gradients/cpu-report-v1.json)、[完整训练设计](/labs/129-glm45-reward-gradients/research-design-v1.txt)与[下载校验值](/labs/129-glm45-reward-gradients/SHA256SUMS.txt)。\n\n输出目录必须不存在。',1)
lab=lab.replace('## 3 六种情况各自排除什么误解','## 3 六种情况各自排除什么误解\n\n<Glm45RewardLab mode="reduction" />',1)
for a,b in [('(../../docs/zh-cn/course/11-reinforcement/policy-gradients-from-expectations.md)','(/zh-cn/course/11-reinforcement/policy-gradients-from-expectations)'),
            ('(../../docs/zh-cn/course/11-reinforcement/group-relative-objectives.md)','(/zh-cn/course/11-reinforcement/group-relative-objectives)'),
            ('(../../research/glm45-primary-v1/model-candidate.md)','(/zh-cn/models/glm45)'),
            ('(../../research/glm45-primary-v1/paper-candidate.md)','(/zh-cn/papers/glm45)'),
            ('(RESEARCH-DESIGN-V1.md)','(/labs/129-glm45-reward-gradients/research-design-v1.txt)'),
            ('模型制作稿','模型专题'),('论文制作稿','论文带读')]:lab=lab.replace(a,b)
lab=lab.replace('本批实际有3次成功CLI运行：','制作阶段保存了3次成功CLI运行：')
lab+='''

后续主方案先做3个SFT种子，再克隆为两种归约，共最多6次RL训练、240次RL更新。四类主采样合49152条；SFT期间验证、固定批次与分布外诊断另记。环境反馈保留作上下文、排除loss，所有assistant回合合计最多128个生成token。

扩到四张卡时，还要核全局分母：各卡先各算token均值再平均，在长度不等时不等于全局token平均。设计要求先核固定批次单卡/四卡梯度，再比较真实任务质量、长度、截断、总生成token和资源。以上次数和流程均是设计，不是已完成训练。
'''
meta='''---
id: lab-glm45-reward-gradients
title: 奖励的平均是零，参数为什么还会动
description: 用CPU自动求导和网页解析式检查奖励中心化、长度归约与环境位置，再设计单卡至四卡的小模型训练。
kind: lab
part: 开放模型与研究实验
order: 143
prerequisites:
  - id: course-policy-gradients-from-expectations
    title: 分数怎样产生梯度：从两种选择到整段回答
    link: /zh-cn/course/11-reinforcement/policy-gradients-from-expectations
related:
  - model-glm45
  - paper-glm45
  - course-group-relative-policy-optimization
  - course-limited-tools
goals:
  - 区分一个目标的数值与导数
  - 比较按回答和按有效token归约的不同权重
  - 排除外部环境位置，保留可复查的错误对照
  - 设计有固定批次与全局分母的小模型研究
code: labs/129-glm45-reward-gradients/README.md
sources:
  - title: GLM-4.5报告v1
    url: https://arxiv.org/abs/2508.06471v1
    version: 第9—10页启发问题；本实验为原创标量构造，不是GLM训练复现
---

'''
write_new('docs/zh-cn/labs/glm45-reward-gradients.md',meta+lab)
def edit(path,fn):
 p=R/path;s=p.read_bytes().decode('utf-8');new=fn(s);assert new!=s,path;p.write_bytes(new.encode('utf-8'))
edit('docs/.vitepress/theme/index.js',lambda s:s.replace("import ChatGlmContextLab from './components/ChatGlmContextLab.vue'","import Glm45RewardLab from './components/Glm45RewardLab.vue'\nimport ChatGlmContextLab from './components/ChatGlmContextLab.vue'",1).replace("    app.component('ChatGlmContextLab', ChatGlmContextLab)","    app.component('Glm45RewardLab', Glm45RewardLab)\n    app.component('ChatGlmContextLab', ChatGlmContextLab)",1))
texts={'models':('[GLM-4.5与Air](./glm45)沿着稀疏计算、混合思考和工具协议，区分结构、训练状态与运行条件。','model'),
       'papers':('[GLM-4.5带读](./glm45)从奖励怎样连到梯度开始，核对平均方式、长交互和图表证据。','paper'),
       'labs':('[Lab129：奖励的平均是零，参数为什么还会动](./glm45-reward-gradients)用真实CPU求导和两处交互，检查长度权重与环境位置。','lab')}
for folder,(text,kind) in texts.items():
 def add(s):
  nl='\r\n' if '\r\n' in s else '\n';marker=f'<ContentDirectory kind="{kind}" />';assert s.count(marker)==1
  return s.replace(marker,text+nl+nl+marker,1)
 edit(f'docs/zh-cn/{folder}/index.md',add)
for path in ['docs/zh-cn/course/11-reinforcement/policy-gradients-from-expectations.md','docs/zh-cn/course/11-reinforcement/group-relative-objectives.md','docs/zh-cn/models/chatglm-glm4.md']:
 def related(s):
  nl='\r\n' if '\r\n' in s else '\n';marker='related:'+nl;assert s.count(marker)==1
  s=s.replace(marker,marker+nl.join(['  - model-glm45','  - paper-glm45','  - lab-glm45-reward-gradients'])+nl,1)
  return s+nl+nl+'继续到[GLM-4.5带读](/zh-cn/papers/glm45)核原文中的奖励与轨迹，再用[Lab129](/zh-cn/labs/glm45-reward-gradients)比较两种归约的更新方向。'+nl
 edit(path,related)
edit('labs/129-glm45-reward-gradients/README.md',lambda s:s.replace('(../../research/glm45-primary-v1/model-candidate.md)','(../../docs/zh-cn/models/glm45.md)').replace('(../../research/glm45-primary-v1/paper-candidate.md)','(../../docs/zh-cn/papers/glm45.md)').replace('模型制作稿','模型专题').replace('论文制作稿','论文带读'))
edit('README.md',lambda s:s.replace('已集成 276 篇内容页','已集成 279 篇内容页',1))
print('three formal pages and two synchronous component instances integrated')
