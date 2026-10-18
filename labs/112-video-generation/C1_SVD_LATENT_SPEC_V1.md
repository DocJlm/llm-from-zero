# C1：SVD的空间潜表示与时间解码边界

输入和预期先于首次执行固定。本检查采用官方 `Stability-AI/generative-models` 提交 `e8cd657656fa5d61688191730d0e03242bf4ed44` 中已实际阅读的定义，以AST抽取指定函数/类，保持其语句不改；不导入整个上游应用，不初始化权重下载、CLIP、去噪U-Net或媒体发布服务。

这份提交晚于2023年论文，只代表所固定发布参考的实现。源码许可为MIT，模型另有 `model_licenses/LICENSE-SVD`；这里不下载或分发模型权重。来源说明见 `UPSTREAM_NOTICE.md`。

## 固定环境与替代范围

- Python现有环境，PyTorch `2.9.1+cpu`，CPU单线程，无优化器或反向传播。
- einops `0.8.1` 从已校验的旧隔离缓存导入；复核旧清单字节，不重复下载/安装。
- 读源包括实际二维Encoder/Decoder、AE3DConv、概率分布、LinearPredictionGuider、VScalingWithEDMcNoise、GroupNorm32与两个辅助函数。
- C03只执行原 `DiffusionEngine.decode_first_stage` 方法，first-stage替换为记录调用的适配器，类型判定的VideoDecoder也使用标记类；适配器内执行真实AE3DConv。没有将适配器称为完整SVD视频解码器。
- C07执行原sample函数的前置输入路径，但将load_model替换为无模型记录器，在输入分支报错之前不执行其他模型操作。这个检查验证局部缺陷，不代表采样流程通过。

## 七组预期

| ID | 原创输入与实际调用范围 | 执行前独立预期 |
| --- | --- | --- |
| C01 | 实际二维Encoder/Decoder，缩小为ch32、四层倍率均1、每层1残差块、vanilla注意力；输入3×3×16×24，其中第0/2张完全相同；随机初始化seed1121616；DiagonalGaussianDistribution取mode | moments为3×8×2×3，mode为3×4×2×3，解码为3×3×16×24；全部有限，重复图片潜表示相同。只检验结构，不要求随机网络重建正确 |
| C02 | 实际AE3DConv：单通道、空间1×1权重1偏置0，时间3×1×1权重均1偏置0；输入[1,2,3,4]；整段及两段分别处理 | 整段[3,6,9,7]，分块[3,3,7,7]；只把第三帧加10，第二帧输出从6变16，说明该算子可读取未来帧；skip_video返回原输入 |
| C03 | 原decode_first_stage配合上述记录适配器；raw latent为[1,2,3,4,5]乘0.18215，用FP64；分别整段与每次2帧 | 只除一次scale；整段[3,6,9,12,9]，分块[3,3,7,7,5]；传给适配器timesteps分别[5]与[2,2,1]；没有跨块缓存 |
| C04 | 实际normalization(32)，输入1×32×4×1×1，各通道时间值[0,1,2,3]；eval模式；整段与两块 | 整段每通道[-1.5,-.5,.5,1.5]/sqrt(1.25+1e-5)，分块重复[-.5,.5]/sqrt(.25+1e-5)；两者不同，eval不会固定GroupNorm的输入统计量 |
| C05 | 实际LinearPredictionGuider，2条各4帧的分支预测，无条件全10、有条件全20；min1/max2.5；分别传sigma1和10 | 每条输出[20,25,30,35]；两个sigma相同，scale沿帧轴变化，不沿去噪sigma变化；保持先无条件再有条件的分支顺序 |
| C06 | 实际VScalingWithEDMcNoise，sigma=3、FP64 | c_skip=.1，c_out=-3/sqrt(10)，c_in=1/sqrt(10)，c_noise=log(3)/4；不把它换成默认正c_out的EDMScaling |
| C07 | 原sample前置输入分支，作者纯色RGB PNG为65×64，version=svd、device=cpu，load_model为记录器 | 首次输入遇到非64整除宽度时，在input_image赋值前引用，产生UnboundLocalError；无采样/媒体输出。此缺陷须在以后读者入口中修复，不将原脚本直接宣传为可用 |

C01/C04按FP32、绝对容差1e-6；C02固定整数算子用FP64，容差1e-12；C03/C06用FP64容差1e-12；C05本例可精确表示，容差0。C07异常是预期限制观察，不计模型功能成功。

需要保存每组范围/输入/实际值、所有执行源文件身份与AST节点行范围、运行环境、首轮异常和结果。已有目录拒绝覆盖。A七组和旧Lab检查不重跑。

## 不能由此推出的结论

没有运行完整时间VAE、预训练去噪网络、真实图像条件编码器、视频生成、画质评测或GPU。C01随机小网络不能证明预训练重建质量；C02和C04说明局部算子为何使分块可能不等价，不提供全模型误差大小；C03是原控制方法加明确的替代依赖；C07是输入路径缺陷观察。完整C采用设计以及B/D仍须后续完成。
