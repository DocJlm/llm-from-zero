# 第一阶段后的直接接续

不要重跑已通过的小网络或未改动网站。第一阶段封存的是卡片/配置/HF有限机制与完整实验设计；六份vLLM待核代码已下载在本命名空间，不能写成已读。后续研究记录使用新命名空间 `research/mistral-general-backends-v1/`，沿用已有固定快照并引用校验值，不覆盖本阶段证据。

1. 读vLLM v0.32.0固定5df63a7203cdb9328d824a27b682e77c7b9928be中 `mistral.py`、`mistral3.py`、三EAGLE文件与 `deepseek_v2.py` 的实际采用范围。后者不要扩大成全部DeepSeek系统审计：沿MLA、YaRN、位置温度、MoE与draft依赖按需精读，未读范围明确列出。
2. 查Medium原生image_break/end=-1的mistral-common/Pixtral序列化；HF processor保留IMG_BREAK/IMG_END字符串，列表无ID映射时不能猜其tokenID。只跟本书会采用的路径；不安装Vibe、不运行卡片的模型服务/下载权重命令。
3. 与当前HF Mistral4的低秩缓存、YaRN score缩放与query温度分别比较。允许保留后端差异/未知，不用类继承关系代替实证。EAGLE的层数、输入融合、target IO和cache长度需独立讲清，不把num_speculative_tokens直接当每轮接受数。
4. 按 `teaching-design.md` 落地Lab162原创修订单A包：完整1024世界/32768案例、独立核验、错误规则、非法输入测试、输出/manifest/隔离重跑。当前设计微核查是256世界/1024案例，不能替代完整包。
5. 再制作通用Mistral家族、原文带读与实验三页，接入交互与下载，做必要的build/浏览器验收；当前18卡片/12图与数据可复用。Small3.1博客空表、Small4博客缺图在卡片有补充，不改变当时上游阅读状态。
6. 继续Magistral、其他模型家族、17方向、Datawhale实际逐篇阅读与全书终验。完整首版之前仓库私有、Pages不上线；持续有意义批次commit/push的授权有效。

已处理的旧用户确认仍有效：1503–1514独立审阅授权与Lab114原创音频完整听核记录，不重复征求。该授权不能自行扩展为新的任意代理任务。
