# CAI 三篇草稿与 Lab 22 冻结交接

2026-09-19。已完成根代理分配的有界制作，未写入 docs，未改共享 catalog、站点配置或运行全站构建。

## 交付路径

| 草稿 | 预期由根代理集成的位置 | ID / order |
|---|---|---|
| `research/reading/claude-constitutional-drafts/model.md` | `docs/zh-cn/models/claude-constitutional.md` | `model-claude-constitutional` / 106 |
| `research/reading/claude-constitutional-drafts/paper.md` | `docs/zh-cn/papers/claude-constitutional.md` | `paper-claude-constitutional` / 106 |
| `research/reading/claude-constitutional-drafts/lab.md` | `docs/zh-cn/labs/constitutional-feedback.md` | `lab-constitutional-feedback` / 108 |

每篇六道详细解答，18 道均使用 `<details><summary>展开解答</summary>`；模型专题限定早期 CAI 方法，未冒称完成当前 Claude 全家族调查。原始计数、推算、构造输入和真实标量更新分别说明。

实验代码：

- `labs/22-constitutional-feedback/constitutional_feedback.py`
- `labs/22-constitutional-feedback/check_examples.py`
- `labs/22-constitutional-feedback/README.md`
- `labs/22-constitutional-feedback/validation/default/report.json`

实验用 Python 标准库归一化两选项概率、夹取标签，计算成对 BCE，实际更新两个独立标量分数。含对调 A/B 一致性与初始 p=0.8 时软硬目标方向相反的反例。没有模型生成、API 或大规模训练结果。

## 实际检查

`python -X utf8 labs/22-constitutional-feedback/check_examples.py`：15 项通过，含两个参数独立数值差分、手算 SGD、两参数差值系数 2、驻点、过大学习率、CLI 输出保护。

默认脚本实跑：夹取标签为 0.6，分数 0/0 更新为 0.05/−0.05，p 由 0.5 到约 0.524979，损失由约 0.693147 到 0.684397。报告包含构造输入、边界与脚本 SHA。

`node research/reading/claude-constitutional-validate.mjs`：三篇 frontmatter、实际 catalog 先修 ID、相关页、内部链接、先修图、18 对折叠解答检查通过；84 个行内/展示公式渲染通过，生成 HTML 的 Vue 编译通过。这里使用站点现有 KaTeX 配置检查函数，但不写共享 catalog，也不替代全站浏览器/移动端验收。

根代理独立核查后修正了图 5：三列使用分别由无害性、帮助性、混合比较训练的 52B 人工反馈 PM；每列固定对应评估器，不是同一个 PM 的三个输出。`primary.md` 与 p9—12 台账同步修正。图 7 的同一个 harmlessness PM 说法保留。8,135 条比较按原文缺失标签的措辞保留为另一组比较。

冻结哈希在 `research/reading/claude-constitutional-draft-freeze.json`，结构与渲染结果在 `claude-constitutional-draft-validation.json`。根代理可接管草稿进行集成与最终审校；子代理不再修改这些草稿，除非收到具体后续修正任务。

## 研究范围仍然分明

34 页 CAI v1、全部页图和附录实际读完；官方 2023 原则博客正文/尾注/两原图读完。19 张 system card 为索引入口，正文未读；2026 新原则仅留入口。此前 Datawhale 余项仍保留。用户整书与公开发布目标没有在本包完成。
