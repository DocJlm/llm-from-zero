# 1007 / Lab55 冻结交接

2026-09-20，`/root/read_foundations` → `/root`。作者已完成本批正文、实验、独立复算与末检，等待root独立审读和网站验收。此后不修改冻结包。

## 正文

候选：`research/reading/dpo-drafts/direct-preference-optimization.md`。

- id `course-direct-preference-optimization`，order1007。
- 正式目标：`docs/zh-cn/course/10-finetuning/direct-preference-optimization.md`。
- 先修已连到1006 `course-preferences-reward-models`，并连已有504/606。
- 完整KL/Gibbs/BT→DPO推导、输入与标签、840参数一次更新、相对概率/长度mean/β边界、保存条件；6题详解、3个独立可执行Python块。
- 3块运行、4内链、111数学语法检查通过；六答案另逐题核算。未做整站/手机验收。

## 实验文件与当前正式包

`labs/55-dpo/` 内：`dpo.py`主程序、`oracle.py`完整标准库小解码器/算术、`check_examples.py`、`verify_saved.py`、`fixture.json`、`sources.json`、README、requirements。

正式输出 **`labs/55-dpo/outputs/cpu-formal-identity-v2/`** 的 `report.json/step0.pt/step1.pt`。报告SHA256：

`cc5281bda7c31f56a4987cad1214ac1fded0c7dce92a76c2f880433d1af83b3c`。

老`initial-quick/`是元数据序列化失败后的partial state；老`cpu-formal/`是完整数值通过但保存身份尚未补内存fixture校验的版本。旧文件均保留，不是默认复验包。两次正式模型/梯度/更新数值完全相同，有独立验证；过程记录在`dpo-lab-failures.md`。

## 固定协议与结果

V10/context8/width8/heads2/hidden16/layer1、840参数17张量、CPU float64、seed5501、固定head扰动；4pair/8序列/30目标，回答sum、外层pair mean；SGD lr.05恰好一步。

- loss `.6972066078→.4834617283`，没有把它称为泛化成绩。
- 标准库全模型前向差2.78e−16；640logit解析梯度差4.16e−17。
- 全840参数中心差分h1e−5最大8.68e−10；独立验证器h2e−5倒序全840复算最大3.55e−9。17张量逐项结果/实际耗时齐全。
- 正确3+1微批梯度差5.55e−17；错误等权微批差.2409819958。
- reference指纹不变、grad全None；prompt输入有梯度、右PAD输入行0而输出PAD类仍有梯度。
- 实际磁盘step0→step1全部policy/reference/optimizer相同，step1恢复不重复更新。只承诺此次无采样确定性一步。

## 复验命令

```powershell
.venv/Scripts/python.exe -X utf8 labs/55-dpo/check_examples.py
.venv/Scripts/python.exe -X utf8 labs/55-dpo/verify_saved.py
.venv/Scripts/python.exe -X utf8 research/dpo-lab-validate-content.py
node research/dpo-lab-validate-math.mjs
```

默认验证器自动使用最终identity-v2。重新完整运行请给不存在的新output目录，或直接执行dpo.py只打印。`--quick`只用于显式快速检查，不能当全840差分结果。

`research/reading/dpo-lab-freeze.json` 含全部交付文件SHA与只读依赖。源码或正文更改后若需重跑，只能新建结果，并保留本冻结身份。未改docs/shared/旧包/依赖、不Git、不发布。
