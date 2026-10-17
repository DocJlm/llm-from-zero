# VideoMAE原文、采用实现与C1执行前材料

2026-10-17。11557f核父2943a90fed0c18363728b1821bb7806b93cc04be洁净；TimeSformer及视频5.1—5.11沿用已存成果。本批补VideoMAE，不把模型制作缩成分类排名整理。

## 正式原文实际读了什么

主源为[NeurIPS2022正式入口](https://papers.neurips.cc/paper_files/paper/2022/hash/416f9cb3276121c42eebb86352a4354a-Abstract-Conference.html)、[16页论文](https://papers.neurips.cc/paper_files/paper/2022/file/416f9cb3276121c42eebb86352a4354a-Paper-Conference.pdf)与[10页补充材料](https://papers.neurips.cc/paper_files/paper/2022/file/416f9cb3276121c42eebb86352a4354a-Supplemental-Conference.pdf)。正文PDF含参考文献与作者checklist；补充PDF的印刷页码为17—26，不另计为第二篇论文。

沿用PDF技能，ea8985启动3412，28092d确认采集/逐页抽取/原页144dpi渲染成功终态。39fc26至03854b逐两页读完全部文字；原页PNG随后逐对查看，最后单独查看补9—10。共26页文字与原页图，覆盖13表、11图、参考文献条目及checklist。没有播放论文视频、下载训练数据或运行模型。逐页具体观察与身份见multimodal-video-videomae-paper-v1.jsonl，54个原件身份在对应manifest。采集not_read保留当时状态，阅读状态另记。

采用时必须保留以下限制：

- 高掩码是特定预训练设置。小数据UCF101/HMDB51实际为75%掩码、3200/4800轮；无外部预训练数据不等于下游不用标签。
- 表3的19.5h与61.7h为作者64V100墙钟测量。解码器4层与8层消融、显存和准确率均有具体协议，不当当前设备估计。
- 作者未多随机种子重复并明确无误差条。小幅差距不能由教材补成显著性证据；每类图只展示部分正增益，不能据所画柱数估计全部174类比例。
- 重建展示、分类与AVA动作检测是不同证据；AVA还用人物候选框。小运动可能全被遮掉，补充图9的失败与成功例都保留。
- 原页有若干口径/标注疑点：图4图例13k与图注132k不一致；补图5的K400面板纵轴仍标SSV2；补2的文本表号与表题不一致；数据许可文字与脚注地址不一致。原件不修改，不从这些位置补造数据。实际采用数据前另核提供方。
- 主文参考条目42/43、52/53分别重复。参考文献阅读不计被引作品通读，VideoMAE V2也未因README有链接而计为已读。

## 采用代码与论文的连接

988cdc固定[官方提交14ef8d8](https://github.com/MCG-NJU/VideoMAE/tree/14ef8d856287c94ef1f985fe30f958eb4ec2c55d)，提交日期2023-04-24。c85d4d取得14文件3245行并核Git blob/SHA256，另有commit/tree两元数据。实际读取10份全文、3份局部、1份未读，共2108行，详见multimodal-video-videomae-code-v1.jsonl。FINETUNE.md仅缓存；engine_for_finetuning只读180—282，LICENSE/NOTICE只读开头。未把链接、搜索截断或缓存当成全文阅读。

| 问题 | 已读路径与结论 |
|---|---|
| 掩码到底多少 | masking_generator.py先固定int(ratio×HW)数量再shuffle，沿时间tile；90%在196格上实际遮176格，不是每token独立Bernoulli |
| 编码器实际看哪里 | modeling_pretrain.py先投影/加位置，再取~mask进attention；无CLS。解码器可见在前、mask在后，同步排列位置，只返回尾部mask预测 |
| cube与输出维度 | modeling_finetune.py为Conv3d(2,16,16)；16×224²得到1568位置，masked预测每块1536标量。注释有省略time因子的旧文字，以实际头维度/断言为准 |
| 两次归一化 | datasets.py/transforms.py为固定ImageNet输入统计；engine再反变换，并按每cube每通道的512样本作无偏方差、sqrt(var)+epsilon目标归一 |
| 损失分母 | 只取mask标签，默认MSELoss mean包含批次、masked块和块内每个标量；布尔选择后reshape依赖每样本等masked数 |
| 显示恢复 | run_videomae_vis.py156—170使用原图块均值/方差反归一，并保留可见内容；不能把展示颜色全部视为模型独立预测 |
| 分类与预训练不同 | finetune模型默认对完整token处理后mean pool再分类，不使用重建decoder；测试merge是每视图softmax后均值，与之前TimeSformer路径不同 |
| 实际配置 | CLIdecoder4覆盖类默认8；CLIratio默认.75，公开大数据示例显式.9。论文表9batch1024，公开PRETRAIN例64×32=2048；分别记录，不拼接 |

可视化脚本采样位置还硬编码为60起、步2、共16帧，不能以参数名认定其实际行为。本轮未执行这个脚本，也不认定论文每张图由该2023提交生成。预训练引擎有CUDA专用调用，CLI布尔参数、部分旧接口和非默认帧数等边界尚待实际采用检查；不把源码阅读声称为可直接CPU训练或完整复现。原许可与继承通知保存在快照，不随项目提交上游文件。

## 正文与C1

新增候选5.12—5.20：自监督目标、cube/tube区别、取整mask数量、decoder/标签排列、逐通道目标归一、完整标量MSE、展示统计量、训练/推理成本和小数据协议。b6c25a、69c2f3完整分段复读；8f6e8d澄清“像素构造目标”和“可见项进入注意力层”，避免误称原RGB直接为目标或所有图块投影都被省掉。静态v8为5节标题53小节、152公式42显示、9表4代码、12来源，零warning；现代视频语言模型仍待补，第5节未完成。

Lab107新增C1_VIDEOMAE_SPEC_V1.md及作者生成器/输入/预期共四原件。26f664只用标准库生成192个坐标标签、10个正常用例和8种拒绝输入。8f6e8d的22项检查仅验证材料关系、标签手算、归一化方差、MSE分母与正文算术，不导入NumPy/Torch/上游。两JSON的actual_results仍为null，没有处理器、拒绝边界执行或真实模型结果。

C1下一步先验证四件冻结身份，再实现处理器：M01—M04实际执行已读上游24行mask生成器；P01—P06执行本项目显式CPU张量合同。两类证据分别标记，不冒称上游训练引擎或编码器已执行。按规格保存第一次失败与实际mask/标签，拒绝覆盖原结果。C1通过也不代表整体C、真实视频语义或D多GPU设计验收。

未重跑A/B媒体或旧语音实验，没有下载权重、安装、GPU作业或新代理；正式1611仍无，站点235内容+7导航未构建/公开。先完成C1首次核对，再继续现代视频处理器/原文、第5节余项、第6—8节、C其余实现检查/D完整设计、六解答、交互和正式站点验收。完整Goal保持active。
