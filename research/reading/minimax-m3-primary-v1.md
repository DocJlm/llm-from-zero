# MiniMax M3 / M3.1 与 MSA v2：固定来源研究批

2026-10-23，父提交00b34bcd。本批有实际阅读、推导与有界检查进展，Goal保持active。正式内容仍305+7；两份候选尚未接入正式站点，不把研究成果或私有push称为全书验收。

80份远程源文件取得成功、205个缓存文件有SHA；最初两个8MiB上限失败均保留，后有界重取成功。来源、固定版本、逐文件状态见[清单](../manifests/minimax-m3-primary-v1.json)与[80条阅读/元数据记录](minimax-m3-files-v1.jsonl)。两个临时签名重定向的查询串已从可提交采集记录中移除，保留稳定请求URL、状态、内容SHA和原URL哈希。

M3/M3.1发布正文107/34行已完整读，含评测与推广段落；M3 HF全文、M3 Git/MXFP8完整差异、M3.1英文正文/代码/15行表/全部说明、中文正文/代码/说明与FlagOS指南已读，中文重复HTML表不另计通读。固定配置与差异、三预处理器、模板、tokenizer/special/generation/preprocessor、DSpark配置、许可与两份eval YAML按实际范围读；相同文件SHA映射去重。权重索引只结构提取，没有张量权重下载。详[技术观察](../minimax-m3-primary-v1/source-reading.md)。

MSA v2的30页文字逐页读完，包括参考文献，**不代表引用的论文也读过**；查看原页PNG1–12、22–30共21页，14图6表19公式及算法1均核对。9个纯文字/书目页未看PNG。转换时34个残留代理码点没有猜替换，数学以原页核对。详[逐页账](minimax-m3-pages-v1.jsonl)与[论文笔记](../minimax-m3-primary-v1/paper-reading.md)。

12张静态技术图完整看完，长图13个重叠裁片覆盖全高；两GIF分别297/380帧，只查看各5帧，不称完整连续观看。详细逐图观察见[媒体记录](../minimax-m3-primary-v1/media-reading.md)。M3 OSWorld概览75.2、详细表70.06、HF75.2保留冲突；ALE整套成本与Automation/DeepSWE单题成本、各自日期/harness分开。17条旧Datawhale/API阅读仅映射，没有新增Datawhale通读信用。

MSA根README、CuTe README、adapter、pyproject/requirements、LICENSE/NOTICE完整静读；SM100、D128、CSR与decode尾页等合同已记录。**没有完整CUDA源码审阅/运行**，adapter同时传page_table与cu_seqlens_k的文档差异仍需看实际interface，不能先断言错误或兼容。第三方指南链接、品牌图、全部动画帧与未采用演示不扩张成全面审计任务。

一次`check-contracts.py`退出0，253检查通过，23次成功模板渲染；覆盖因果预算/全选退化dense、排序与合并、教师概率平均及条件化、2次KL有限差分、相对召回分母、attention FLOPs公式估算、M3/M3.1角色/工具/effort合同、4个已读resize纯函数。没有完整processor导入、tokenizer编码、模型前向/反向/更新、GPU、云费用、新依赖或新代理。输出见[contract-checks.json](../minimax-m3-primary-v1/contract-checks.json)。

本批交付[模型候选](../minimax-m3-primary-v1/model-candidate.md)、[MSA带读候选](../minimax-m3-primary-v1/paper-candidate.md)，各8节6答案；[完整8节实验设计](../minimax-m3-primary-v1/experiment-design.md)明确原创512世界、world级划分、因果选块/KL/LSE、微型训练、CPU/1/2/4/8GPU、真实计时、恢复、失败与便携交付。世界生成/模型训练/多GPU仍为设计，不由算术检查升级为已运行。

**新状态**：M3.1官方HF固定9e7ebacac350497ad4a1272a2e817639bf11561c已公开非gated，有48根权重分片+1DSpark；10月19日发布稿的“稍后开放”不能继续描述当前状态。创建时间不等于首次公开日期。M3.1全稀疏注意力仍保留前三层dense FFN，MXFP8与NVFP4混合，旧thinking_mode不控制新模板。

下一步为采用接口的定点核查、原创Lab140便携实现及M3/MSA正式集成，再继续其余MiniMax/多模态/其他家族/Datawhale与整书最终验收公开。完整训练与GPU仅按既有范围设计，不新增强制昂贵实跑条件。B音频用户试听确认沿用，无须重问。维护字节保护、739旧缓存和57个Lab139文件、所有命令终态见本批acceptance；无新浏览器/预览/网站构建。
