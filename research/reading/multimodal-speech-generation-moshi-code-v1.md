# 1610：Moshi/Mimi固定PyTorch推理实现阅读

2026-10-16。中断前functions cell218没有交付可用输出；恢复wait确认cell不存在，5faa25重新核HEAD=origin/main=a0089618且工作区洁净。没有据中断重启模型或训练。

官方GitHub commits API以until=2024-10-02T23:59:59Z返回提交[1fbbf36ba0658357860a64d573e1dfca47f0fe06](https://github.com/kyutai-labs/moshi/tree/1fbbf36ba0658357860a64d573e1dfca47f0fe06)，committer时间2024-10-02T15:28:58Z、message Dockerized (#99)，证据9229d5。1fa5a4读该提交树，0d31ae从官方raw入口下载16个选定文件，缓存.references/multimodal-speech-generation/moshi-code-1fbbf36。它是与论文同时期的公开快照，**未证明就是论文训练或全部评测所用代码**，也不是当前最新版本声明。

仅静态阅读，没有导入或运行上游程序、安装依赖、拉权重、读音频或启动服务。下载的16文件并非全部通读：下表明确完整与局部范围；LICENSE-APACHE下载未读，未采用Rust实现。文件SHA/范围见research/manifests/multimodal-speech-generation-moshi-code-v1.json。

## 已读范围与观察

| 文件（相对上游根） | 实际范围 | 证据 | 具体观察 |
|---|---|---|---|
| moshi/moshi/models/loaders.py | 全159行 | b3669b | 单声道24k、codec12.5Hz；SEANet ratios[8,6,5,4]由encoder反序使用，乘积960。量化器总32层但部署设active8；LM n_q16输入/dep_q8输出，delay共17项。 |
| moshi/moshi/models/lm.py | 全488行 | b3669b、f9ea2a | text_linear由Temporal输出文字；Depth逐个生成8层，首输入是刚采样文字，之后是前一音频码。用户8层作为外部输入。每个时间步新建Depth streaming上下文，Temporal状态跨时间保留。 |
| moshi/moshi/models/compression.py | 全474行 | f9ea2a、2e9321 | encoder→Transformer→stride2降采样→量化，解码反向；conv模式是采用路径。forward按原长度裁掉padding，独立decode返回可能多出的padding，二者不能互换。 |
| moshi/moshi/modules/resample.py | 全119行 | 2e9321 | learned stride2卷积kernel4、channel-wise可选；上采样channel_wise由compression的历史兼容标志传入。不要把一般文档“线性插值”当本配置实际路径。 |
| moshi/moshi/quantization/vq.py | 全340行 | 2e9321、ff38fd | semantic与acoustic都输入同一x、各自input/output projection，输出向量相加、编号沿K拼接；并非先从x减去语义向量才进入acoustic。部分训练开关仅保存字段，不由此证明实现了论文完整训练。 |
| moshi/moshi/server.py | 全275行 | ff38fd | PCM累计到frame_size1920，Mimi→LMGen→Mimi解码→Opus；文本取tokens[0,0,0]并隐藏0/3。断连close直接结束，未见剩余短PCM或LM延迟尾部的显式flush。每会话reset，整会话由lock保护。 |
| scripts/mimi_streaming_test.py | 全102行 | ff38fd | 独立脚本会下载权重并读bria.mp3，未执行。编码循环没有with mimi.streaming，解码有；因此不能因文件名宣称它已经证明流式编码与整段一致。 |
| moshi/moshi/modules/streaming.py | 全363行 | 81038e、e1ae29 | streaming上下文建立/退出清状态，reset递归；RawConv留不足窗口、ConvTranspose留重叠尾。内置测试裁短离线参考再比较有效前缀，不能证明所有尾采样已输出。注释提flush不等本类存在完整flush实现。 |
| moshi/moshi/modules/seanet.py | 95—245行，局部 | 81038e、e1ae29 | encoder反转ratios、hop_length乘积960，stride序列4/5/6/8；forward按顺序调用构造模块。未完整读decoder/residual block。 |
| moshi/moshi/modules/transformer.py | 155—750行，局部 | e1ae29、73049c | multi_linear/每深度权重、环形KV、causal mask、Layer/Transformer/ProjectedTransformer；未读1—154的norm/位置辅助。context以本模块输入步计，mask允许delta≥0且delta<context。环形位置边界另见下文。 |
| README.md | 全276行 | 73049c | Python/MLX/Rust三个后端分开，PyTorch当时不支持权重量化，Windows不承诺支持；L4 GPU上“as low as200ms”补充硬件，但没有完整计时/网络协议。原文是2024快照，不作为当前安装建议。 |
| moshi/README.md | 全157行 | 73049c | 正确示例用with mimi.streaming编码，要求总采样点1920倍数；LM返回[ B,9,1 ]。第104行把文字写tokens_out[:,1]是注释错误，实际程序/解码切片证明文字在0。示例也没有补LM延迟尾部。 |
| LICENSE-MIT | 全23行 | 73049c | 许可要求保留版权及许可文字、无担保；保存上游原件，不把论文许可代替代码许可。 |
| moshi/LICENSE | 全23行 | 73049c | 与根MIT文件字节相同，记录重复映射，不计另一份独立许可来源。 |
| moshi/LICENSE.audiocraft | 全21行 | 73049c | AudioCraft来源MIT及Meta版权说明；引用/改编时与Kyutai来源一并保留。 |

## 可以澄清的实现事实

### 流索引与特殊值

loader的n_q=16是音频输入流数，num_codebooks=n_q+1=17包含文字；dep_q=8只生成自身音频。用Python零起始索引：

| 索引/值 | 该固定实现中的含义 |
|---|---|
| k=0 | 文字 |
| k=1…8 | 自身音频八层，由Depth预测 |
| k=9…16 | 用户音频八层，由step(input_tokens)提供 |
| 返回out[:,0] / out[:,1:] | 文字 / 同一物理输出帧的自身八层音频 |
| audio ID0…2047 | 普通codec编号 |
| audio ID2048 | initial token，输入嵌入有额外位置，输出分类头不生成它 |
| text ID32000 | 初始文字token，当前text head只输出32000类即0…31999 |
| text ID3 / ID0 | 对齐PAD / EPAD |
| −1 / −2 | 零嵌入控制值 / 尚未生成哨兵，均不是普通codec编号 |

据此可以修正论文推理段的9层自身音频歧义，但不能把此推理类当作论文完整的双边生成训练类：它只提供8个音频输出head。模型如何训练用户侧输出不由这些文件全部披露。

### 先完成当前Depth，再进入下一个时间步

forward_text把16路音频与文字的输入嵌入求和，得到Temporal输出和文字logits；depformer_step先拿新文字，再循环8个音频码本。Depth上下文每个外层step进入一次、退出清空；per-step projection/attention/FFN参数按码本位置选择。不能把Depth cache跨全部声音时间不断增长，也不能把输入17路等同每步生成17路。

LMGen缓存长度是max_delay+2，当前配置为3；它是延迟编号环缓存，**不是**Temporal每层context3000的KV缓存。两种缓存作用和大小不同。

### 帧率和上下文位置

loaders计算encoder_frame_rate=24000/960=25Hz。compression在encoder Transformer之后降采样到12.5Hz，在decoder Transformer之前升回25Hz。所以配置context250针对25Hz表示，名义10秒；不应拿最终12.5Hz计算成20秒。Temporal context3000则针对12.5Hz联合步，名义240秒。帧数、包含当前帧的区间跨度与模型多层有效感受野是不同概念。

这只解决配置/模块位置，不证明历史实现每一步恰好保留全部250/3000位置。transformer.py 271—275对delta==0的环形槽位返回end_offset，结合408—410因果mask会把它视为未来；例如容量3、end_offset3时位置计算为[3,1,2]，预期物理历史为[0,1,2]。这是静态代数发现的历史边界疑点，未执行原模型或查其后续修复。本文不采用该环缓存实现，也不拿它做真实模型验收；后续D选定版本须重新核边界。

### 初始与结束不是普通的中间行

LMGen.step先按流delay写用户输入，再在offset≤delay的位置覆盖initial token。静态跟踪可见最初若干输入位置受此覆盖规则影响；不宣称每个新到达首帧都未经处理保留。输出增加offset后，在offset≤max_delay时返回None，之后用不同流的delay从环缓存gather对齐到同一物理帧。

当前max_delay1时，第一次调用无可返回的完整输出帧；调用N次最多返回N−1帧。step自身没有自动EOS终止或有限输入flush，server断连亦未补剩余步骤。因此“生成了N步”不自动等于“已拿到N个可解码音频帧”。A2将明确有限矩阵中N+D行的作者合同，不冒充逐指令复刻LMGen的全部起点策略。

Mimi本身又有独立尾部问题：官方README89—92要求流式输入总长度为1920倍数；未满一个codec帧的PCM不能靠退出上下文自动补完。它与LM声学延迟、网络封包、播放器缓冲分别计数。

## 保持未知的内容

- 论文训练词对齐的秒→帧取整、式5的j起点、碰撞词处理和全训练loss mask，没有在本次推理文件中得到完整实现；不能称这些疑点全已解决。
- 模型权重/数据具体revision和许可全文尚未获取。README说权重CC-BY4.0，只记录声明，不据此完成D资产验收。
- 音频200ms在根README具体到L4 GPU，但网络、batch、冷/热启动、开始/结束事件分位数仍未充分说明；没有本项目硬件测量。
- 代码中未采用路径/旧注释也可能有问题；只记录影响本书概念、资源设计与验证范围的发现，不扩为整个项目安全/兼容性审计。

后续教学代码原创实现有限声码表、依赖集合和loss核算，不复制上游模型实现。引用使用固定SHA链接，保留作者/原许可映射。A2不下载权重或模拟音质分数。
