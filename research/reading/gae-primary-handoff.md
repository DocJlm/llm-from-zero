# GAE 一手全文研究交接

日期：2026-09-20。用途：1103 的原文依据与教学设计，尚未制作正式章节或新 Lab。

## 完成范围

- 官方 arXiv 当前版本核为 [1506.02438v6](https://arxiv.org/abs/1506.02438v6)，修订日期 2018-10-20；v1 是 2015-06-08，论文列为 ICLR 2016。固定 PDF SHA256：`5aa736ccf3517a1f36d0ca8146982e69beaf9a2bdccac2ae324f780743bc045e`。
- 本人逐页全文读完 14 页 TXT 和 14 页 PNG，包括 Appendix A/B、脚注、证明、全部图表与参考文献条目；p10–11 另看 170dpi 图。参考文献中被引用论文不记作全文已读。
- 作者明确指定的历史实现固定为 `joschu/modular_rl@50cdfdf375e69d86e3db6eb2ad0218ea6aebf371`，2016-04-27。作者 Gist 指明此提交，README 引用 GAE；尚不能确认就是论文各实验的代码。独立协作审读 7 个相关文件，3 个全文、4 个范围；本人复读 Gist 全文与 `core.py:49–148,393–440`、`agentzoo.py:33–50`。所有人具体范围分别保存，没有混成本人全文阅读。
- 固定输入与预算先保存，再运行原创标准库 Fraction 检查：55 项全部通过，108 条枚举路径；无模型、自动求导、RL 环境或训练。独立审读者另手算 §2–5 核心关系，没有重跑同一检查。

## 建议从哪里开始写 1103

`gae-primary-paper-notes.md` 已按“两步奖励 → 旧价值预测 → TD 差额 → 向前带回误差 → baseline/策略梯度 → k 步与 λ → 终止/截断 → 价值目标与真实证据”组织。

先用奖励 `[1,2]`、旧 V `[1.5,0.5]`、γ=.9、λ=.8：真实终止时残差为 `[-.05,1.5]`，第一步 GAE 为 `1.03`。如果只是在这里停止收集、实际末状态 V=4，第一步变为 `3.622`。两组使用同样的奖励，读者容易看出末状态处理改变了什么。

主线需要明确保留的条件：

1. **γ-just 是 score 加权期望正确。** 它不要求估计优势在每个状态动作上无偏，也不把 γ 引入的原目标偏差撤销。Q 条件无偏、baseline 只用动作前历史，是原文 Proposition 1 的充分条件。
2. 原文 `g^γ=EΣ score×A^γ` 没有外层 `γ^t`。普通未加权轨迹上的起始折扣目标 `EΣγ^t r_t` 梯度需要这项；若改用折扣状态占据分布，必须说明权重已经放进分布。
3. exact V 是保证 γ-just 的充分条件，并非所有可能分布中的必要条件。共同后继价值误差可以在 score 期望中抵消，非对称误差一般不能。不要照抄原文 only/otherwise 成为充要定理。
4. 有限 λ 混合最后一项权重是 `λ^(L−1)`。截断无限混合会漏尾部质量；末优势初始化 0 不等于末状态价值清零。真正终止、收集截断、下一条记录是否属于同一轨迹，是不同的问题。
5. 完整终止轨迹 λ=1 时错误 V 只留下当前状态 baseline；有限非终止片段还可能有错误尾值，不能沿用前一句的无偏保证。
6. GAE 是 actor 的优势系数。`V_old+GAE` 只是可选 critic target。原文 p7 主实验使用折扣 MC 目标，脚注 2 另讨论 λ 目标。固定算例的两个目标 `[2.53,2]` 与 `[2.8,2]` 并不相等。
7. 用旧 V 固定本轮优势的统计含义，与策略 loss 中停止优势梯度的计算图含义不同。先 fit V 再更新 actor 也可能正确，只要 actor 用的仍是已固定旧优势。

## 论文与源码不能混写的地方

- 论文实验是 cart-pole 与 MuJoCo 控制任务的 GAE、TRPO、价值信赖域组合；不能单独归因给 λ，更不能称作 LLM 实证。中间 λ 较好的曲线不能推出 `.95` 是通用最优值。
- p10 Quadruped 正文 λ 集合 `{0,.96}` 与 Figure 3 的 `1,.96` 不符；standing 正文 γ=.995 与 Figure 4 图例 .99 不符。保留疑点，缺少原实验配置时不替作者选择。图例、图注及误差棒定义边界在图表账。
- 旧实现未结束片段使用最后已存动作前状态的 `b[-1]`，不是实际末观察 `V(s_T)`；return 没有末值 bootstrap；critic 又把目标混成 `.1×return+.9×V_old`。这不是本书新实现的标准模板，也不是论文 MC 和 λ 目标可以互换的证据。
- 单个旧 Gym `done` 对哪些 wrapper/time limit 生效，本次没有审计；没有执行或安装上游。上游训练日志、视频及原实验精确源码映射仍未知。

## 文件入口

| 文件 | 用途 |
|---|---|
| `research/reading/gae-primary-paper-notes.md` | 完整技术与教学笔记，含条件期望、误差式、有限混合、实验边界 |
| `research/reading/gae-primary-reading-ledger.json` | 本人 14 页真实页账、页图身份与代码复读范围 |
| `research/reading/gae-primary-figures.md` | 全部图表、算法框、网络/资源口径、原文不一致 |
| `research/manifests/gae-primary-acquisition.json` | 下载时的版本与获取清单；保留当时未读状态，不覆盖成已读 |
| `research/reading/gae-primary-code-modular-rl-2016.md` | 独立代码阅读、精确行范围、历史实现边界 |
| `research/manifests/gae-primary-code-snapshot-2026-09-20.json` | 固定提交、作者 Gist、文件/归档身份及未读清单 |
| `research/reading/gae-primary-check-design.md` | 运行前固定输入与预算 |
| `research/gae-primary-check.py` | 原创标准库算术实现 |
| `research/reading/gae-primary-check-results.json` | 55 项结果和全部 108 条路径 |
| `research/reading/gae-primary-math-review.md` | 独立手算审读结论与真实范围 |
| `research/reading/gae-primary-paper-notes-math-read-v1.md` | 审读者读取时的原字节快照，不是最终教学笔记 |
| `research/reading/gae-primary-freeze.json` | 本次产物、来源、检查及阅读范围的 SHA 冻结 |

检查结果 SHA256：`9feb98ae76075dfdaf883f43a5e32c18d370d184162fa2b051dd8d361b3e5483`。

最终笔记 SHA256：`18c3ce77304ffd09d684f87b10bf08ca3ecfe3b17220dcbc431bf27a0c9a8d41`。

审读版本到最终版本只有两处文字修订：去掉首个算例后的多余 `+` 并补空行；把“就已经改变期望”收窄为“一般会改变期望，并非无偏变换”。公式、输入和结果没有变化。旧版由两处纯逆替换重建，核验 SHA 完全匹配独立记录的 `263025b7fefd2560e68c64452537a79cdb7305fae80e8f366c86e1b908de6029` 后存档；独立审读记录原字节不变。

## 可复核命令与未验项

运行 `.venv/Scripts/python.exe -B -X utf8 research/gae-primary-freeze.py --verify`，只复核包中身份与记录，不重跑实验。冻结脚本另核 28 个归档成员的字节身份；归档清单校验不等于这 28 个文件全部已读。

不包含：正式 1103 网页、token 级 GAE Lab、真实 RL 训练、MuJoCo 复现、现代 PPO 库审计或硬件速度测试。补充视频页面当前返回 Google 登录页，没有观看视频。引用文献、归档中未读文件及指定范围外代码均没有增加已读声明。本轮未改 docs/labs/旧冻结，没有 Git 操作。来源快照保留在 `.references/gae-primary/`，不作为待提交内容。
