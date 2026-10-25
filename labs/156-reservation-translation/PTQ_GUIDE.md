# 权重真的变小了吗

把浮点数四舍五入后仍保存为32位浮点，并不会自动得到4位权重文件。这个实验实际把整数码写进字节，再由另一份读取程序还原矩阵，分别记录权重码、尺度、保留的FP32参数、元数据和容器开销。

当前SFT与F均已完成int4/int8校准、打包、独立回读、评分和可恢复队列。推理会把权重全部还原成FP32，因此这里证明的是存储与误差流程，不是原生低比特计算加速。六种条件的严格联合率仍均为0/16，不能据此宣称量化无损。

## 一组权重怎样进入字节

实际模型按二维矩阵的每行分组，每组64个权重。int4使用对称整数范围−7到7，int8使用−127到127；每组有一个FP32尺度。一维偏置与归一化参数保持FP32。

先取组内最大绝对值，乘裁剪系数，再除以最大正整数得到尺度。全零组的尺度设为1；非零组保留下限以避免尺度下溢为0。将权重除以尺度，舍入到最近整数，再限制在上述范围；恰在中点时取偶数，与[NumPy rint的定义](https://numpy.org/doc/2.3/reference/generated/numpy.rint.html)一致。

int4采用加8的偏移编码，码0保留不用，零权重的码是8。每个字节先放低四位、再放高四位。例如，演示组`[-7,-1,0,1,7]`的尺度为1，补3个零后，其码为`[1,7,8,9,15,8,8,8]`，实际字节是`71 98 8F 88`（十六进制）。这个5元素/8分组的手算夹具只解释格式；真实模型采用64分组。

尺度和未量化参数以小端FP32保存。读取器检查文件摘要、成员列表、形状、长度、保留码、填充、尺度及整个还原状态摘要。它不导入量化写入器。手算字节、奇数尾码、全零组、舍入、坏包等31项检查已通过。

## 校准只看训练材料

在看测试结果之前固定训练清单前8条，候选裁剪系数为1.0、0.99、0.95。比较量化模型与原FP32模型在参考前缀上的logits均方差，只统计有效目标位置及完整词表；平局保留较大的裁剪系数。F还要核对候选文件与它训练时的候选一致。

本次SFT和F的int4都选0.99，int8都选1.0。int4校准logits MSE分别约0.01190、0.01316；int8约0.00003993、0.00003992。这是数值误差，不是翻译正确率。校准没有读取验证/测试参考答案，也没有反向传播或优化更新。

实际候选包和全部比较值保存在`ptq-v1`；被选包是某个候选文件的原样复制，不能事后用测试分数改选。完整模型的计划使用训练前64条，另在`plans/ptq-full-v1`登记，尚未执行。

## 文件大小包括什么

以下单位都是字节，容器使用不额外压缩的ZIP成员，便于区分整数存储和通用压缩。

| 模型与位宽 | 权重码 | 尺度 | 保留FP32 | 元数据与ZIP头 | 总文件 |
| --- | ---: | ---: | ---: | ---: | ---: |
| SFT int4 | 500,480 | 62,560 | 34,816 | 35,057 | 632,913 |
| SFT int8 | 1,000,960 | 62,560 | 34,816 | 35,060 | 1,133,396 |
| F int4 | 619,264 | 77,408 | 34,816 | 35,808 | 767,296 |
| F int8 | 1,238,528 | 77,408 | 34,816 | 35,812 | 1,386,564 |

原FP32状态的纯张量字节分别为4,038,656和4,988,928。回读后又会形成这些FP32张量，还可能存在加载副本、激活和运行时内存，不能拿文件缩小比例当作推理内存缩小比例。

六个独立进程中的峰值工作集观测如下。工作集是整个进程的内存指标，包括运行时与缓冲区，按[Windows PROCESS_MEMORY_COUNTERS_EX定义](https://learn.microsoft.com/en-us/windows/win32/api/psapi/ns-psapi-process_memory_counters_ex)读取，不是显存或单纯权重大小。

| 条件 | 进程峰值工作集（字节） | 导入后的驱动耗时（秒） |
| --- | ---: | ---: |
| SFT FP32 | 270,340,096 | 4.035 |
| SFT int4回读 | 269,881,344 | 3.625 |
| SFT int8回读 | 270,172,160 | 3.850 |
| F FP32 | 316,317,696 | 5.459 |
| F int4回读 | 312,643,584 | 7.240 |
| F int8回读 | 324,530,176 | 5.999 |

这些是单次观测，没有做冷缓存控制、重复计时或固定生成长度；权重变化还会改变EOS位置。它们不支持速度优劣或原生加速结论。F的候选沿用原FP32提供者输出，本次只量化F自身，没有把整条五模型流程都改成低比特。

## 原始输出确实发生了变化

相对各自FP32结果，SFT int4/int8有12/4条原始输出变化，F有11/3条变化。六种条件的联合通过率却都为0/16，因为短训练模型本来就没有建立有用的翻译基线。分数同为零不能说明语义保持，也不能说明量化没有影响；权重误差、logits误差、输出变化和独立语义评分要一起看。

评分固定保留全部输入。最新报告在`runs/ptq-evaluation-v2`；v1结果保留。改动旧聚合入口的路由保护后重新评分，数值和逐项判断完全相同，重评分没有模型调用。

## 如何运行

在本Lab目录中，以下创建新的校准结果：

```powershell
python -B -X utf8 ptq_cli.py calibrate --kind base --model runs/core-v2/sft-continuous/model.pt --data data-v2/diagnostic --rows 8 --out ptq-new/base
python -B -X utf8 ptq_cli.py calibrate --kind fusion --model runs/fusion-v1/continuous/model.pt --data data-v2/diagnostic --candidates fusion-data-v1/train/candidates.jsonl --rows 8 --out ptq-new/fusion
```

基础模型和F都有FP32与PTQ后端。F必须提供候选文件，普通基础模型不接受该参数。示例先处理一批，再续跑剩余输入：

```powershell
python -B -X utf8 backend_queue_cli.py --backend ptq-fusion --model ptq-v1/fusion/int4/selected.qpack --inputs runs/fusion-eval-v1/inputs.jsonl --candidates runs/fusion-eval-v1/neural-candidates.jsonl --out runs/new-quant-F --max-batches 1
python -B -X utf8 backend_queue_cli.py --backend ptq-fusion --model ptq-v1/fusion/int4/selected.qpack --inputs runs/fusion-eval-v1/inputs.jsonl --candidates runs/fusion-eval-v1/neural-candidates.jsonl --out runs/new-quant-F
python -B -X utf8 backend_report_cli.py score --inputs runs/fusion-eval-v1/inputs.jsonl --truth runs/ptq-evaluation-v1/truth.jsonl --responses runs/new-quant-F/responses.jsonl --queue runs/new-quant-F --out runs/new-quant-F/report.json
```

新队列锁模型/量化包、候选字节、输入、解码预算、源码和运行时；旧队列和签名不改写。游标仍只是缓存，结果损坏、包损坏或重入会拒绝；完成后复开不加载模型或新增推理。42项队列/评分检查覆盖六种后端、分批续跑、坏包、候选改变与实际重入。另8项报告路由检查防止使用旧聚合器混合不同量化条件。

三seed报告使用`backend_report_cli.py aggregate`，它区分位宽、分组和校准策略。当前只有seed17，缺29/43，完整均值为空。完整计划有90条校准、队列、评分与聚合命令，默认只列计划；执行前核对完整模型的completed_steps及验证记录。GPU/DDP与原生低比特内核仍为设计，需要另做数值和资源验证，默认不采购云GPU。

## 包外验证与后续

`ptq-package-v1.zip`有25个成员，包含两份原模型、四份量化包和16条无真值输入。项目外六种后端都先处理一批，将部分队列复制到另一目录后续跑，输出与项目内逐字一致；完成复开均0新推理。读取环境没有写入器、校准器、训练器、生成器或语义评分器。

本阶段没有新训练更新。完整CPU三seed与GPU未执行，未复现Sherry原生内核。下一步把已完成的实验设计、真实诊断边界和来源整合到正式翻译专题、三篇带读与实验页，再做交互和阅读功能验收；见[当前续作定位](../../research/reservation-translation-ptq-v1/adoption-next.md)。
