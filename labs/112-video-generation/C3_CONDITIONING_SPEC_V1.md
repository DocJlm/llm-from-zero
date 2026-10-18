# C3：条件、训练目标和调用中的时间编号

先固定预期，再执行有限CPU检查。源仍是CogVideoX `7a1af7154511e0ce4e4be8d62faa8c5e5a3532d2`，清单为conditioning-source/support以及先前support。保持被选AST语句不变；不执行完整SAT、T5、预训练Transformer、视频采样或训练。代码许可和归属沿用UPSTREAM_NOTICE。

PyTorch2.9.1+cpu、单线程；einops0.8.1仍用已校验隔离缓存。基础Mixin使用nn.Module替代。构造配置由本地白名单工厂返回明确的小依赖。GeneralConditioner使用确定性嵌入替身，不是T5实测；AdaLN测试使用Identity注意力/MLP和归一化，只测调制/门控路由。VideoDiffusionLoss只替代size1并行环境与broadcast/noise来源，实际损失、Denoiser.forward和VideoScaling均执行。所有替代在报告列出，不获得多卡或完整网络信用。

| ID | 固定输入/范围 | 独立预期 |
| --- | --- | --- |
| C301 | α=.6、β=.8、z=2、ε=−1，v=αε−βz；原VideoScaling | z_t=.4，v=−2.2，αz_t−βv=2；v误差.25对应重建误差−.2，加权平方误差.0625；α=0时仍可从v恢复z，不在β=0处计算除法 |
| C302 | 原VideoDiffusionLoss、Denoiser.forward与VideoScaling；两样本z=[2,−1]、ε=[−1,3]、α=[.6,.8]，预测v加[.25,−.5]；仅size1广播替身 | 加权逐样本loss=[.0625,.25]；conditioner收到原batch，idx传给网络，两样本各所有帧共享各自α；模型并行广播只同步噪声和idx，不等于把一条视频所有帧噪声设相同 |
| C303 | 原GeneralConditioner配确定性嵌入；训练bernoulli固定[1,0]；随后get_unconditional_conditioning(force txt zero) | 第一条整份文本嵌入保留、第二条全0；推理条件分支无随机丢弃、无条件txt全0、原ucg_rate=.5恢复。此“无条件”仅指去掉文本，非必然移除图像 |
| C304 | 原ImagePatchEmbeddingMixin＋unpatchify；1×2×1×4×4编号输入、投影恒等；空间patch(1,2,2)或时空patch(2,2,2)，前置一个文本token | 分别8/4视觉token、每token4/8数；去掉文本后unpatchify逐元素还原。维度约定BTCHW，文本在前 |
| C305 | 原AdaLNMixin.layer_forward；文本/图像token初始全1；attention/MLP/LayerNorm替身为Identity；图像gate_msa=1、text_gate_msa=1、text_shift_msa=2，MLP门为0 | 文本输出全4，图像全2；显示两个模态调制不同，未验证真正注意力或完整Transformer |
| C306 | 原DynamicCFG＋NoDynamicThresholding，scale6/exp5/num_steps50；无条件10/条件20；直接step0/25/50；另执行原VideoDDIMSampler.denoise接实际50步离散日程 | 直接系数1、1+3*(1−cos(π/32))、7；实际调用step_index=50−训练日程索引，首−949末31，超出0—50且不单调。保存全部50个实际系数，不能根据函数形状宣称调用路径平滑增强；不运行采样状态更新 |
| C307 | 原DiscreteSampling配10个时间位置的显式表；模拟world16/groups4，再world20/groups5 | 前者interval=floor(10/4)=2，rank组只覆盖0—7，8/9缺失；后者完整覆盖0—9。num_idx可整除group_num是完整覆盖条件之一；模拟rank查询不是多卡运行 |
| C308 | 原DiffusionTransformer.__init__局部路径，来自原5B配置的标量patch_size=2；只传初始化所需参数 | 在patch_size[1:]处TypeError，早于BaseModel及权重初始化；较晚代码要求序列，旧配置未适配。此为预期接口不兼容观察，不算生成成功，不修改上游 |

FP64算式与patch还原容差1e-12；C302实际loss输入经原代码float转换，用FP32容差1e-6；调制整数可精确比较。C306保存实际标量、调用索引和单调性，除三处手算点外不预填“实测曲线”。C308保留异常栈；不把未执行的修复称为已解决。C2及先前检查不重跑。
