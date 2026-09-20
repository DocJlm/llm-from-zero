# 1001 完整候选交接

状态：正文与作者检查完成，待 root 独立审校和正式接入。未改 docs、1002、Lab52、旧 freeze；没有提交、push、发布或模型训练。

## 完成内容

候选 `research/reading/sft-drafts/choosing-adaptation.md`：

- `id: course-choosing-adaptation`，`order: 1001`，`part: 第十编 · 微调与后训练`。
- 同一原创列表笔记比较原文训练、问答示范、手工附材料、检索附材料。
- 已有权重/模型阶段、继续预训练/DAPT/TAPT/SFT，以及历史 RoBERTa MLM 的适用边界。
- 条件 likelihood 的链式推导、全序列多出的输入项、问题可见但不直接计分、回答/全 token 分母算例。
- 固定生成模型 RAG 与训练的组合；检索/理解/格式错误的诊断。
- 监督目标和可训练参数两轴；LIMA 假设与知识/行为不能硬分的解释。
- 120 条 × 3 轮 × 10 回答目标的预算、条件原始张量资源账、开发/保留任务及维护成本。
- 6 道完整解答，2 个独立可运行标准库 Python 块。

正文 SHA256：`08ec51ae9fc8c1f94534b29e55fb65a6ada4a8ba26668ddc1777bb2ac05c6baf`。

## 作者核验与记录

- `research/reading/adaptation-intro-author-reading.md`：5 篇已有主线全文、协作研究实际使用范围；本人另回核 10 个原 TXT 页/3 个 PNG，而非重读整组论文。
- `research/adaptation-intro-check.py` 与 `research/reading/adaptation-intro-checks.json`：17 项通过，包括两个正文块实际执行及练习数字、内链。
- `research/adaptation-intro-math.mjs` 与 `research/reading/adaptation-intro-math.json`：6 块/40 行内公式严格通过，6 答案。
- `research/adaptation-intro-freeze.py` 与 `research/reading/adaptation-intro-freeze.json`：新包产物、依赖记录和实际回核原页身份；校验不会将哈希读取记为正文阅读。

检查不包含网站构建、移动端、实际模型推理或训练、LoRA 源码审计，也不代表全书验收。

## 接入时待处理

1. 正式路径由 root 按第十编最终目录安排。现有 `/zh-cn/...` 内链均已指向存在正文；末尾用文字引入 1002。
2. `related` 已填写 `course-chat-templates-labels`，对应现有候选 `sft-drafts/chat-templates-and-labels.md`。它尚未接入正式 docs；接入时补前后章节链接并一起核导航，不把这个候选状态说成当前网站链接可用。
3. 后续 LoRA 和资源章节可以补互链；本章不擅自写未确认的路径。未写 Lab54 或其他不存在的运行命令。
4. 原稿侧保留真实审核状态；root 修改后另存新审校身份，不覆盖这份作者报告以伪装修改前后都已检查。

父代理 DAPT/TAPT 冻结 `domain-adaptation-primary-freeze.json` 的 SHA 为 `ca8d1e8cc1813832839eff09aeca2afe301ce8f936479d27b62aa58bd6374f80`。其 19 页全文/28 个源码文件属于合作阅读，不记成本人阅读。InstructGPT、LIMA、LoRA 已有研究均保持原身份，本次只读相关资料。
