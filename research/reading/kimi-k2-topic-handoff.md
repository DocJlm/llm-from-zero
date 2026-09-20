# Kimi K2三稿与Lab33冻结交接

2026-09-20。制作范围完整，交接后保持此包冻结。没有修改`docs`、共享配置、旧研究文件或部署。总书Goal仍由root继续推进。

## 交付路径和接口

| 草稿 | 拟集成路径 | ID / order |
|---|---|---|
| `research/reading/kimi-k2-drafts/model.md` | `docs/zh-cn/models/kimi-k2.md` | `model-kimi-k2` / 111 |
| `research/reading/kimi-k2-drafts/paper.md` | `docs/zh-cn/papers/kimi-k2.md` | `paper-kimi-k2` / 113 |
| `research/reading/kimi-k2-drafts/lab.md` | `docs/zh-cn/labs/kimi-k2.md` | `lab-kimi-k2` / 113 |

三页各6道详解，全部使用`<details><summary>展开解答</summary>`。先修ID与已有实际路径匹配，三稿互链，并联系Linear、DeepSeek-V3、优化器主线与资源账本。

`labs/33-kimi-k2/`含原创`muon_clip.py`、`run_lab.py`、`check_examples.py`、依赖、README、来源SHA及实际验证记录。默认运行只打印JSON；显式输出目录拒绝覆盖。无模型权重/上游导入/GPU/API/完整语言模型训练。

## 讲解和实验的重点

矩阵从更新方向讲起，拆开动量、SVD理想方向、有限NS、形状RMS与参数更新。比较Adam第一步与矩阵方向；一张2×2回归权重真正更新，独立闭式梯度作为参照。CPU实际跑float32、bfloat16，区分近似误差和精度误差，不拿CPU算术推断GPU速度。

双头、两个位置的MLA分数例子含真实线性投影与二维旋转，明确内容/位置/共享K各支路；验证整个分数矩阵比例、错误共享缩放、参数不原地改写、新输入与旧统计反例。按因果mask取max是本实验明示约定，报告没有给完整统计提取实现。

正文同时讲K2的61层MoE/MLA、总/激活规模、数据改写、15.5T与上下文阶段、Agent合成轨迹、critic、预算/PTX、FP8存储及评测条件。第13页平方残差目标按原式求导，两个结果策略实际走一步；没有将其改写成PPO/GRPO目标。完整优化器分组、语料比例、后训练系数和未公布系统条件保持未知。

## 实际检查与复验命令

```text
.venv/Scripts/python.exe labs/33-kimi-k2/check_examples.py
.venv/Scripts/python.exe labs/33-kimi-k2/run_lab.py
node research/reading/kimi-k2-topic-validate.mjs
.venv/Scripts/python.exe research/reading/kimi-k2-topic-verify.py
```

第一条实际24个unittest方法通过。最终原始测试输出在`labs/33-kimi-k2/validation/checks.json`；最终完整数字在`validation/final/report.json`。`validation/default/report.json`为自审前记录，只差已纠正注释造成的代码SHA，全部算术结果一致。静态脚本会更新本包静态JSON；若只核冻结字节可直接用manifest逐条SHA对比。verify默认只读。

已通过：154个KaTeX表达式及疑似漏反斜杠命令词检查，18个details答案，三页metadata/已存在先修ID及路径/目标链接。147个旧K2与Linear冻结文件SHA一致；4条实验来源与固定缓存SHA匹配。

主要实际数值：NS5尺度后RMS0.145675230，float32最大差5.760272117e-7、bfloat16差0.018934385；回归loss0.824166667→0.797230205；QK同输入最大值约100、整表比例误差2.842170943e-14，新输入400、旧统计配新权重121；RL目标0.25→0.248004152，好结果概率0.4→0.404809459。

## SHA与冻结依据

完整文件字节数/SHA及此交接文档的SHA由`research/reading/kimi-k2-topic-freeze.json`记录；清单自身SHA在最终消息提供，避免循环哈希。

| 核心代码 | SHA256 |
|---|---|
| `muon_clip.py` | `be32aaed3bb2240a0d2089bc11b44c037e0728455ccfd0d622004486768fb869` |
| `run_lab.py` | `28f99aca14a60392d3c5b680bf08b6376901e6ef425baa266940d96512ff9f0e` |
| `check_examples.py` | `4af31a866cafdb03de80876d6954ecaa3c9f683fde38fe4ef691c70141dad9a7` |

来源继续采用旧冻结K2/Muon研究包（manifest SHA`e2e840e7c41ecbdd98d61c8bb573119e57d496533ee92ec79a15fbdb7dcdc2ee`），K2原报告v2 PDF SHA`035062b5e1ab865ffad9f90f81d6c8332f8af805063fac54cc6f2cca1fe608b5`。本批是基于真实已读原文制作教学内容，没有增加伪造的通读数量。

## 仍需root完成

独立编辑/数学审读、正式路径集成、共享catalog与build、浏览器/移动端公式与导航验收。未把静态解析当作页面渲染验收，也未称整个Kimi家族、整个原定Datawhale阅读清单或全书完成。旧Datawhale余项继续保留，等root安排下一有界任务。
