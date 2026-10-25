# 从Seed-OSS候选与机制核查继续

本阶段两篇候选/八节实验设计和43项检查已落盘；正式369+7不变。阅读入口：`research/reading/seed-oss-primary-v1.md/jsonl`，源锁：`research/manifests/seed-oss-primary-v1.json`，验收：`research/seed-oss-primary-acceptance-v1.json`。全文论文/Datawhale新增均0。

1. 按`experiment-design.md`落地Lab158双计数器数据、独立100状态评分、逐token计数器和明确标注的脚本对照。先落实有效输入与预算整数验证、0预算预填/真实新生成划分、拒绝未知/重复ID和截断全分母；不继续扩张成vLLM或Transformers全框架审计。
2. 实现原创小decoder的扩宽Q与GQA、输入/目标词表、SFT诊断和12与5+7恢复、输入专用包项目外复核。soft提示、外部强制转入答案、硬总量截断分开；强制控制token不伪造为采样或logprob。完整CPU三seed与多GPU仅设计也须保留真实未执行状态，不为交付默认跑昂贵训练。
3. 整合Seed-OSS模型专题、原始资料带读与Lab158正式页；按全书约定添加形状/预算交互、来源/修改说明、下载、本地搜索/导航/公式/移动端/书签/进度验收。这里带读的是模型卡与代码，不给新增论文信用。旧早期Thinking三页/Lab157保持。
4. 然后处理Seed1.6/1.8/2.0/2.1等现代卡与11分支队列。Seed1.8/2.0/2.1 PDF仍只是缓存，需真实逐页文字/图表；不要因目录或下载补成已读。再接其余批准家族、小模型/数据/系统、17方向和Datawhale逐篇/Notebook/练习去重。
5. 每批成果持续commit+push私有仓库。全书完整验收后才公开仓库和Pages并做线上验收；Goal保持active，不能以候选、局部通过或备份代替complete。

现有授权：1503–1514并行审阅和Lab114旧试听已完成；不要扩成新子代理或新试听要求。本阶段未开启浏览器/预览、模型服务或新代理；所有命令会话已结束。源快照`.references/`不提交，不下载上游权重、不安装依赖、不产生默认云费。
