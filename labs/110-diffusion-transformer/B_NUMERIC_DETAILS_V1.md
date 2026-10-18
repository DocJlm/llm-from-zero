# B v1的数值与产物细则

本文件补足对[B主规格](B_SPEC_V1.md)作者复读时发现的执行歧义，与[b-artifact-contract-v1.json](b-artifact-contract-v1.json)共同采用。它不改变材料、15种布局、419个作业、预算或任何实际检查结果。原主规格、合同及首轮检查字节保留；这里是额外的明确约定，不声称旧检查已经验证这些新增条款。

## 重建误差和显示图的单位

AE训练loss和重建诊断的主字段使用归一化[-1,1]空间，字段名为`mse_normalized`，区域字段为`marker_A_mse_normalized`、`marker_B_mse_normalized`、`background_mse_normalized`。同时可保存`mse_rgb01 = mse_normalized / 4`及相应区域值；不要给两个单位相同的裸名称`mse`。全图/区域分母仍按主规格。保存的重建RGB数组和Scorer输入始终是[0,1]空间，浮点原件先评分后量化。

所有重建、去噪诊断、采样和初始控制使用eval加无梯度上下文；不得改变原始模型、EMA或AE状态。结束时核权重身份未变。训练路径只有待优化模型处于train状态，已冻结AE不参与梯度。当前网络没有dropout/BatchNorm，也仍保留这个调用约定。

## 系数、随机数与裁剪的精确口径

公共`schedule-f32.npy`是float32形状[5,257]的只读表，行顺序为`beta, alpha, abar, sqrt_abar, sqrt_one_minus_abar`，列为数学时间0…256。第0列依次0、1、1、1、0。其余beta由float64线性网格定义，alpha和abar在float64求得；两种平方根也先在float64求，再独立转float32。训练和DDIM直接查两条平方根行，不从已舍入abar另算一次sqrt。`schedule-f64.json`保存同样的五行、行名、shape与实际FP32文件SHA。

主规格中所有“CPU generator”均指锁定运行环境的`torch.Generator(device='cpu')`，不是NumPy或Python的生成器。randint/randperm输出int64，正态与均匀浮点输出FP32；权重初始化先产生CPU FP32再复制到目标张量。时间频率与固定位置的构造先float64后FP32，模型时间MLP实际输入FP32。Python与NumPy全局RNG仍进入检查点，以防以后实现辅助流程有意使用它们；参考训练输入本身不从这些全局流抽样。

梯度裁剪明确为PyTorch 2.9.1的`clip_grad_norm_(trainable_parameters, max_norm=1.0, norm_type=2.0, error_if_nonfinite=True, foreach=False)`语义；包括其范数计算与数值稳定项，不另写一份仅在实数运算中等价的缩放来宣称逐位相同。实际实现时需要对该锁定包读取并验证采用行为。优化后还须核权重与Adam状态有限，再提交step/EMA/检查点；若发现非有限，失败尝试不能产生COMMITTED成功状态。

## 恢复日志与失败行

四个20步恢复诊断都逐步记录1…20，覆盖普通训练“前10步、每100步和末步”的稀疏日志规则；这是为了逐项比较第8…20步。恢复比较规范化后的状态张量和值，不直接比较带路径/时间等元数据的`.pt`文件字节。最终模型、EMA、优化器、RNG、游标等语义状态仍须在同一锁定环境逐位相同。

Scorer对无效输入没有返回的`endpoint_equivalent_modes`由产物包装层补空列表。若Scorer给出的reason为空而完整条件失败，包装层采用`no_unique_template_within_radius`（模板未接受）或`condition_mismatch`（模板接受但条件不同）；原始Scorer返回值另存`scorer_raw`，不改写评分算法或把合法但错误的图伪装成输入格式失败。

每个模型采样作业全部1024槽处理完毕且文件齐全时，manifest可为`completed`，同时明确记录`failed_slots`；这不等于1024图都成功。进程/设备/IO异常导致有槽未处理时，attempt为`failed`，缺少的计划槽以`not_produced`占位纳入总分母，实际前向/解码计数如实填写。两种情况均不丢槽、不挑选重试成功子集。新的attempt单独保存，主报告按事先指定attempt汇总。

公共实现门槛与依赖门槛分开：AE先运行，真实缓存随后产生，缓存KL通过才允许相关LAT去噪器/采样/诊断；PIX只核自己的输入和KL。没有任何作业需要先完成自己才能启动。上述都是设计要求，当前所有模型作业仍未启动。
