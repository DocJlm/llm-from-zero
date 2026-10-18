# A：从一个patch和一次失败开始

先用纸笔写出四个位置，再读一项已经保存的结果。A包含五份报告中的35个已完成案例，以及一处保留的失败。它帮助你判断切块次序、条件调制、梯度和预算是否解释清楚；完整生成质量由B/C的实验设计另行回答。

## 1. 只读入口

在仓库根目录运行：

```powershell
python -X utf8 labs/110-diffusion-transformer/a_read_evidence.py
python -X utf8 labs/110-diffusion-transformer/a_read_evidence.py --group foundations
python -X utf8 labs/110-diffusion-transformer/a_read_evidence.py --group foundations --case 1
```

脚本只用Python标准库，核对五份JSON的字节数、SHA-256和结果结构，再显示保存字段。它不导入Torch、不联网、不写文件，也不执行旧检查脚本；输出中的`new_numerical_checks`、`models_run`、`files_written`都为0。使用Python3.10或更新版本即可运行这个读取器；完整模型环境按B/C/D的各自协议准备。

`--case`从1开始，必须与`--group`一起使用。SHA不符时先检查本地改动与Git记录，不要改索引去配合未知内容。SHA只证明读到了指定文件，不能证明文件中的科学结论成立。

## 2. 把第一个patch写在纸上

`foundations --case 1`用两个4×4通道，第一个通道是0到15，第二个是100到115。左上2×2块按输入卷积的通道优先顺序展开为：

```text
0, 1, 4, 5, 100, 101, 104, 105
```

如果输出头采用块内位置优先、通道在末尾的顺序，同一块应写成：

```text
0, 100, 1, 101, 4, 104, 5, 105
```

八个数都没有少，直接按同一种reshape解释却会把位置或通道交换。先标出每个数的通道/行/列，再与报告的`patches_cuv`、`first_output_patch_uvc`比较。读完后用你自己的一个数值例子说明：原始切块可以逆排，投影后的特征未必能还原原数组。

## 3. 失败为什么也在入口里

```powershell
python -X utf8 labs/110-diffusion-transformer/a_read_evidence.py --group components
python -X utf8 labs/110-diffusion-transformer/a_read_evidence.py --group gradient-cfg
```

组件首轮先完成10项检查，随后整网FP64前向遇到Float/Double类型不匹配，报告的`passed`为false。后续保留原报告，只沿原始FP32路径补做梯度和CFG两项，完成三次固定数组SGD演示。它没有把首次失败改成成功，也没有重跑前10项。

所以总览会显示`all_saved_reports_passed: false`、`saved_completed_checks: 35`和`saved_failures: 1`。这不是读取器失败；它准确显示历史证据。单个组件正确不证明任意dtype下整网都能执行，三次固定数组更新也不等于学会生成图片。

## 4. 按问题挑一项

| group | 已完成案例 | 先问什么 |
| --- | ---: | --- |
| foundations | 8 | 数组怎样切块/拼回；投影何时丢信息；标量零头/门控梯度如何传递 |
| execution | 5 | 250的时间重排是否等于DDIM；方差参数0是什么；变分项挡住哪条梯度 |
| components | 10，随后一次失败 | 投影、位置、多头、MLP、LN、时间与类别是否符合给定输入 |
| gradient-cfg | 2 | 零头先于门和分支学习；作者CFG究竟处理几个噪声通道 |
| budget | 10 | 参数、固定位置、主体MAC、尾批、存储和量化分别怎样计数 |

例如先算`execution --case 2`中的几何平均方差，再看`budget --case 7`的尾批与分支计数。每次写出“给了什么输入、实际运行哪段、结果支持什么、未覆盖什么”四句话，不用一次读完所有JSON。

## 5. 接到完整实验设计

[B材料](B_INPUTS_V1.md)提供512张原创图和固定划分；[B规范](B_SPEC_V1.md)与[数值细则](B_NUMERIC_DETAILS_V1.md)设计小U-Net/DiT、条件、初始化及预算比较。[C规范](C_SPEC_V1.md)、[门槛细则](C_INPUT_DETAILS_V1.md)固定作者权重、采样、两种VAE和指标链。[D规范](D_SPEC_V1.md)与[数值细则](D_NUMERIC_DETAILS_V1.md)处理CPU/单卡/多卡、累积、恢复和资源。

A的35个完成案例、材料检查、B/C/D设计检查各有自己的范围。它们不能相加为“已经训练的模型数量”。完整模型作业目前都未启动，模型质量和实际资源字段为空。读取证据不需要下载作者权重或购买GPU；需要另做个人实验时，使用自己的输出目录并保留原始失败及输入身份。
