# Kimi Linear三篇与Lab31交接

2026-09-20。本批完整稿/CPU实验/静态检查已完成并冻结。仅新增指定drafts、topic前缀与Lab31，没有移动到docs或运行共享构建。旧Linear研究包和K2包保持不变。

## 交付

| 草稿 | 拟移入路径 | ID / order |
|---|---|---|
| `research/reading/kimi-linear-drafts/model.md` | `docs/zh-cn/models/kimi-linear.md` | `model-kimi-linear` / 110 |
| `research/reading/kimi-linear-drafts/paper.md` | `docs/zh-cn/papers/kimi-linear.md` | `paper-kimi-linear` / 112 |
| `research/reading/kimi-linear-drafts/lab.md` | `docs/zh-cn/labs/kimi-linear.md` | `lab-kimi-linear` / 112 |

三稿分别约17.6/15.4/13.3KB，每篇6道`details`详解。不是目录/占位页。模型从两行关联记忆讲到fast-state梯度、逐通道遗忘和hybrid；带读从误差E推下三角UT；实验逐项解释真实数值、前缀/续算/资源和错误边界。

`labs/31-kimi-linear/`包括`kda_memory.py`、`run_lab.py`、`check_examples.py`、requirements、README、固定source清单及实际validation输出。没有投影/卷积/MoE/MLA完整模型实现，没有训练/下载权重/API/GPU。核心代码独立编写，不导入上游。

## 完成的检查

```powershell
.venv/Scripts/python.exe labs/31-kimi-linear/check_examples.py
.venv/Scripts/python.exe labs/31-kimi-linear/run_lab.py
node research/reading/kimi-linear-topic-validate.mjs
```

首项24个unittest方法通过，独立纯Python标量oracle、手算更新、梯度有限差分、非交换矩阵反例、短尾块、因果/续算/空输入/形状错误及条件字节数均覆盖。实际reference run原命令是：

```powershell
.venv/Scripts/python.exe labs/31-kimi-linear/run_lab.py --out labs/31-kimi-linear/validation/default
```

这个目录已存在，复验直接用无`--out`命令，或另选新的输出目录；程序不会覆盖旧目录。

静态检查采用现有gray-matter/KaTeX，三稿ID、order、前置/相关ID、未来docs路径的内部链接、18道折叠练习和217个数学表达式全部通过。复杂公式已按运算意义分行，仍待root浏览器与手机实看；没有将语法检查说成视觉验收。

## 需要审阅的关键判断

- 状态为dk×dv，键通道控制状态行；写入率、遗忘门和输出门分开。模型权重学习与上下文fast-state更新分开。
- 单位键beta1的精确改写有条件；第三个冲突键造成旧关联改变；非单位键可使局部损失上升，例子明确展示。
- UT从`(I+L)E=B(V−K⁺S0)`推出；L严格下三角，输出保留对角线，区间用写入后的`Gamma_r/Gamma_i`。旧报告勘误只放在相关推导处，不作主线。
- 原Linear门不写成K3的bounded gate；没有加入AttnRes或后续改动。短卷积完整缓存不在核心状态实验范围内。
- 1.4T共同对照与5.7T发布模型比较分开；Avg@k与best-of-k分开；本篇使用Muon/K2只是训练背景，并不把成绩分解为优化器单独收益。
- 假想资源明确float32状态、batch1、4层、3KDA/1MLA；CPU公式核验实际用float64。128token缓存反而更大，4096减少56.25%，1M接近75%，不冒称真实发布配置或总显存。
- T496是core FLOPs式代数交点；全部吞吐数字仍是作者特定条件的引用。

## 冻结与未完成项

`research/reading/kimi-linear-topic-freeze.json`记录全部本批文件SHA及旧包校验结果；`kimi-linear-topic-validation.md`详细保存检查范围。冻结manifest的SHA由最终工具结果交接，避免文件互相引用hash造成循环。

root后续：独立全文/公式审校，将三稿移入对应docs路径，更新共享索引并构建，浏览器检查导航/公式/手机体验。未执行部署。原Datawhale剩余阅读仍保留，不因本批制作取消。
