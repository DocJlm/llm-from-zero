# Lab97输入与输出合同 v1

这是实现之前写定的合同；不包含已运行通过声明。研究设计中的说明与本合同互补，运行数据以本目录冻结JSON为准。

## 运行可读边界

预处理器只能读取config.json、source-specs.json、source-files.json、cases.json及fixtures字节，不能读取expectations.json、input-origin.json的预期数量或研究说明来决定返回。父验收器处理完成后才读取expectations，核独立给定的像素与有理数。输入SHA检查可以由父驱动统一执行，但预期不得传入处理函数。

案例含case_id/source_id/description、orientation、alpha、background、crop、geometry、tensor。case_id与source_id是标识，不能用case_id分支返回预制结果。每个标量参数按含义检查类型与有限性，bool不当整数；参数名和枚举按cases结构限定，未知字段拒绝。素材文件路径只从source-files定位，禁止让case传任意路径、URL或代码。

## 图像与处理顺序

顺序为：文件身份及字节限额→参数形状→识别PNG/尺寸/单帧→解码→颜色模式/ICC/EXIF检查→方向→RGBA解释及显式alpha策略→整数半开crop→一种几何路线→最终RGB→float32数值与通道顺序→CHW C连续张量。

限额按config.json：文件32768 B，输入边长128/像素4096，输出边长128/像素4096。保留Pillow自身的解压保护，不启用LOAD_TRUNCATED_IMAGES。只接单帧PNG的L/P/RGB/RGBA。Pillow支持某种模式不代表本教学合同也接收；16位明确拒绝，不做静默有损转型。含ICC明确拒绝，允许的通道变换不宣称色彩管理。alpha=composite先按指定RGB背景合成；discard是明确对照。PNG palette/transparency与EXIF需要在load后读取并记录。

orientation=apply采用1–8的规则，ignore明确不应用；两种策略都拒绝未知方向码。crop必须为方向处理后图内的整数 `[l,t,r,b)`，不通过库的外侧补零掩盖越界。none不接受目标size，其他geometry需要正整数size；centering两分量均在[0,1]，不借fit/pad的宽松回退。fit bleed固定0。nearest/bilinear显式指定；pad_color记录为真正背景，和透明度合成背景是两个阶段。

tensor.channel_order可RGB或BGR；mean/std按输出通道次序对应。实际顺序为uint8→float32→除float32(255)→减float32(mean)→除float32(std)→transpose(2,0,1)→C连续小端float32。最终dtype `<f4`，shape `[3,H,W]`，数据全有限。默认归一化是本实验约定，不是模型通用参数。

## 可回查坐标与身份

保存每个阶段的实际模式/尺寸/样本身份，最终RGB完整数组，以及最终边缘坐标到原始解码图边缘坐标的3×3有理数矩阵。矩阵条目以整数或`分子/分母`字符串保存；必须使用实际取整尺寸。valid_output_box给出内容矩形，pad外不能伪装成原图来源。该矩阵不是逆图像恢复，也不是一般插值贡献权重；nearest平局在处理时所在坐标系判定，不直接floor合成逆矩阵点。

P模式样本字节只是索引，palette/transparency另存；不称样本SHA相同就颜色相同。最终RGB身份为SHA256：UTF-8前缀`lab97-rgb-v1\n`、ASCII `宽,高\n`、按HWC行优先排列的uint8 RGB原字节。它标识RGB数值/形状，不标识上游文件或处理历史。原文件、路线参数、张量和源码另有身份字段，不混成一项。

张量保存无pickle的原始小端float32字节，并配完整shape/dtype/order元数据及供阅读的数字JSON。记录实际nbytes/strides/C_CONTIGUOUS；不把CHW shape等同于已经实际重排连续内存。默认3×H×W×4只算张量本体，不是进程峰值或GPU显存。

## 输出与判定

每次输出必须为不存在的新目录，已有结果不得覆盖。至少保留输入副本、源代码身份、环境版本、各案例trace/error、各已完成图像阶段的完整像素/必要元数据、最终PNG和张量字节/JSON、独立评审报告。拒绝不生成成功张量，保留实际停止阶段和稳定error_code，原库异常类型/简短原因另列。父驱动或记录失败不能冒充图像合同拒绝。

成功案例逐项精确比较RGB像素、size、矩阵、有效内容矩形、tensor shape/dtype/nbytes/通道顺序；float32值与冻结有理数期望在绝对误差1e−6内比较。失败案例比较稳定code，不硬编码整个库错误文本。44条固定矩阵全部列出，包括失败；只跑子集必须明确full_matrix=false。

13条负例的code已在expectations中写定；只有匹配原code才算符合预期，不把任意异常都算通过。材料损坏可在识别或像素解码阶段被发现，实际阶段如实记录；预期只要求invalid_image，未假定两阶段必然相同。

额外核文件字节关系/像素关系、P索引关系/颜色差异、alpha对照、EXIF再次应用不继续旋转、tensor轴顺序/连续性，以及运行不读取预期。输入/预期/旧结果不因失败而改写；确有合同勘误需另存有依据的修订与历史差异，不能按程序输出事后改答案。
