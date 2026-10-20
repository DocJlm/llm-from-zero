# Lab117：先固定结论，再检查一个真实实现

目标是固定Microsoft loralib `Linear`在本实验输入、CPU精度和模式切换下的有限行为。这里实际加载那份上游源码，并用本书独立的Fraction标量参考核输出、权重和状态。不是重跑Lab53的原创网络，也不把这次小运行叫作LoRA论文的训练、速度或显存复现。

## 先看设计，再看结果

`protocol-v1.json`在第一次执行之前保存，保留当时的设计状态。两种精度×两种权重存储方向×允许/禁止合并，共八个非零增量条件；另加一个零B条件。每个条件依次做初始前向、eval两次、train两次，共45个观察状态。没有优化器或训练步骤。

`fixture-v1.json`的全部数字是本书构造，原始十进制字符串由Fraction精确读取。X为3×3，W为2×3，A为2×3，B为2×2，rank=2、alpha=3、Dropout=0。有一条零输入，便于检查偏置与零附近的比较；非零B使缩放和重复应用错误能够显现。

参考输出先按十进制有理数计算，再舍入到被测dtype。逐元素要求`abs(actual-reference) <= atol + rtol*abs(reference)`，同时核形状、dtype和有限值。float64预定atol/rtol均1e−12；float32预定atol1e−6、rtol1e−5。这是针对本小输入的教学标准，不是通用阈值；没有按实测误差事后调宽。

## 准备Python和CPU依赖

已具备PyTorch2.9.1+cpu环境的读者可直接使用该解释器。另建环境时，Windows示例为：

~~~powershell
python -m venv .venv-replication
.venv-replication/Scripts/python.exe -m pip install torch==2.9.1 --index-url https://download.pytorch.org/whl/cpu
~~~

安装入口采用[PyTorch官方历史版本页的2.9.1段](https://pytorch.org/get-started/previous-versions/#v291)，本实验只用torch，不需要torchvision或torchaudio。Linux把解释器路径换成`.venv-replication/bin/python`。要使用具有该版本wheel的Python；本次保存结果来自Python3.13.7。安装命令是读者步骤，制作时复用了已有环境，没有重新安装。

macOS的官方2.9.1包不带此处CPU wheel的`+cpu`版本标签。若采用它或其他版本，先在自己的差异记录中写明，再用`--allow-runtime-difference`显式运行变化条件。程序仍只在CPU运行，并记录实际版本；通过不代表与保存环境逐位相同，也不能把变化条件改写成原协议完全一致。

## 取得固定源码及许可

从仓库或解压根目录执行：

~~~powershell
python -X utf8 labs/117-replication-target/fetch_source_v1.py --output-dir .references/lab117-reader-v1
~~~

下载器只取固定commit的`layers.py`和MIT许可，核SHA后保存，不执行源码。目录须为新路径。失败记录保留；网络重试使用新目录，不覆盖原失败。也可以自行从`protocol-v1.json`的固定URL保存两件原件，保持许可与原字节。

上游源码保留在`.references/`，不随本项目提交或打包。本书测试加载的源码SHA为`ea9fa6bd0930dfbf5af08440f6c71aeab3408cf07d3cca7620c86c45ea730797`。运行器在执行前核原字节；不匹配会拒绝，不会自动改用最新版、修补上游或忽略校验。

## 运行有限检查

以下`python`应指向你准备好的环境，也可换成完整解释器路径：

~~~powershell
python -X utf8 -m unittest discover -s labs/117-replication-target -p test_contract_v1.py -v
python -X utf8 labs/117-replication-target/replicate_v1.py --layers .references/lab117-reader-v1/layers.py --output labs/117-replication-target/results/my-first-run
~~~

第一条是六项标准库合同检查，不导入torch或执行上游；第二条才实际加载固定Linear。输出目录保存当次输入、协议、本书运行器和标量参考副本，以及`report.json`。上游与安装文件只记录身份，原源码仍留在自己的参考目录。

正常完成时，即使某项比较不通过也会保存实际结果，退出码为2；意外执行错误写入`failure.txt`。相同输出目录会拒绝，不允许后一次结果覆盖前一次。先读错误和差异，再决定是否另开一次运行。

## 读出这次实际检查的边界

保存的首次结果在`results/reference-v1/`。2026-10-20，六项合同检查通过，九条件45状态执行完成并满足预定规则；已有目录拒绝也已实际核对。

| 观察 | 保存结果 |
| --- | --- |
| 非零B的float64输出最大绝对差 | 约4.44e−16 |
| 非零B的float32输出最大绝对差 | 约1.19e−7 |
| 合并/取消合并权重最大绝对差 | float64约1.11e−16；float32约5.96e−8 |
| 允许合并时merged序列 | false、true、true、false、false |
| 禁止合并时merged序列 | 全为false |
| 非零B对故意错误参考的辨别 | 漏缩放与重复增量均不通过；float64最大差约0.117与0.351 |
| 零B对同样错误参考的辨别 | 两者仍通过容差，说明该输入不能暴露这些错误 |

“错误参考”是本书另算的反例，没有篡改上游。通过的九条件不能证明所有输入、所有dtype、所有LoRA实现或任务质量正确。

另一个实际观察：该commit的`Linear.train`没有返回self，配合所用PyTorch的`Module.eval`调用路径，eval/train的返回值为None。运行器使用`layer.eval()`单独一行，然后仍用原`layer`变量；不写`layer = layer.eval()`。这里保留原实现，不悄悄补return后再声称跑了原版。

该Linear只直接冻结weight，bias仍可训练；本实验没有优化器，也没有声称验证了完整微调参数选择。要进入训练，需另核bias策略、目标模块与更新范围。

## 怎样迁移到更大的复现目标

先写具体目标及来源，再列实现、环境、输入数据、评测对象、容差或统计标准、停止条件和允许结论。模型变小、数据变少、优化器或目标矩阵变化，都可能改变问题，不能在报告里悄悄略去。

本实验CPU即可；把它搬到GPU不等于增加了训练证据。若要复现论文任务分数或资源曲线，必须取得相应模型/数据/配置、定义训练与计时边界、保存全部计划运行和失败，并另做CPU诊断、单卡与多卡方案。这里没有预填这些成绩或费用。

复制`difference-record-template.md`填写自己的协议与差异，提交真实运行报告和结论范围。`passed=true`只表示本程序所列有限检查满足了自己的规则，不是论文或整项研究的合格证书。

本书原创输入、记录结构、运行器与标量参考沿用仓库许可。下载的Microsoft源码和MIT许可保持原样，归属与使用条件不因本实验改变。
