# 703–704 / Lab32：来源与实际执行范围

2026-09-20。只写training-upgrade组研究/草稿和Lab32；没有修改已冻结Lab28/30、docs、共享配置或依赖。root批准：实际对照8/32历史，固定锚点/位置/初值/目标顺序/预算，旧test明确成为开发材料；GPU不运行或租用。

## 实际读过的一手材料

1. **PyTorch2.8 AMP页** <https://docs.pytorch.org/docs/2.8/amp.html>：实际打开并阅读约66–236行，混合精度说明、autocast签名/算子选择、不要主动half/bfloat16整个模型、前向与loss范围、backward在外、CPU bf16例子、返回tensor跨域转换、显式disabled子区域的文字说明。首次输出只覆盖这一范围，未将剩余op reference/XPU各后端表记为全文。原理采用固定2.8语义，没有声称通读AMP关联论文。
2. **PyTorch2.8 AMP examples** <https://docs.pytorch.org/docs/2.8/notes/amp_examples.html>：实际重点读Typical Mixed Precision、Working with Unscaled Gradients/Gradient clipping、Gradient accumulation（约104–191行完整）；同时返回并读到相邻gradient penalty开头，不使用其高阶导数内容。明确FP16 scaler的unscale应在完整累积之后，不能直接把等份`loss/iters`套到不等有效目标。本例实际BF16路径不使用scaler，CPU正式只FP32。
3. **PyTorch2.8 CUDA semantics** <https://docs.pytorch.org/docs/2.8/notes/cuda.html>：实际重点读Asynchronous execution约212–228、Memory management322–327；返回的相邻CUDA stream说明、reduced-BF16 reduction标志和allocator相关部分也可见，但未通读996行全页，不声称已核全部allocator/graph/MultiGPU机制。采用同步计时、allocated/reserved与empty_cache边界。没有执行CUDA例子。
4. **官方previous versions v2.8.0** <https://pytorch.org/get-started/previous-versions/#v280>：沿上批刚核的229–250行，包含OSX、Linux/Windows CPU、CUDA12.6/12.8/12.9构建分组。当前README以cu126演示新环境安装，未执行pip；不填未经核查的具体驱动最低版本。
5. **已安装Torch2.8.0+cpu源码**：通过inspect完整读`torch.cuda.is_bf16_supported(including_emulation=True)`、`torch.cuda.get_rng_state`、`torch.cuda.set_rng_state`三个函数与docstring。前者包括当前device、CUDA capability、emulation分支与ROCm分支；本例选择`including_emulation=False`且先set_device。后两者明确返回ByteTensor与所选GPU、延迟设置回调/初始化边界。底层CUDA kernel没有读取或执行。

复用已有实际阅读：第411/409/504涉及的randomness、serialization、optimizer load、CE ignore/分母；以及刚完成Lab30完整实现和结果。不增加重复全文阅读计数。两章案例与推导原创，没有移植easy-vibe选题或外部训练脚本。

## 实验预登记与开发边界

在正式训练前完成`training-upgrade-design.md`、两份context JSON、派生数据与`configs/predeclared.json`；后者记录已生成的数据与配置SHA，日期2026-09-20。这里确认的是它们均先于正式训练，不把文件列举次序当作创建时序。原24条全文不变，train16保留，已被读过的4val+4test成为development8；source_split可追溯，无新独立test。词表仍train-only283项，开发392目标中54UNK。

只改变`history_limit`8/32。每个字符/EOS是一个固定目标锚点，只计最后位置loss；短分支删除长窗口较早输入，保留末端原本对应的position IDs，位置表两边都32行。模型同布局/同初始化hash：`a0366fd055cb025dd5f40f08028530584c294487fb019116b5f766098fd22766`。单目标协议与Lab30不同，正文禁止将两实验当纯方法前后对照。

固定200update、至多16目标/update、micro4，末批真实分母，AdamW相同配置。两臂逐步indices/有效数量完全一致；各3192目标呈现。正式前仅跑2步工程检查，无写文件，不据质量调整。没有改变预登记配置、语料或seed。

## 真实结果

固定CPU32位结果，源脚本SHA `58e22a4a699bdf60017322d576499c679c8c408d8b7a82b003744e334d52d43e`：

- history8：200步trainNLL2.574258223823879/dev5.241078065366161，最佳已测点200。
- history32：200步train2.5795080716652636/dev5.293438132928342，最佳已测点160，dev5.290546495087293。
- 长历史这次没有降低总NLL，不改seed追求直觉；known338目标long较低，UNK54目标long较高，总体依然按392计算。
- 44,608参数，原始FP32权重/梯度/两矩为713,728bytes，不含activations/运行时，不称实测峰值。
- 正式CUDA字段全部null；torch.cuda.is_available()为false。**没有CUDA、bf16或其他GPU训练执行。**源码CUDA分支仅依官方接口与静态审读，CPU检测了缺设备错误，不将CPU检查冒称GPU实测。

注意力FP32子区域在正式运行前已写成显式`autocast(enabled=False)`：仅对q/k调用float而继续处于外层autocast不能保证matmul不再降精度。此修正在任何正式输出前完成，不改变对照配置。

## 实际检查与证据

1. **21组CPU行为检查**通过，涵盖预登记单因素、数据角色/词表、锚点覆盖/文档边界/EOS/UNK、位置ID、右padding/因果不变、初值/顺序一致、有效分母/ignored梯度、不等3+3+1累积vs大batch和错误均值反例、末批、实际更新/清零、完整/重复恢复、warmup/eval不改轨迹、手工NLL、sampler RNG、坏输入/设备/状态/配置/输出、CPU不填GPU指标。
2. **独立复算6组**：从原文重新构造锚点，不调用生产anchors/forward/evaluate；用保存的FP32权重转换为FP64，独立写LayerNorm、QKV、causal masking、attention、FFN、erf GELU和logsumexp，核两臂last train/development以及best development。容差3e-5，实际各均值最大差7.96532955149587e-8。JSON保存每文档分解及known/UNK均值。
3. **实际磁盘恢复**：在临时目录保存完整77步，再恢复123步，32分支所有checkpoint字段与正式last.pt相同，包括模型/优化器/sampler/RNG/history/evaluations/best。重复使用同一decoded对象恢复到78，与记录一致。foreign cwd CLI的77→78也一致，第二次拒绝已有输出目录。计时诊断不纳入checkpoint，所以不伪比较墙钟相等。
4. **4个正文Python块**在独立临时文件/进程实际运行：保留位置例子、known/UNK均值、CPU索引/Embedding类型、7目标不等累积标量梯度，均通过。CUDA命令为条件命令，没有执行安装或训练。正文片段中不能独立跑的AMP流程用text围栏并明确是摘录。
5. **12题答案**作者逐篇审读、位置/目标预算/分母/精度/内存/保存语义逐项核算。自动数12个details只是格式检查，不是数学正确性证明。内链指向既有701/702/413与同批新草稿。

`training-upgrade-independent-validation.json`保存独立数值/磁盘/cwd结果；`training-upgrade-validation.json`保存正文块/21检查/缺CUDA CLI真实输出。两个验证器默认不写，显式输出只创建新文件。维护验证器在检测到CUDA实际可用时会跳过“缺设备”反例，绝不为了复核该反例启动GPU训练；本轮执行的是无CUDA分支。

## 未执行及已说明的限制

- 无新的独立test、外部benchmark、多个随机种子或泛化置信区间；不把一次对照推广为短上下文普遍较好。
- 没有实现更多数据/字节覆盖/容量/长依赖任务，只写清后续可检验设计；不将它们记成已实验。
- 没有FP16/GradScaler、scheduler、异步worker/prefetch、多GPU或未完成microbatch保存。BF16/FP32以完整更新边界为合同。
- 验证batch默认32，大于默认train micro4，正文与README明确扩大模型后OOM要同时检查eval batch；不假称只减microbatch就解决一切峰值。
- CUDA参数/精度迁移有入口与检查，但设备/驱动/平台无法靠CPU复验保证。运行时匹配guard也不代表所有外部环境都完全相同；精确恢复结论只在实际固定CPU合同内验证。
- 未运行全站构建、公式渲染/浏览器或修改root已生成图；根代理接手独立审校与网页集成。
