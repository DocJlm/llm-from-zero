from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
rel='docs/.vitepress/theme/index.js';raw=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==raw
needle=b"    app.component('ProofBudgetLab', defineAsyncComponent(() => import('./components/ProofBudgetLab.vue')))"
assert raw.count(needle)==1
nl=b'\r\n' if b'\r\n' in raw else b'\n'
extra=nl+b"    app.component('VisionBudgetLab', defineAsyncComponent(() => import('./components/VisionBudgetLab.vue')))"+nl+b"    app.component('BagelMechanismLab', defineAsyncComponent(() => import('./components/BagelMechanismLab.vue')))"
(R/rel).write_bytes(raw.replace(needle,needle+extra))
additions={
 'docs/zh-cn/course/16-multimodal/unified-multimodal.md':'''沿BAGEL继续追踪双路参数与两种训练可见关系，可读[Seed视觉路线](/zh-cn/models/seed-vision)和[BAGEL带读](/zh-cn/papers/bagel#bagel-mechanisms)。新的原创伴随包把14位置掩码、跨样本阻断与时间点/CFG预算分开复核；已有四任务实验的训练与质量记录保持原范围。''',
 'docs/zh-cn/course/16-multimodal/video-time-evidence.md':'''把空间与时间一起放进预算，可接着操作[Seed1.5-VL的帧预算与短事件示意](/zh-cn/papers/seed-vl#vision-budget)。它分别计算计划帧数、预算容量与事件是否被取样命中；一次命中不等于模型识别正确，也不代表官方采样器的全部行为。''',
 'labs/113-unified-multimodal/README.md':'''## Seed视觉的独立增量附件

[seed-vision-v1](seed-vision-v1/README.md)新增标准库预算、事件时刻、两种mask与时间表实验，配完整CPU→小模型→公开BAGEL→多GPU设计。它不改变上文Q/R/G/E、B4次有限optimizer更新与C1446请求未运行的记录。正式说明见[Seed视觉路线](../../docs/zh-cn/models/seed-vision.md)、[SeedVL带读](../../docs/zh-cn/papers/seed-vl.md)与[BAGEL带读](../../docs/zh-cn/papers/bagel.md)。''',
 'docs/zh-cn/labs/unified-multimodal.md':'''<div id="seed-vision-companion"></div>

## Seed视觉增量：帧预算、掩码与生成时间表

这份独立附件接[Seed视觉路线](/zh-cn/models/seed-vision)、[Seed1.5-VL带读](/zh-cn/papers/seed-vl)与[BAGEL带读](/zh-cn/papers/bagel)。先在网页操作帧预算/短事件和14位置可见关系，再下载[Seed视觉原创伴随包](/labs/seed-vision/seed-vision-v1.zip)，解压并在包目录运行：

```powershell
python -B run.py --out outputs/my-run
python -B verify_saved.py outputs/my-run
```

只需标准库。程序保存648组预算配置、4张掩码/784格、48组时间表/1908个时间点，并用独立枚举、图示矩阵和精确分数复核。输出目录必须新建；随包记录可用`python -B verify_saved.py reference-run`复核。修改结果后仅重算SHA也不应被接受。

其中81920预算和六档帧表示来自SeedVL报告；4-token开销、80毫秒事件、采样相位与从头截取是明确的教学假设。BAGEL时间表用有理数判断CFG边界，50点例与所读固定源码有限检查一致，其他浮点临界点不作逐位复现承诺。程序没有调用模型，这些计数不能写成模型正确率。

包内DESIGN.md给出三种后续研究：18个可控短视频训练作业（两种空间表示×三个采样率×三个seed）；264请求的可选BAGEL Q/G/E适配；同一全局分母下的2/4 GPU归约及完整状态恢复。它们目前是设计，没有新的训练曲线、公开模型质量或GPU成本。已有Lab113四任务与1446请求计划保持原状态。

固定BAGEL代码提交来自2026-05-04，论文是2025年版本；配置覆盖、预处理入口、CFG分支与检查点缺失状态要分别记录。附件是原创程序，不捆绑上游源码、PDF、权重或数据；来源和逐文件许可边界在SOURCES.md说明。'''
}
for rel,text in additions.items():
    raw=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==raw
    (R/rel).write_bytes(raw+('\n\n'+text+'\n').encode('utf-8'))
with (D/'integration.json').open('x',encoding='utf-8',newline='\n') as f:
    json.dump({'new_pages':['models/seed-vision','papers/seed-vl','papers/bagel'],'components':['VisionBudgetLab','BagelMechanismLab'],
      'append_only_existing':list(additions),'new_reading_credit':0,'formal_content_expected':389,'navigation':7},f,ensure_ascii=False,indent=2);f.write('\n')
print('Integrated three pages, two lazy components and four append-only entrances.')
