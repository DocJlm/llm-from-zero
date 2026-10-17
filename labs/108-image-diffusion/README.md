# Lab108：从给定噪声到图像扩散

目前完成A1有限CPU算术和独立U-Net形状/参数算表的首次运行。B/C/D低维与小图学习、开放模型以及CPU至多GPU完整实验设计仍待补齐；本目录不代表模型已经学会画图。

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

## U-Net形状与参数算表

这是另外固定材料、另外执行的整数/形状算术，没有重跑A1，也没有构建或运行TensorFlow网络。[UNET_LAYOUT_SPEC_V1.md](UNET_LAYOUT_SPEC_V1.md)和[unet-layout-input-v1.json](unet-layout-input-v1.json)列出32×32×3、base128、倍率[1,2,2,2]、固定方差输出的采用配置，以及人工列明的22个残差块、6个注意力块、12份跳接参照。

[unet_layout.py](unet_layout.py)按配置生成逐变量形状/计数，再用人工通道列表的独立分块公式核对。[首次报告](results/unet-layout-first-v1/report.json)保存10项结构/参数检查通过，时间嵌入和教学GroupNorm数组另核；[完整算表](results/unet-layout-first-v1/layout.json)有328个语义变量条目、35,746,307个参数。名字是本算表的语义路径，不能当作TensorFlow图变量名导出。输入、脚本与合同的执行前身份见[冻结清单](../../research/image-diffusion-unet-layout-freeze-v1.json)，首次目录还保存它们的副本。

缓存12份稠密float32跳接按单张图计为2,473,984字节；所有六份注意力分数矩阵若各保留一份，另为1,311,744字节。两者是指定保存假设下的算术，不是实际峰值。时间嵌入只算给定0/1/999的sin/cos，不执行512维MLP；另设四数两组的GroupNorm例子也不代表原网络前向。

需要自行复算时，使用一个新的输出目录：

```powershell
python -X utf8 labs/108-image-diffusion/unet_layout.py --out labs/108-image-diffusion/results/my-layout
```

这个工具只服务固定的结构算表，不是通用模型配置解析器。其首轮结果已保存，续作可直接读取。[采用源码与作者审校范围](../../research/reading/multimodal-image-diffusion-unet-v1.md)说明归一化来源、参数公式和未执行的模型部分。
