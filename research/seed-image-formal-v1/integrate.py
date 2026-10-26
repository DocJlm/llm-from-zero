from pathlib import Path
import json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
rel='docs/.vitepress/theme/index.js';old=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==old
needle=b"    app.component('BagelMechanismLab', defineAsyncComponent(() => import('./components/BagelMechanismLab.vue')))"
assert old.count(needle)==1
addition=b"\n    app.component('RewardContractLab', defineAsyncComponent(() => import('./components/RewardContractLab.vue')))\n    app.component('ImageAccelerationLab', defineAsyncComponent(() => import('./components/ImageAccelerationLab.vue')))"
(R/rel).write_bytes(old.replace(needle,needle+addition))
additions={
 'docs/zh-cn/models/seed-vision.md':'''## 继续看生成与编辑的具体路线

如果要从理解图像继续走到海报文字、局部编辑和多图生成，接着读[Seed图像专题](/zh-cn/models/seed-image)。[Seedream带读](/zh-cn/papers/seedream)追踪双语字形、Refiner与原生分辨率，[SeedEdit带读](/zh-cn/papers/seededit)区分改变与保留，[RewardDance](/zh-cn/papers/rewarddance)和[Hyper-BAGEL](/zh-cn/papers/hyper-bagel)进一步解释奖励与加速。''',
 'docs/zh-cn/papers/bagel.md':'''## 从BAGEL继续看加速

[Hyper-BAGEL带读](/zh-cn/papers/hyper-bagel)沿两条路径展开：小draft先提出文字、原模型核验；少步扩散通过多阶段蒸馏生成图像。带读分别核元查询、KL加硬标签、ODE梯度与干净图prefill，不把NFE比当整次请求的实测加速。配套[原创CPU附件](/labs/seed-image/seed-image-v1.zip)提供可复核的有限例子。''',
 'docs/zh-cn/labs/preserve-edits.md':'''<h2 id="seed-image-companion">Seed图像增量：分数、任务条件与调用预算</h2>

[Seed图像专题](/zh-cn/models/seed-image)、[Seedream](/zh-cn/papers/seedream)、[SeedEdit](/zh-cn/papers/seededit)、[RewardDance](/zh-cn/papers/rewarddance)与[Hyper-BAGEL](/zh-cn/papers/hyper-bagel)把本实验接到生成、编辑、奖励和加速原文。网页上的两套交互分别比较奖励分母与完整请求成本。

下载[Seed图像原创伴随包](/labs/seed-image/seed-image-v1.zip)，解压后在包目录执行：

```powershell
python -B run.py --out outputs/my-run
python -B verify_saved.py outputs/my-run
```

标准库程序运行20组固定数学核查，包含199个公开数值转录及原创反例。随包实际记录可以用`python -B verify_saved.py reference-run`检查。复核器不调用生成计算模块，而按固定已知答案逐字段核对；浮点容差与范围在README中明示。它不产生神经模型或GPU成绩。

包内DESIGN.md冻结三组任务信息消融：无标签、任务标签、标签加准确指令，共9个作业；512个既有世界各派生局部改色、整体配色、指定格移动，保持原划分。三组共享主干与新增640参数，按同预算训练和独立修改/保持/联合成功评分。A组刻意缺任务信息，因此解释为信息消融，不声称同等输入下架构更优。

设计另给342个中英请求、每题4候选的可选服务评价合同，以及CPU、1/2/4/8GPU的全局分母和状态恢复。新增训练、服务导入和多卡入口仍为设计，尚未实现或执行；当前原Lab151诊断与完整学习矩阵状态不变。没有默认云GPU费用。''',
 'docs/zh-cn/labs/unified-multimodal.md':'''## Seed图像加速与奖励的补充

[Hyper-BAGEL带读](/zh-cn/papers/hyper-bagel)进一步区分逐token层聚合、少步ODE轨迹和干净图prefill；[RewardDance带读](/zh-cn/papers/rewarddance)解释参考图与判断概率。它们的[独立CPU附件](/labs/seed-image/seed-image-v1.zip)放在Lab151的seed-image-v1目录，包含原创有限反例与完整增量设计。原Lab113任务、训练与评分状态保持，不用这批算术结果替代模型质量。''',
 'labs/151-preserve-edits/README.md':'''## Seed图像原创伴随包

[seed-image-v1](seed-image-v1/README.md)提供两批已核机制的独立标准库入口：20组固定检查、199个公开数值与原创反例，涵盖修改/保持分母、奖励概率、KL、ODE与调用成本。`DESIGN.md`冻结新任务信息消融、服务输出评价和CPU至八GPU恢复合同；B/C/D新增入口尚未实现，原训练状态不因此改变。''',
 'labs/113-unified-multimodal/README.md':'''## 图像奖励与加速的补充

Lab151的[Seed图像伴随包](../151-preserve-edits/seed-image-v1/README.md)进一步核奖励概率、逐token元查询、ODE梯度和原权重prefill的条件边界。该独立目录没有改写本Lab的原任务、训练与请求状态；正式带读分别为RewardDance和Hyper-BAGEL。'''
}
for rel,text in additions.items():
    old=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==old
    (R/rel).write_bytes(old+('\n\n'+text+'\n').encode())
with (D/'integration.json').open('x',encoding='utf-8') as f:
    json.dump({'new_pages':['models/seed-image','papers/seedream','papers/seededit','papers/rewarddance','papers/hyper-bagel'],
      'new_components':['RewardContractLab','ImageAccelerationLab'],'append_only_existing':list(additions),
      'formal_content_expected':394,'navigation':7,'new_reading_credit':0},f,ensure_ascii=False,indent=2);f.write('\n')
print('Integrated five pages and two lazy interactions, preserving previous entry text.')
