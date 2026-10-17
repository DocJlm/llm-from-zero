# Lab108：从给定噪声到图像扩散

目前完成A1有限CPU算术的首次运行。B/C/D低维与小图学习、开放模型以及CPU至多GPU完整实验设计仍待补齐；本目录不代表模型已经学会画图。

配套候选：[从噪声到图片，扩散在学什么](../../research/reading/multimodal-image-diffusion-course-candidate.md)。来源范围：[DDPM原文及采用代码阅读](../../research/reading/multimodal-image-diffusion-ddpm-primary-v1.md)。正式1612尚未接入。

## A1做了什么

使用Python标准库，计算作者给定的12个算例：加噪条件矩、两步路径、闭式边缘、跨时间协方差、已知原图后验、双点条件均值、高斯平稳反向、clip、MSE与梯度、256个离散像素bin、显示副本、噪声损失权重。没有抽随机数、训练神经网络、导入TensorFlow、下载权重或计算生成质量指标。

输入和参考在实现之前固定：[A_SPEC_V1.md](A_SPEC_V1.md)、[a-inputs-v1.json](a-inputs-v1.json)、[a-reference-v1.json](a-reference-v1.json)。这些文件保留执行前状态；其中actual_results=null指作者材料内不填运行结果，实际结果保存在独立目录。

[A_IMPLEMENTATION_V1.md](A_IMPLEMENTATION_V1.md)说明额外实现边界。`schema.py`校验输入，`core.py`独立计算，`verify.py`在计算后比较参照，`run.py`负责环境/来源/结果保存。原作者代码仅作为研究资料，不复制进本目录。

## 已保存的结果

- [首轮报告](results/first-run-v1/report.json)：12/12正常算例、17/17预期拒绝，1199个字段/数值/结构核对点。核对点数量不是独立实验数量；其中1045点来自A10的逐bin检查。
- [A10实际全部bin](results/first-run-v1/cases/A10.json)：保存全部256个区间与概率，总和1，正概率，无下溢bin。原比较核选定解析概率、边界、相邻关系与对称性；另有[独立保存结果检查](../../research/image-diffusion-a-saved-validation-v1.json)，用复合Simpson积分检查全部254个内部概率，与erf/erfc实现最大差约1.17e−16，两个尾部另核。
- [命令行保护报告](results/cli-guards-v1/report.json)：10/10预检拒绝，覆盖输出已存在、缺文件、坏JSON、重复键、非有限值、数值溢出、超限文件、未知输入/参照字段及布尔时间。没有重跑正常算例，首轮23个文件字节保持。

首次实际运行环境为Python3.13.7，开始/结束UTC时间见报告。报告中的平台信息用于复现记录，不是读者运行本实验的硬件要求。

## 怎样运行一个新的结果目录

```powershell
python -X utf8 labs/108-image-diffusion/run.py --out labs/108-image-diffusion/results/my-run
```

`--out`必须不存在。输入/参照可分别用`--input`和`--reference`传入；这个版本严格采用A1合同，不会自动接受任意新实验格式。正常退出码0表示本轮全部符合参照；计算或比较失败为1，文件/输入预检错误为2。旧结果不可覆盖，不应为了得到绿色结果而修改既定参考。

给定数字正确，只能说明这些数学与程序合同得到有限核对。学习是否成功、图像质量如何、模型实际显存和运行时间是多少，都需要各自的完整设计与运行证据。
