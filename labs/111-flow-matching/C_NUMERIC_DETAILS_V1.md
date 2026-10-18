# Lab111 C 数值与边界细则

本文件与C_SPEC_V1.md及c-contract/plan/sources共同采用，最终绑定见c-adopted-v1.json。主规格和首轮11项检查保持原字节；以下补足精度、缩放和运行门槛的解释，不改变175作业矩阵或声称任何真实模型已经运行。

## FP16权重不等于全部状态一直FP16

SD3的原`BaseModel.apply_model`先把状态/条件转到模型dtype，主网络返回后立即`.float()`，再作`model_input - model_output*sigma`。原`sample_euler`仅在循环前从初始x建立一次s_in。以FP16初态和FP32 sigma网格进入时，首轮模型入口前的状态为FP16，denoised和Euler输出变为FP32；之后求解状态保持FP32，core入口仍由包装器转FP16。s_in仍为FP16，`sigma_hat*s_in`这一向量也会舍入到FP16；timestep接口先在该sigma的dtype中乘1000，随后apply_model才`.float()`。不能把FP16网格或每步强制state.half()替换进来。

`c_dtype_probe.py`只用CPU小数组、原wrapper和参数为零个的替身core验证该类型路径：三次调用状态依次FP16/FP32/FP32，core输入均FP16、denoised均FP32；网格约.314159传模型后为.314208984375。只移除了采样器CUDA autocast装饰器，no_grad保持，没有证明真实CUDA内核已验收，也没有重跑旧A检查。生产H仍保持原autocast；真实类型轨迹需在S-model-boundary记录验证。

P Euler完全沿原路径。P8中点用同一初始x建立固定s_in，首阶段和中点都调用相同CFGDenoiser/BaseModel：模型时间按`sigma_stage*s_in`形成，而to_d的除数用FP32实际stage sigma经append_dims。中点先按FP32网格求sigma_mid，dt为相邻网格差，k1/k2和中间状态遵循上述提升，不额外降精度。第一阶段的half初态只出现一次；恢复必须保存原s_in或其dtype与确定值，不能根据已经FP32的中途x重新建立FP32 s_in后声称恢复相同。

同样，原Euler恢复不能只存x和下一步数：若新进程从FP32 x重新运行函数，会把s_in变成FP32，模型sigma的舍入随之改变。C恢复适配器必须显式保存/恢复初始s_in，或等价的原始dtype+全1值，并核完整轨迹逐位一致。D的同环境恢复门槛需覆盖这一状态，不能只存RNG。

## 只有一次潜变量变换

主规格第8节的“process_out”就是`z_model/1.5305+.0609`这一次变换：保存z_model，调用一次process_out得到z_vae，然后直接decode(z_vae)。不是调用process_out之后再除1.5305、加.0609。VAE decode本身有CUDA FP16 autocast，输出后原入口转FP32并量化；保留process_out前后的实际dtype。没有init_image，因此本矩阵不调用VAE encode的随机后验采样。

## 运行门槛的比较与分母

R-forward在同一已加载FP32模型、同一给定noise、同一时间/批大小和设备下，对原第一步与P封装第一步作逐位比较；没有不同数学时不使用宽松误差掩盖适配错误。S-model-boundary同样用给定noise/条件核原Euler第一步与P Euler第一步逐位一致；中点没有被错误要求等于Euler。两者实际权重前向次数、模型覆盖与失败各自记录，现有玩具检查不完成这些门槛。

RF特征分块门槛用预先保存的16张有限uint8斜坡/常值图，在同一TFHub模型/设备上比较一个batch16与两个batch8合并输出，pool_3和logits逐元素allclose(atol=1e-4,rtol=1e-4)，同时记录最大绝对/相对差。不通过则停止该批大小移植，不能把“同一个网络名”当可比证明。此处16图不是预训练图像模型输出，也不出生成质量分数。

RF诊断/细参考的L2、相对门槛与RMSE都基于inverse_scaler之前的原始模型坐标。观察包装在inverse_scaler入口复制原状态，再执行原缩放；不能从量化图或缩放后舍入数组反推“原状态”。H/P主评测仍使用原缩放+量化的图，诊断误差不用于挑选checkpoint。细/粗RK45都检查success与有限性；不存在实际参照时字段null+reason。

TF-GAN指标门槛使用小型明确特征/logitsfixture核原函数的有限性、自距离与已知边界，保存实际函数输出；不能将这些合成特征结果写成图像质量。KID各块两组都须至少2行，参考M太小则门槛失败；块标准误只有一块时按源保留NaN原因，用JSON null表达，不造0。各C主指标要求全部50,000指定ID有效；若额外H176/P48生成点失败也须记录，不能仅凭截取后恰好有效就隐藏采样失败。

相同SHA排序摘要用整数row_id或slot作为破同序规则；种子和整数ID十进制无前导零，prompt_id按输入JSON原样S00…S07，键无末尾换行。所有运行门槛和D资源绑定仍待执行，不改已有结果的通过范围。
