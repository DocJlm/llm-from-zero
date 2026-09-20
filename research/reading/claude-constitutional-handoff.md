# CAI 原文研究包交接

2026-09-19。仅研究包完成；用户总项目、Claude 当前家族调查和后续站点制作仍在进行。

## 完成范围

- 固定 `2212.08073v1`，34 页文字与全部 34 页渲染图，图 1—12、全部附录与示例完成实际阅读。完整 SHA 与逐段阅读范围见两个 `claude-constitutional-reading*.jsonl`。
- 官方 2022 研究介绍、2023 constitution 博客全文与尾注；博客两幅原图通过浏览器直接查看，包含完整流程图。2026 新 constitution 只留入口。
- 官方 system-cards 索引 19 项盘点，保存名称、月份与原始链接。所有下游卡片依然 `entry_only_unread`。
- 形成 `claude-constitutional-primary.md` 原始证据综述、`claude-constitutional-lab-design.md` 缩小实验设计、版本清单 JSON/Markdown。
- 标准库算术脚本与 14 个针对性检查全部通过：软目标归一化、交换一致性、数值稳定性、CE 梯度有限差分、最优点、有限候选策略最优性和人为代理奖励失败例。结果明确标作原创构造算术，未调用 API、加载权重或运行上游训练。
- 4 份源文件 SHA/字节数与采集 manifest 一致；34 页台账无遗漏、无重叠。该自动检查仅验证记录与缓存一致，不把文件存在当阅读证明。

## 建议纳入本书的具体内容

1. 五个角色分开：生成器、SL 策略、AI 标签模型、PM、RL 策略；帮助性标签依然由人提供。
2. SL 使用四轮全部修订，不只最终一轮；概览图简化处回查 §3.1。
3. CoT 标签 40—60 是目标软化；可用 `p-q` 展示力度与方向，而不是泛称削弱学习率。与 PPO ratio clip、MiMo-V2 ratio discard 分开。
4. 多轮修订提升无害性代理分，但纯帮助性会降；批评本身也可能错误或多余。
5. HH 的旧 PM 规则与本次非回避评审不同，RL 起点也不同，不能把 Elo 差额当监督来源的纯因果效应。
6. 附录展示较好者仍可能不合格；用两条均错的原创算术回答教学，比搬运危险样例更合适。

## 保持未完成的范围

- 被引 RLHF 论文、作者配套仓库与完整绝对超参数未在本包通读；不能声称完全可复现 52B 训练。
- 当前 Claude 全系列系统卡、2026 新 constitution 正文仍待后续安排。索引最新月份 September 2026 的 Fable 5.1 / Mythos 5.1 仅代表索引入口，未核能力与供应状态。
- 原 Datawhale 分工余项保留，不因这个研究包取消。
- 根代理已追加三篇草稿与 lab 22 制作，下一阶段限定 `research/reading/claude-constitutional-drafts/` 与 `labs/22-constitutional-feedback/`，不会擅自移入 docs 或运行共享构建。

## 检查命令

```bash
python research/reading/claude-constitutional-check.py
python research/reading/claude-constitutional-finalize.py
```

前者 14 项通过；后者核对源哈希、34 页范围并生成明确标注的算术输出。采集脚本保留已存在源文件，不覆盖固定快照。
