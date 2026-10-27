# 从已完成CPU包进入正式网页

本批先完成了正式接入所需的独立数据、规则和算术包。不要再把完整数据写为“尚未生成”，也不要把B/C/D训练设计写为已运行。`labs/160-label-window/README.md`与reference-run是当前事实；原始teaching-design保持历史状态，DESIGN.md头已解释差异。

1. 接续上一批adoption-next的三篇正式页，建议`models/mistral-early`、`papers/mistral-7b`、`papers/mixtral`；新增`labs/label-window`实验教程。落地前查slug/id冲突。以抽屉标签具体问题串起GQA、窗口/层间传播、cache身份、Top2输出门和参数/路由分母；每页自然展开，避免拿链接代替解释。
2. 两个原创交互建议分别聚焦窗口/层间可达/物理槽位与Top2归一/错误质量/重复分母。采用页面内静态Vue组件导入，避免旧全局异步组件导致跨页锚点偏移。字体继承reader设置，表格td/th也继承，检查22px正文与移动横滚。
3. 使用当前CPU包的已知算例与独立Python参照核JS计算；不要重报新论文或Datawhale信用。已有ZIP为`research/label-window-cpu-v1/package-v1/label-window-v1.zip`，23成员，523217字节，SHA256 `646fa822b817542a14266069b3506786fcd9ec727421751556fdb0a45057d9df`。正式接入时复制到docs/public，构建后做真实浏览器下载核对，不把本批隔离解压当网站下载测试。
4. 三篇模型/论文页复用两报告22页和采用源码3030行既有阅读；保留7B的NQ例外、Mixtral完整32K非SWA、两报告同名7B行不同、GSM8K协议差异、BOLD分母与未公开训练细节。历史实现W+1、无cache掩码、短prompt与生成长度等反例仅按已核范围解释。
5. 完成正文、链接、公式、导航/搜索、两主题四宽度22px布局、交互、进度/收藏、锚点、代码复制与下载核验，明确本批正式验收状态后持续私有push。接着按mistral-intake-v1家族队列进入Ministral3等现代分支；全书目标不缩小。

旧hydration单次警告原因、全书大chunk性能门、其余家族/17方向/Datawhale和完整首版公开验收均未关闭。本批无神经训练/GPU/新代理/新试听/网站构建与预览。授权的旧1503–1514审阅与Lab114听核已有处理，不重开相同询问。
