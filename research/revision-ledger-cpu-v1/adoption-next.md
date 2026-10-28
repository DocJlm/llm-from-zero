# 接入通用Mistral正式页面

Lab162完整CPU A包已落地，20文件/21成员ZIP，1024世界32768案例131072规则输出；独立核验与隔离重跑六产物逐字节一致。B/C/D完整设计保留，训练入口未实现；不要把规则全对写成模型已学会。

下一步以现有早期Mistral四页、现代小模型三页和本批Lab162为保全基线，制作通用Mistral家族、原文带读、修订单实验三份自足正式内容。先检查catalog已有ID/路径，拟文件可为`models/mistral-general-models.md`、`papers/mistral-general.md`、`labs/revision-ledger.md`，避免重复旧专题。

家族页覆盖Small2409→3/3.1/3.2→4、Medium3/3.1→3.5、Large2402/2407/2411→3→4披露，保持版本日期、参数、模态、许可、API生命周期与开放权重状态区别。模型卡和博客空表/缺图的补证保持各自来源；Large4集合空不当权重可用证明，Large2407门禁配置未取得不冒充2411配置。

原文带读用具体问题串起参数口径、低秩缓存、softmax/shared、推理档位、原生图像标记与EAGLE融合/共享，至少给可手算例与完整练习答案。Small4固定HF/native score系数差异必须保留为范围限制，不承诺跨后端等价；不把tokenizer文件130072词条下载当通读。参考research/reading/mistral-general-primary-v1.md、mistral-general-adopted-v1-phase1.md和mistral-general-backends-v1.md。

实验页围绕“先找有效修订，再核引用”，链接CPU包与完整B/C/D设计、KV缓存、MoE和评测可靠性。交互可做事件到达/撤销/有效引用与缓存/专家/额外draft参数两个有明确教学用途的工具，避免只有参数罗列。真实ZIP加入docs/public/labs/revision-ledger并验证实际浏览器下载字节；在正式接入后做适当测试、build与阅读/搜索/书签/进度/移动端/暗色/键盘验收。

继续Magistral及其余模型家族、17方向、Datawhale逐篇实际阅读和全书最终验收。持续私有commit/push，完整首版验收之前不公开仓库或Pages；Goal保持active。旧hydration与大chunk性能门不能因本批通过而关闭。
