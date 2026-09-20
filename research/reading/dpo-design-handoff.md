# 1007 / Lab55 设计交接

2026-09-20，作者设计已落盘，**尚未实现 Lab55 或执行该小模型**。原 DPO 研究包保持冻结。

请审 `research/reading/dpo-design-lab55.md` 与 `dpo-design-fixture.json`。静态核查程序 `research/dpo-design-validate.py` 和实际输出 `research/reading/dpo-design-static-checks.json` 只检查数据/形状/参数账；源码与既有研究的读取身份也在该输出中。

本章建议id `course-direct-preference-optimization`、order1007。第1006先修id等待统一接链，当前不写失效链接。Lab候选目录 `labs/55-dpo/` 尚未创建。

方案为封闭三候选 Gibbs 手算，随后复用固定 Lab28 TinyDecoder（V10/context8/width8/heads2/hidden16/layer1、untied840参数）。种子5501先初始化相同policy/reference，再固定仅policy head的非零诊断扰动。4对作者偏好、两个prompt，共8序列；两种回答长度含EOS，30有效token用于序列sum，外层分母4个pair。所有input/labels已手列并由独立构造复核。

已明确Lab28无padding attention mask：此例只用右PAD，验证早前有效logits不受其影响，禁止把该性质扩展到左PAD/内部PAD。输入PAD embedding与输出PAD类别梯度区别也纳入检查。

计划完整标准库小decoder正向oracle与840参数差分、640logit梯度对照、SGD lr.05的一步更新、reference不变、3+1微批pair加权、sum/mean反例、chosen绝对概率下降和β趋零/reference-free差别。没有长训练、质量排行、模型选择、GPU或生成。保存只验证此确定性一步的step0/step1身份与恢复，不冒称完整生产续训。

静态核查已通过840参数、17张量手账、8×8标签、30目标、pair分母4、34个不受监督logit行、float64权重/梯度与logits/score字节账。17张量为架构逐项手算，本程序没有实例化模型验证actual named_parameters；840全参数差分、实际margin/损失/更新/恢复均列为待实施。

复验设计静态检查：

```powershell
.venv/Scripts/python.exe -X utf8 research/dpo-design-validate.py
```

`research/reading/dpo-design-freeze.json` 保存本提案的全部SHA，自身排除以避免循环。请根代理审定后再授权实现；本次没有占用或写入docs/labs/共享配置。
