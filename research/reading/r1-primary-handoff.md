# R1 原文包交接（供1109）

2026-09-20，rl_foundations_primary。当前交付是研究包，尚未写1109正文、做实验或公开部署。未改docs、labs、旧冻结包或Git。

## 接收顺序

1. 运行 `python research/r1-primary-freeze.py --verify`，核固定产物、缓存和依赖哈希。
2. 读 `r1-primary-versions-and-release.md`，先区分arXiv v1/v2、Nature和仓库。
3. 读 `r1-primary-teaching-notes.md`，含训练阶段、奖励、蒸馏、资源、证据边界和1109教学顺序。
4. 按 `r1-primary-v2-pages.md` 和 `r1-primary-figures-tables.md` 回到具体页/图表。
5. 阅读状态与实际获取情况分别在 `research/manifests/r1-primary-reading-status.json`、acquisition/official-links/release-metadata和执行记录；获取manifest的初始unread不能当最终状态，也不能仅靠freeze证明科学结论正确。

## 已完成范围

- 官方arXiv核实当前v2，2026-01-04；固定PDF 86页，SHA `b191b0a365a64b4ab2791d117069ed17a2933d03554a662ced58b37df52018f4`。
- **v2全部正文、附录、图表和书目p1–86实际阅读**。18图、32表、8个Listing均有范围记录。p52文字乱码，已实际看高分辨率50语言图；不能将其TXT当可用文本。
- v1固定PDF 22页，实读p1–16；p17–22仅定位首行，未把旧书目/贡献名单标全文已读。方法/评测相关旧段落对应已记录。
- Nature HTML的技术正文、全部Methods、Data/Code availability及扩展图注、版本/许可元数据实读。单独Nature补充PDF/peer review未取得并未计读。
- 固定官方仓库commit `0cf78561f1d51c84a21b2190626b21116d5c68bb` 的README/LICENSE完整读；当前完整tree和官方Zenodo元数据已核。没有下权重、跑上游、调用模型或任何新数值实验。

## 进入正文前必须保留的边界

1. Zero跳过初始SFT，已有V3-Base预训练；p13明确预训练中有自然推理文本。不能写零数据、随机初始化或从未见过解答。
2. p6图2两次SFT均从V3-Base重新开始；Dev2产生数据，不是其权重直接做第二次SFT。蒸馏六学生在各自底座上做SFT，报告发布版本没有RL。
3. 准确性+格式奖励、语言一致性、一般任务模型奖励分开；拒绝采样还用了V3裁判。不能把Zero无神经RM推广到R1全链。
4. 第一RL epsilon=10在v2 p7及Nature均如此，不擅改为.2；输出级简写、逐token/长度归一化、零方差与实现细节仍有空白。不能混入DeepSeekMath G64/β.04/max1024配置。
5. p9阶段表有能力退步；p16 PPO λ1接近GRPO；p61小学生数学胜出不等于全面胜出。曲线/表支持有限条件观察，不替作者扩大因果结论。
6. p35–37的$294K=147K H800 GPUh×假设$2，是所列Zero/SFT造数据/R1口径，不含基座预训练/完整研发账本；“约4天/80h”不完全一致，不补精确账。
7. AIME pass@1、pass@64和cons@64不同；FRAMES p72用Oracle上下文，无检索器实测。长输出/反思词/aha样例不直接证明内部推理机制；长度上限在8.2k处人为增大。
8. 原始R1与后续产品/权重分开；这是2026上传的论文v2，不是R1-0528或新模型“R1-v2”。

## 尚未确认与发布措辞

Nature称有数据samples，arXiv p66留xxx，当前仓库tree无单独数据/训练代码；Zenodo元数据是软件ZIP，内容下载403、tag API限额，未核内部样例。可以写“未确认完整训练数据和训练系统已公开”，不能写“从未提供任何样例”。

README部分基线与论文不同（LCB、QwQ）；v1 zero-shot描述与v2附录few-shot示例、DROP解析说明与F1也有待核处。缺少官方执行协议，不擅定差异原因。Nature单独补充PDF、peer review、本轮HF配置和完整V3源码不在阅读范围。

本包没有实验结果；检查只验证资料版本、页数覆盖、图表索引和文件一致性。root可将研究笔记/manifest/工具脚本私有备份；`.references/r1-primary/`原文、图片与缓存不提交。完整包应经root接收后再用于正文。
