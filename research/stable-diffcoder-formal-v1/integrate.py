from pathlib import Path
import json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def edit(rel,changes):
    p=R/rel;b=p.read_bytes();assert b==(D/'before'/rel).read_bytes()
    for old,new in changes:
        old=old.encode('utf-8');new=new.encode('utf-8');assert b.count(old)==1,(rel,old);b=b.replace(old,new)
    p.write_bytes(b)
section='''## 7. Stable-DiffCoder怎样把旧知识接到新练习上

2026年的Stable-DiffCoder沿用Seed-Coder架构、数据与训练流程，把研究重点放在“已会写代码的AR模型怎样稳定转为小块扩散”。最终8B从退火前检查点继续训练1.3T token，采用块长4、8192上下文和无logit shift，再使用原SFT数据。这1.3T是新增阶段的消费，不能抹去此前的AR训练成本。

它用逐渐增加腐化难度的warmup缓和切换，还处理小块训练里的空监督：四个位置各以1/4概率遮住，平均空一格，却有81/256的概率一格都没空。把概率下限设为1/4只保证期望；抽到零空位后均匀补遮一位，才保证这一块产生监督。两种操作改变的分布不同。

| 路线 | 本页关注的问题 | 不应混同的部分 |
| --- | --- | --- |
| Seed-Coder | 怎样筛选教材、补全与后训练 | 教师评分不等于程序正确性 |
| Seed Diffusion Preview | 怎样允许编辑扰动、挑轨迹并减少生成成本 | 未公开完整规模，不能自动写成8B |
| Stable-DiffCoder-8B | 怎样从AR继续训练成稳定的小块扩散模型 | 1.3T不是从零总成本，8192不是32K |

公开Stable Base和Instruct都是32层配置，但tokenizer仍有32768的长度字段。分析训练范围应以对应模型与报告的8192为准，不能把分词器提示当作扩窗验证。公开推理先完成一块，再缓存干净内容；去噪的临时KV会被裁掉。例子中steps=8可以对应完整12次调用，因为还包含提示预填和干净块回填。

继续阅读[Stable-DiffCoder带读](/zh-cn/papers/stable-diffcoder)，可操作精确概率与缓存面板，并下载标准库伴随包。它还并列报告提升和退步：CanItEdit从Seed-Coder的50.5到60.0，Aider whole两次尝试却由57.1降到54.9。不同编辑协议不能用一个数字互相替代。

'''
rel='docs/zh-cn/models/seed-code.md';raw=(R/rel).read_bytes();nl='\r\n' if b'\r\n' in raw else '\n'
source='    {"title":"Stable-DiffCoder report","url":"https://arxiv.org/abs/2601.15892v2","version":"v2全文与公开推理采用路径；固定8B配置"},'+nl
edit(rel,[('"Seed Diffusion Preview"]','"Seed Diffusion Preview", "Stable-DiffCoder-8B-Base", "Stable-DiffCoder-8B-Instruct"]'),('"paper-seed-diffusion", "course-data-mixtures"','"paper-seed-diffusion", "paper-stable-diffcoder", "course-data-mixtures"'),('    {"title":"Seed-Coder Base配置"',source+'    {"title":"Seed-Coder Base配置"'),('## 7. 一项编辑分数提高，不代表所有编辑任务都提高',section.replace('\n',nl)+'## 8. 一项编辑分数提高，不代表所有编辑任务都提高'),('## 8. 阅读检查','## 9. 阅读检查')])
edit('docs/zh-cn/papers/seed-diffusion.md',[('"model-seed-code","paper-seed-coder",','"model-seed-code","paper-seed-coder","paper-stable-diffcoder",')])
rel='docs/zh-cn/course/09-modern-architectures/diffusion-language-models.md';raw=(R/rel).read_bytes();nl='\r\n' if b'\r\n' in raw else '\n'
edit(rel,[('  - paper-seed-diffusion'+nl,'  - paper-seed-diffusion'+nl+'  - paper-stable-diffcoder'+nl)])
rel='docs/.vitepress/theme/index.js';raw=(R/rel).read_bytes();nl='\r\n' if b'\r\n' in raw else '\n';anchor="    app.component('SeedCodeDiffusionLab', defineAsyncComponent(() => import('./components/SeedCodeDiffusionLab.vue')))"
extra=nl+"    app.component('StableMaskLab', defineAsyncComponent(() => import('./components/StableMaskLab.vue')))"+nl+"    app.component('StableCacheLab', defineAsyncComponent(() => import('./components/StableCacheLab.vue')))"
edit(rel,[(anchor,anchor+extra)])
print('Integrated one paper, model increment, two related entries and async components.')
