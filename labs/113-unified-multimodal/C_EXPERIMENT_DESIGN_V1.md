# C：用固定原版Janus核对公开模型的两条路径

2026-10-19。B用于训练与信息瓶颈对照；C采用原版Janus-1.3B，检查看图问答Q与文生图G能否沿同一公开权重的两条视觉路径完成。本方案不把其他家族替换掉：Chameleon/Show-o/Transfusion原文与代码分析仍在正文，模型家族专题另行扩展。选择这一版是因为它的Q/G入口和必要资产已固定，不把较新的Janus-Pro接口混进旧版本。

源码78aa8ad49dfb6f97470b230e0c4258a3454f65f7，模型资产2cf2f4092e27d56c18860bb21ff910fb54cd77cb。采用代码MIT、模型另有DeepSeek Model License，原文入口与校验值在c-release-v1.json；适配采样循环保留C_THIRD_PARTY_NOTICE.md，明确改单图、设备、随机流、输出格式和记录。模型权重不提交本书。HF标签MIT不能覆盖README区分的模型许可。

## 公开能力与诊断边界

Q经SigLIP理解路径和语言出口；G按576个图码自回归并经VQ解码。公开入口不能直接当作本实验的统一重建/编辑训练程序。C另外设codec_R：仅用生成路径VQ的encode/decode做重建诊断，隔离表示损失；它不经过语言骨干，不能记为统一模型R或E成功。E的训练/评分保留在B。

模型加载必须核missing/unexpected/mismatched/error keys；不能用随机初始化的缺失模块运行codec_R。若完整实际加载发现不匹配，保留日志、停止主实验，先查配置与环境。当前未下载或加载权重，完整C实跑不作为已经完成的事实。

## 输入和请求矩阵

采用B测试族f10/f11共96图。原16×16 RGB用NEAREST放大24倍到384×384，保存16原像素SHA、384像素SHA及PNG文件SHA；每个像素成为24×24常色块。原处理器仍按固定资产运行（原do_normalize=false），不切换后来归一化true的资产。

Q：每图四问×full/no_image/swap_color三种条件，共1152请求。问答提示提供枚举形式，不透露答案；仅将实际PNG及固定问题交模型，文件名/scene_id不拼提示。swap_color按red→green→blue→red替换同族同亮度/位置/花纹的图，并按实际换后图片更新真值；同时保存与full的pair关系，颜色应变、其他属性应保持。no_image不传图片，仍按原问题真值记text-only基线，不声称它拥有视觉证据。raw文字/全部生成token及解析结果均保存；只允许预定大小写/空白/结尾标点/位置别名，不用关键词包含判正确。

G：24条件×4 seed(11/29/47/83)×CFG(5主方案、1预定对照)=192请求。提示限定384方画布、一个96×96方块、对应48/240起点、灰背景、无文字/多物体，checker为4×4格。亮度未指定；不要求输出与唯一参考图逐像素相同。所有条件与采样seed预先固定，不从测试结果挑最好的图。temperature=1，每次只生成1图、两CFG分支、576步，两个分支共享同一生成历史。

codec_R：96图各一次，输入归一到[-1,1]再VQ encode/decode，保留384原生重建、浮点输出、原生MSE与缩图诊断。主矩阵1440请求。另有validation族的一张图及其颜色替换组成6条preflight：Q三条件、G两CFG、codec_R一条；合计1446。全部模型job初始not_started。预检通过只说明能运行，不允许据它改主实验阈值后又声称预先固定。

## 输出与评价

PNG保留原生384输出，不用JPEG。按作者解码范围将float映射0..255后clip并截断为uint8（区别B的round），另存未裁剪float数组及越界比例。G保留576图码与它们的SHA；图片无效/调用失败/缺失都留在对应任务分母，不追加候选直到成功。

G有两栏：①原生384结构观察，通道差≥40为前景，记录面积、bbox及与目标96方块的几何符合度；②NEAREST缩到16后的B模板探针，记录颜色/位置/花纹/亮度解析与条件符合。缩图可能抹掉细小瑕疵，第二栏不叫原生画质或通用模型基准。固定人工审阅表另检查多余物体、字样、方块形状/棋盘格和描述匹配；这不是自动裁判已完成。

Q按问题种类与条件分别给请求/返回/可解析/正确数、总准确率和有效条件准确率；保存full↔swap_color配对结果。codec_R按原生RGB768×576坐标的MSE平均，另外给16缩图误差/解析范围，不能与B16原生损失直接合并。所有模型结果当前null/not_started，不填假分数。

## 实际加载与适配

本书适配器只读明确本地source-dir/model-dir，先核采用19源文件与7个非权重文件、model.safetensors长度和SHA。服务端再次声明4178706382B/SHA6e49e46b89583b401f957b1ada267c9d5656e3a463672cdf5ba80bc771974175；这不是本地权重已验证。设HF_HUB_OFFLINE/TRANSFORMERS_OFFLINE及local_files_only，只用本地注册的MultiModalityCausalLM，不执行任意远程代码或自动下载。

历史候选环境为Python3.10、torch2.0.1/torchvision0.15.2、transformers4.38.2等固定清单；原requirements未锁全部依赖，不能称作者提供了完整环境锁。c-environment-candidate-v1.txt是本实验候选，不是已通过整模型运行的环境。当前CPU有限检查环境另记，缺attrdict/einops/sentencepiece时不在主工作环境临时安装。

为避免旧config要求FlashAttention2而使CPU/通用GPU入口失败，运行时明确将语言子配置attention改为eager，保留原JSON文件不改，并记录这项适配。按实际本地类直接构造VLMImageProcessor、LlamaTokenizerFast和VLChatProcessor，避免新库内置Janus-Pro处理器替代旧注册类。Q像素显式to(device,dtype)，避免原to()默认bf16混入CPU float32。

Q的full/swap使用原处理器的system_prompt和模板；no_image用相同system_prompt构造纯文字模板，不走虚构图片槽位。G沿作者空system_prompt模板加BOI。pad必须100015、BOI100016、EOI100593、placeholder添加后100594且小于102400；不将语言image_N编号当VQ图码。

G CFG在float32 logits上计算并以每请求CPU Generator采样，再将同一token回填两分支；这是可复查随机流的适配，不声称与原GPU全局RNG/bf16算术逐位一致。保留两分支即使CFG=1，不据优化掉一支制造算力优势。固定576步，不提前用文字EOS结束图像。

## CPU、单GPU与多GPU

CPU完成计划、资产校验、输入PNG/评分/有限采样器检查。整模型CPU使用float32也可能需要大量内存与时间，不由权重文件4.18GB推断峰值。单GPU显式选bf16且硬件支持时才采用，先单条Q/G/codec_R全链预检，记录权重加载、视觉编码、语言cache、图码采样和VQ解码峰值/时间。

语言24层、16 KV头、head_dim128、G两分支；bf16 KV每位置名义2×24×2×16×128×2=393216B，长度为实际模板token+已生成图码数。这个算式不含临时注意力/模型权重/VQ，也不是显存实测。Q的一分支与G两分支分开计。将默认16图/32分支降到1图/2分支是本实验的显式内存选择。

多GPU优先独立推理：按固定main请求序号index mod world_size分片，每卡完整模型、独占输出目录，种子不含rank。汇总核无重复/遗漏，失败/缺失保留。复制不能降低单卡驻留权重；需要模型切分时另采用受支持方案，当前自定义模型_no_split_modules为空不等分片已验证。没有伪造torchrun/张量并行可用性。

恢复以请求为单位：每条写raw/output及record；进程中断后只在新目录重跑指定request_id，汇总保持旧记录并拒绝重复，不自动覆盖。没有实现576步中途的KV磁盘恢复，不能凭seed声称精确续采样。完整运行记录依赖source/资产/库/设备/dtype/attention/预处理/提示/采样/解码/评分身份。

## 执行前有限检查规格

1. 资产/版本：全部采用源与非权重SHA、pad与模板/归一化字段；缺权重/错SHA拒绝。三个新增__init__已全文读，确认collections补丁与类导出；下载不算阅读。
2. 输入图：98张规划PNG的16→384映射、PNG读回与RGB哈希；24倍整数对应，原16探针可恢复。没有运行真实视觉编码器。
3. 请求计划：6预检+1440主请求，Q1152/G192/codec_R96及swap配对真值，所有状态not_started；rank分片无重无漏、seed不依赖rank。
4. Q解析：枚举/预定别名接受，否定句、长解释、混合答案拒绝；错误/缺失保留分母。
5. 生成适配：固定小logits的CFG坐标、温度与CPU种子；有限三步替代评分器验证两分支历史相同、cache传递及停止计数，不冒称运行576步真实Janus。
6. 图像评价：规则绘制上界、错误颜色/位置、细小原生瑕疵被缩图抹掉的反例，原生/缩图分开；不冒称模型输出。
7. 运行入口：源码编译与缺资产CLI门槛、必要接口约束；不加载4GB权重、不执行完整Janus、不安装候选环境。

完整C设计与这些有限检查可以交付，但真实模型能力/质量、完整环境和GPU实跑仍为未验证；用户要求完整实验设计，不默认全跑1446请求或产生云费用。
