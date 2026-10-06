# Lab97运行入口与已知边界

本文件接在冻结的`README.md`/`CONTRACT.md`之后。那两份文件保留实现前的状态；当前已实现44条原创CPU路线，原35文件输入冻结不变。

## 运行

使用CPython3.13、Pillow12.3.0、NumPy2.3.5。根目录已有隔离环境时，在PowerShell运行：

```powershell
& '.\.venv-image-input\Scripts\python.exe' -X utf8 -B labs/97-image-inputs/run.py --output labs/97-image-inputs/results/my-run --expectation-revision v2
```

`my-run`必须是本实验results内尚不存在的子目录。不会覆盖既有结果。首次准备环境可按`requirements.txt`建立隔离环境；精确Windows CPython3.13 wheel身份另在`requirements-win-cpu.lock.txt`，其它平台需要自己解析对应wheel并记录身份，不能把本机wheel SHA套给别的平台。依赖安装完成不等于路线验收。

可用重复`--case G09 --case G12`选择少量路线。选择子集后，依赖完整分组的补充比较不会执行，报告`full_matrix=false`；不能把子集通过说成44条通过。完整矩阵命令如上。

## 文件与顺序

- `pipeline.py`：读取冻结的运行配置/路线/材料身份，将输入字节交给`process(raw, case, config)`；按文件、解码、方向、颜色、裁剪、几何、张量顺序执行。无预期表参数，不按case编号选择输出。
- `run.py`：运行所有选定路线并写trace、最终PNG及float32LE文件，随后才解析预期答案并评审。运行前为核身份会读预期文件的原字节，没有提前解析或把答案交给处理器。
- `expectations.json`：实现前冻结的v1原表；保留其G09分界假设错误。
- `expectations-amendment-v2.json`：仅修订G09的5个RGB像素及对应摘要/张量分数，绑定基础freeze/预期身份和独立算术推导。默认采用v2，`--expectation-revision v1`可重新看到已知G09不符。版本选择只影响父评审器。

`results/<run>/input-copy/`保留所用输入；`source-copy/`保存实际处理/评审源码；每个case的`trace.json`记录原始字节身份、真实阶段数组、实际方向和几何参数。成功输出的`tensor.f32le`按CHW、C顺序、小端float32保存；单独看二进制无法知道shape和归一化参数，应与trace一起使用。`final-rgb.png`是去除方向与ICC信息的展示图，不能代替原文件。

拒绝路线不产生成功张量。非预期代码异常保存为`status=error`并使评审失败，不能混成一次正确拒绝。pad实现明确为一次contain后贴到常色RGB画布，矩阵使用实际取整后的内容尺寸与贴图位置。

## 真实执行记录

2026-10-06的`development-v1`保留首轮38/44匹配及全部失败详情：五个误报来自评审器过严地规定单元素轴stride；G09来自原预期把最近邻采样假定为每次精确分数取整。处理器没有改动以迎合预期。

后续先用修正评审器重新读首轮产物：v1匹配43/44、显式v2匹配44/44；另7个边界/负对照通过，包括错误非单元素stride、虚假的C标志、改变数值/二进制、篡改修订文件均能被发现。这次检查没有重新执行处理器。

再执行完整`reference-v1`：44/44匹配（31产生成功输出、13按声明拒绝）、7项分组补充检查通过；保存190份报告清单内产物，另有顶层report自身。两轮原输入、处理器源码和所有结果清单SHA已核，详见`research/image-input-lab-acceptance-v1.json`。这是作者有限CPU检查，独立审阅尚待，不能视为全书验收。

## 两个值得保留的错误

长度1的轴无法前进，stride不唯一。最终形状[3,1,4]、strides[16,48,4]可以合法C连续；评审应约束非单元素轴，再检查数值和字节，而不是盲信一个熟悉的stride公式。

4列放大到7列时，Pillow固定最近邻路径重复累加4/7。第3列的源边缘坐标在该路径中为`1.9999999999999998`，截断选列1；精确有理数是2。本实验v2依据固定源码和不读运行输出的标准库推导修订，未将实测图反写为标准答案。`research/reading/multimodal-image-input-boundary-v1.md`与ledger给出精确阅读范围。其它Pillow版本、编译环境或采样器是否逐像素相同，要另验。

连续逆矩阵只描述位置。它不能恢复被裁掉的像素、撤销插值，或独自定义分界处的离散取样选择；pad外的点也没有原图内容。G09和先翻转再缩放的G12保留这一区别。

## 范围

只处理声明内的小型PNG与L/P/RGB/RGBA，拒绝多帧、16位、嵌入ICC等合同外材料；这不是通用照片服务或完整色彩管理系统。Alpha对编码通道数值合成，不声称线性光校准。默认mean=0/std=1与RGB顺序仅是本Lab约定。

没有运行模型、tokenizer、视觉编码器或GPU任务。张量nbytes是数组本体大小，不是进程峰值内存或未来模型显存。不要从此处7秒左右的一轮小图处理推断大图服务吞吐或模型延迟。
