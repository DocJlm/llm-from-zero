# 精度与重计算原文研究交接

日期：2026-09-20。状态：本次有界原文研究完成。排重后确认现有记录仅为入口/摘要，本轮补齐两篇固定版本逐页全文及图表。完成范围不扩成课程实现或当前框架源码审计。

## 文件

- `training-systems-precision-recompute-acquisition.json`：两篇明确版本的官方abs/PDF URL、取得时间、字节与SHA。
- `training-systems-precision-recompute-reading.md`：实际逐页台账、图表范围、旋转文字提取警告与未扩读边界。
- `training-systems-precision-recompute-notes.md`：详细方法、实验条件、原文简写风险及1205/1206采用建议。
- `training-systems-precision-recompute-teaching-design.md`：主权重、scale与clip、16层分段、随机状态的有限纸面例；0程序数值实验。
- `training-systems-precision-recompute-freeze.json`：以上5个产品与52份原始/派生缓存的身份清单。清单不包含自身SHA；生成后逐文件重算核验，外部回传清单SHA。

以上文件位于`research/reading/`。缓存仅在`.references/training-systems-precision-recompute/`，不提交；含2份abs HTML、2份PDF、24页TXT与24页PNG。无源码/模型权重下载。

## 原始资料身份与完成范围

1. [Mixed Precision Training，1710.03740v3](https://arxiv.org/abs/1710.03740v3)，2018-02-15，12页；PDF 1,404,641 byte，SHA256 `3bbff2f757abdcfe4c5a4cee338f7b7d888110b9013ec4a934e334016f527c78`。12页文字与PNG均读，全部6图、3表、脚注和参考文献；无附录章节。
2. [Training Deep Nets with Sublinear Memory Cost，1604.06174v2](https://arxiv.org/abs/1604.06174v2)，2016-04-22，12页；PDF 608,189 byte，SHA256 `fa7c0d5b846152159e9ac1033c2f082fd74d4200bffae896dc7d00a8808f0ffe`。12页文字与PNG均读，全部7图及子图、3个算法框、3个编号公式、附录A和参考文献。

没有把下载/提取计为阅读，也没有沿论文参考条目把其他作品计为已读。尚未阅读当前PyTorch 2.8 AMP/checkpoint或旧MXNet源码，等待root单独分配。

## 最有用的采用结论

- 1205需逐位置区分存储、计算输入、乘积累积、输出、参数更新：FP16工作副本、FP32主权重与FP32累积解决不同问题；loss scaling发生在反向前，unscale在clip/update前。
- 显式主权重+工作副本令权重项4→6 byte/参数；论文总体近减半依赖激活占主导，不是任何现代训练的固定折扣。历史点积/归约和模型任务结果不等于现代autocast默认行为。
- 原论文把小于2^-24都写成零过于粗略；教学应在明确舍入与渐进下溢条件下区分最小正次正规数、2^-25中点和设备可能的FTZ。
- 1206的O(k+n/k)针对近似等大中间结果，峰值仍要数当前段重建与边界共存，不能把参数/优化器/workspace删去。递归log保存与一次额外前向不是同一代价点。
- 48G→7G不能说成Titan X实际跑通48G后的同口径总显存对照：大网络基准有静态feature-map预算，运行时对照已OOM；图5/6明确分静态图与nvidia-smi总占用。
- 约30%额外时间来自Titan X、20 batches的历史测试；没有新硬件/模型性能结果。现代随机状态、可变buffer、autocast、重入差异必须后续核固定接口。

## 实际工具与尚未执行

工具只用于rg排重、官方网页版本核查、下载固定PDF/HTML、pypdf逐页文本提取、Poppler 120dpi渲染、逐页view_image和身份计算。pypdf产生两条旋转文字警告，已通过24页图像实际核读补足。未安装GPU包、未执行上游代码或模型；纸面设计未写成新Lab结果；无Git、docs、旧冻结包改动。

本轮根任务完成前三章网站验收，后续可直接采用本包制作1205/1206，并单独核2.8接口。不需要为已经完成的原文再全量重读。
