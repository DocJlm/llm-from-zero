# Seed视觉来源的直接接续位置

本批是有明确缺页的阅读检查点，不是两篇全文完成。先检查reading-summary与reading/seed-vision-primary-v1.jsonl；不要重复把已读页算新信用。

1. Seed1.5-VL v1：已读1–32和67–77；接33–43引用目录、44–46贡献、47–66定性与失败案例。被引论文只读书目不计其全文。附录图9–28的可见输入、模型回答与失败标注都需实际查看；媒体仍按是否真正观看/试听区分。
2. BAGEL v3：37页全部正文待读。PDF/逐页UTF-8文本/1800长边图均已在忽略目录固定。仓库a2fa77dd、HF5019f57身份已核；原始README、TRAIN、EVAL、LICENSE、模型卡/配置待全文阅读。官方博客正文待读，项目页只有HTML空壳；不能把已下载改成已读。
3. 看完报告再选公开实现中输入预处理、理解/生成双路、注意力与位置、采样条件/CFG、训练标签及评测入口的必要路径。按具体文件与行范围登记，不要求无关依赖全面审计；不开API、不下权重、不默认产生GPU费用。
4. 复用已有1617课程与Lab113的Janus/Chameleon/Show-o/Transfusion主线。此次只是复核两正式页开头与Lab113 README前90行，不新增上游阅读信用。Lab113的一段旧状态已修；不得覆盖其数据、四次optimizer有限检查或1446真实模型请求的未运行状态。
5. SeedVL可采用差异：原生分辨率→平均池化、帧/空间token预算、长尾tradeoff、局部缩放与指标口径、混合RL。已有image-resolution-and-documents、video-time-evidence、visual-evidence-evaluation、checking-model-judges等入口避免重讲整套基础。BAGEL的新增价值须等实际全文与实现核查后确定，不能先凭摘要写共享参数或世界模拟能力结论。
6. 原创12组检查已通过，输出是算术/有限反例而非模型复现。详细CPU→多GPU边界见experiment-design-addendum.md；正式附件选择待两条来源读齐后定。
7. 正式386正文+7导航保持。旧Seed形式数学14正式文件、105 Lab文件和349上游摘要需在封存时复核。全书未完成，持续私有commit/push，保留性能与发布前时效门，不公开、不标Goal complete。

当前无预览、浏览器、训练或后台下载在运行。下次从新私有提交及上述缺页接续；若同阶段增加阅读，应追加新批次/新检查点，不改旧记录以制造早先已读。
