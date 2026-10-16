# Lab106 D：Qwen训练适配与CPU核对合同

2026-10-17。固定Qwen3-TTS源码022e286b、transformers4.57.3；源文件身份写入training-inputs-v1.json。本文件是D08/D09设计，不是已经跑通的Qwen训练器。先固定材料与期望，再执行小张量和两进程CPU核对；没有下载权重、录音或GPU训练。

## 先把每个位置的意思写出来

选定单说话人、Auto语言、完整文字先给出的非流式条件。原dataset把角色三个token、提示标签、说话人向量、文字、文字结束、codec BOS、T帧真实声码及codec EOS按顺序排好。这里L表示去掉尾部模板后仍含三个角色token的文字长度，第一帧位于a=L+7，EOS位于a+T，序列有效长L+T+8。真实执行前必须核tokenizer产生的角色/尾部标记，不把固定切片3和5当所有模板的通则。

预测帧t第一码本的状态在a+t-1；预测结束的状态在a+T-1。当前输入行a+t可包含该帧全部16个真实声码，用于预测下一帧；不能把该行状态拿来预测同帧尚未生成的残差声码。

| 核对点 | 固定来源的行为 | 作者适配 |
|---|---|---|
| 文字维度 | SFT直接加文字嵌入；推理使用text_projection | 重用已学习的两层投影；投影后再乘text mask，避免bias穿过被遮位置 |
| 第一组标签 | SFT传input[:-1]、labels[1:]，ForCausalLMLoss还会移位 | labels=None取得logits，对logits与labels[1:]直接计算一次CE |
| 同帧条件 | SFT用codec_mask[:-1]取已读当前完整帧的状态 | 使用目标位置掩码codec_mask[1:]选前一行状态，配当前帧16组标签 |
| 残差组标签 | helper提供15个逐组logits，默认因果loss又移位 | depth输入为前一行状态、c0…c14；取15个逐组logits，对c1…c15直接CE |

这些问题针对固定版本及默认loss映射；不是对所有版本、训练结果或模型质量的推断。两模型同维也不证明可以跳过学习投影。CPU小张量检查将执行已读源码中独立的collate_fn和两个loss函数；不导入Qwen整包、不运行Transformer、codec、speaker encoder或模型权重。

## 真实适配器的前向合同

把所有可训练子模块调用放进一个nn.Module.forward，再将该模块整体交给DDP/Accelerator包装。外部先以eval、固定24kHz参考与冻结speaker encoder生成同一说话人向量；登记参考SHA/裁剪/声道/重采样与向量SHA。将冻结向量设为buffer，避免把无梯度speaker encoder混进优化器或DDP可训练参数。训练和导出使用同一向量。

在forward内：

1. 从talker.get_text_embeddings取文字嵌入，经原talker.text_projection，再乘text_embedding_mask；不能只在投影前乘零。码本0嵌入乘codec_embedding_mask，说话人位置额外加固定向量；残差1…15各自嵌入只在codec_mask为真处求和。表中ID0是数据值，不自动视为padding。
2. talker(inputs_embeds=embeddings[:,:-1], attention_mask=attention_mask[:,:-1], labels=None, output_hidden_states=True, use_cache=False)。对返回logits与codec_0_labels[:,1:]做CE(reduction='sum',ignore_index=-100)。固定输出hidden_states外层还包着codec_ids，须按已读结构取最终层状态，不根据变量名猜层次。
3. frame_mask=codec_mask[:,1:]。用它取前一行hidden，并以codec_ids[codec_mask]取得相同样本/帧顺序的16组目标；显式核数目、位置与顺序一致。不能只核两个张量行数相等。
4. depth输入连接[此前状态, embed(c0), embed(c1), …, embed(c14)]。调用code_predictor.forward_finetune(labels=None,use_cache=False)，重用其small_to_mtp_projection和15个head；直接CE(logits,c1…c15,reduction='sum')。不调用原helper的错误默认loss再把结果当已校正。
5. 返回主损失分子S0、残差分子Sr及有效目标数N0、Nr。N0含每条真实请求的EOS，Nr只计真实帧×15；提示、角色、说话人条件和批次补齐没有监督。记录两项均值及0.3的作者比较权重，不把两项随意合成同一个token分母。

语言显式指定时，推理会增加语言token并改变提示长度，speaker位置也不再固定为6。第一版Auto合同必须在输入层拒绝伪装成已使用的language字段；若支持Chinese/English显式条件，另构造与该推理分支一致的提示位置并检查，而不是仅保留JSON字段。

## 多卡与梯度累积采用哪个分母

一个优化器更新窗口内，先把所有rank和所有微批的有效数相加，得到C0和Cr。目标为ΣS0/C0 + 0.3ΣSr/Cr。DDP默认对各rank梯度取平均；R个rank的每个微批因此反传R×(S0/C0 + 0.3Sr/Cr)。已经用整个窗口分母后，不再除微批数。前面微批把forward和backward一起放入no_sync，最后一个同步。

C0或Cr为零时该项采用与图相连的零，不做0/0；两者全零则所有rank一致跳过优化器、scheduler和梯度裁剪，不能让AdamW在“无数据”窗口继续衰减参数。最后窗口只有一个微批就按实际全局计数更新，不套预定累积长度。各rank必须有相同集合通信/同步顺序；某rank末批没有真实项时使用明确零权重占位前向，不悄悄重复真实样本来凑数。真实日志需标出占位项不进入任何指标分母。

若继续用Accelerator，其backward对累积长度的缩放必须一并核对；不能直接把上述原生DDP公式与另一个隐式除法叠加。先完成原生DDP基准再确定包装配置。实际GPU还须核BF16/FP16缩放、溢出skip、梯度裁剪、不同后端及全局batch的实际组成。

## 保存、恢复和导出分开

恢复点选在优化器更新边界：无未完成累积梯度，先完成通信，再保存全部可训练参数、优化器moments/step、scheduler、AMP scaler、已完成更新数、每rank随机状态（Python/NumPy/Torch CPU/CUDA）、数据/分片顺序与下一个游标、依赖/输入/来源SHA、固定参考向量。保存到新目录并登记文件SHA，恢复时核world size、分片规则和游标。更换world size的精确恢复不在首版等价合同内，需另制定重分片政策。

本次CPU核对仅使用Torch CPU随机数：验证恢复后的下一组抽样与不中断路径一致，模型本身无dropout；不能称已验证带随机增强的Qwen恢复。检查点由本次程序自行生成，加载用weights_only=True。GPU/RNG/scaler和真实数据worker仍按上述执行门槛保留待核。

推理导出另存目录，保持完整文本tokenizer/声码器/配置。核说话人ID不越界且不冲突、配置与嵌入行一致；原脚本直接写3000只是一种实现选择，不能默认所有候选均安全。恢复训练继续使用完整检查点，不能拿只剩推理权重且删去speaker encoder的导出目录代替。D08训练/验证/测试、参考音频和评测材料必须先按文本/说话人/录音来源隔离。

## 冻结的CPU检查

training-inputs-v1.json含两条作者声码表、有限token配置、固定源码身份和两头小网络的数据/窗口分配；声码表不是音频编码结果。

- 索引检查：执行已读collate_fn，核A的L5/T3首帧12、B的L4/T1首帧11；正确主目标状态位置A11…14、B10…11。核默认loss二次移动、残差每帧15目标变14，以及同帧状态可以读到目标残差的因果反例。投影4→3及bias mask用小张量/梯度检查，非模型修复实测。
- 两进程CPU/Gloo：float64、单线程，第一窗口两微批、全局主7/残差6，第二个末窗口一微批、主1/残差0，第三个全空窗口跳过。检查每次梯度/参数对照单进程相同全局目标，两个rank相同，错误局部均值及漏乘R会被反例识别。
- 在第一个窗口后保存两rank检查点，继续后两窗口，再从已保存状态恢复并重做后两窗口作对照；这是首次实验内部的恢复比较，保留各阶段轨迹。核参数、优化器、scheduler、更新数和下一组Torch随机数；不报告GPU速度。

CLI输出为Lab results下新目录，拒绝已有/外部路径及-O；保留源/输入身份、完整逐位置记录、每rank轨迹、检查点与失败。若启动句柄仍活跃，继续轮询同一进程；错误或环境限制如实保存，不把未完成运行改写为通过。真实Qwen适配器和完整D仍需按本设计接入/验收。
