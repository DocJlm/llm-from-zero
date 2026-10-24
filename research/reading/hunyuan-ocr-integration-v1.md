# 混元OCR：评分边界、三篇候选与原创Lab150完整设计

2026-10-24，父0e5e919f，Goal active。本批完成必要采用源核查、三篇研究候选和Lab150设计v2；正式仍333内容+7导航，Lab150尚未实现或训练。

## 实际阅读范围

[逐文件台账](hunyuan-ocr-integration-files-v1.jsonl)有10份完整文件与3份部分文件。完整范围为推理任务提示、输出清理、OCRScorer、归一化工具、spotting/parsing/text metrics、GRPO脚本，以及trainer和外层reward适配器。部分范围是固定verl权重修正辅助函数、两个损失聚合函数及Actor配置；按行保存范围、SHA256与具体观察，没有把部分读记成全框架通读。

采用OCR固定修订1ef4179e，verl-HYOCR固定24a15dab。新增7份缓存：5份源码有以上完整或部分记录，ADAPTATION英文文档仍未读，head.json只用于版本身份。下载清单的not_read是获取时状态；实际阅读以JSONL为准。本批没有新增论文或Datawhale阅读信用，三候选引用此前已按范围核过的两份报告与图表。

## 评分为什么不能只看一个数

[32项规则检查](../hunyuan-ocr-integration-v1/reward-contracts-v1.json)使用原创字符串、框和透明替身，零模型或外部裁判调用。固定[spotting源码](https://github.com/Tencent-Hunyuan/HunyuanOCR/blob/1ef4179e53cf860f7e6fd8276a292e5d05b3e927/train_verl/reward/task_scorers/spotting.py)的快捷去句点分支让12.5与125相等；贪心框配对顺序也可影响结果。空串、空列表、无字同义表达在不同层有不同处理，不合并为一个“空白准确率”。

解析文本用字符2作换行哨兵并strip两端2，合成22对空例可得到满分；高文本相似分支提前返回，未必走表格结构评价。本批禁止执行TEDS后端，不能声称TEDS数值已验证。外层−1原样传递，是否下游删除样本未证；acc=reward>0是正奖励标志，.4也为1，不能叫严格识别正确率。

输出清理按字符检查重复，流式4000字符起、最终清理2000字符起且规则不同；表格保护按行，有标签外的表体坐标行仍可删。公式续行和独立等式不同处理。CLI会删除输出目录，未执行；只用抽取函数检查合成文本。读者实验保存原始输出，不能把清理后的整齐当准确性证据。

## 分子置零以后，分母仍须单独检查

[12项损失检查](../hunyuan-ocr-integration-v1/loss-denominator-v1.json)取固定[verl辅助函数](https://github.com/pspdada/verl-HYOCR/blob/24a15dab4813ce4962b43144b20da2a0a54254f5/verl/trainer/ppo/rollout_corr_helper.py)和[vanilla/agg_loss](https://github.com/pspdada/verl-HYOCR/blob/24a15dab4813ce4962b43144b20da2a0a54254f5/verl/trainer/ppo/core_algos.py)，只替换统计指标与基本masked reduction，未运行完整训练框架。

IS越界置零后response_mask不变，默认token-mean仍计这些有效词元；例子分子−19.5，源码组合除4得−4.875，论文保留token口径除3得−6.5。一次autograd核了梯度，DP仅单进程代数。全过滤PG0不能证明整个优化器与KL跳过。脚本128/1e-6与论文512/4e-6分开；旧draft入口导入已移除trainer符号的问题保留，不展开全面修上游。

## 已落盘的正文与完整设计

- [模型专题候选](../hunyuan-ocr-integration-v1/model-candidate.md)：文字、位置、结构与任务区别，视觉压缩/四轴位置、版本身份和证据边界。
- [OCR1.0带读候选](../hunyuan-ocr-integration-v1/paper-ocr10-candidate.md)：三个失败、阶段预算、定位与结构奖励、表头和输入条件。
- [OCR1.5带读候选](../hunyuan-ocr-integration-v1/paper-ocr15-candidate.md)：忠实转写、数据覆盖、两个概率比、CHAOS分母和DFlash计时条件。
- [Lab150完整设计v2](../hunyuan-ocr-integration-v1/experiment-design.md)：原创2×3卡片与5×7字形，512世界/六变体/两模式，计划3856图7712任务，独立真值和严格原始输出评分；小视觉语言模型、冻结目标草稿、恢复及CPU至八卡方案。

三候选各8节6题；含设计共7个显示公式、20个本地链接通过检查。[19项设计预检](../hunyuan-ocr-integration-v1/design-preflight-v1.json)核了729种单元格类型组合长度（READ最多48、CELLS110，含EOS）、默认151提示/407总预算与未压缩517提示/773总预算。后一消融两组改用1024上限，避免截断。64条离散选择路径、192次标量恢复通过，只是独立规则小例，未生成图像或运行神经KV。

作者自审修订了mask向量、pending语义、dropout与采样规范状态，见[审校记录](../hunyuan-ocr-integration-v1/review-notes.md)。未调用新子代理。三候选不是独立审阅通过的正式页；旧1503–1514审阅和材料B听核不扩展到此。

## 保持与接续

2753旧缓存、65历史源码、五旧Lab、21份候选锁、145正式源与51本地张量按SHA核对，结果在[preservation-check.json](../hunyuan-ocr-integration-v1/preservation-check.json)。本批只做一项求导，零神经前向、更新、GPU、推理API、权重下载、依赖安装或云GPU费用。没有改正式页/前端，没有启动浏览器或预览；全站验收留给正式集成。

下一按[adoption-next.md](../hunyuan-ocr-integration-v1/adoption-next.md)直接实施原创Lab150数据、模型与完整CPU流程，随后四正式页/交互/下载验收，再其余混元多模态、全部既定家族、Datawhale和整书验收公开。持续私有备份，不把本批完成当整书complete。
