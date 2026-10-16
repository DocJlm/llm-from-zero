# Lab105 B1：固定Whisper规则执行前规格

2026-10-16。原始源码固定31243bad24cc746f07d4c8bfdd2d974872cb1803，MIT许可、哈希和阅读范围由multimodal-asr-whisper-code-v1 manifest绑定。原函数不改写；只调用真实tokenizer、输出规则、排序、Numba CPU DTW、中值滤波、标准化和标点合并。所有logits/序列/代价/WordTiming均为作者给定材料，不是模型输出。不得调用load_model、Whisper构造器、完整decode/transcribe/find_alignment，不下载神经网络权重。

环境：Python3.13.7/NumPy2.3.5/Torch2.9.1+cpu，tiktoken0.12.0、numba0.62.1、llvmlite0.45.1、more-itertools10.8.0、regex2026.9.29；Torch与Numba线程数1。新增.venv-asr为独立覆盖环境，只读复用.venv-dense内的既有Torch/NumPy，未升级旧环境。素材仅两份BPE ranks和拼写表，不把解析文件当逐词阅读。

## W01—W16预先约定

| ID/类型 | 输入与固定期待 |
|---|---|
| W01/功能 | multilingual99：eot50257/sot50258/zh50260/transcribe50359/translate50358/no_speech50362/notimestamps50363/timestamp_begin50364/n_vocab51865；zh转写与翻译前缀顺序正确。English-only只保留sot50257。100语言加入yue并使timestamp_begin增1 |
| W02/功能 | 原tokenizer对作者中文“看看这一页。”、英语“ Read page 3.”、含重音的“ café Å”和原样替换字符U+FFFD文本往返不变；unicode切分重组文字/编号一致，不假定一组恰好一个汉字；99语言选择yue拒绝，100接受 |
| W03/功能 | 编号timestamp_begin+54表示1.08秒，+100为2.00秒；decode丢这两个时间戳而decode_with_timestamps保留；0.00—30.00共1501个符号，非1501个输入位置 |
| W04/功能 | SuppressBlank仅首步把encode(space)与EOT设-inf；后续新logits不变。不是CTC blank |
| W05/功能 | ApplyTimestampRules初始范围index0..50（上限1秒）之外全屏蔽；直接helper上限0只允许0，不能外推高层构造器对数值0的处理 |
| W06/功能 | 开始时间戳后禁止连续时间戳；文本后的结束时间需大于开始；结束戳后可用同值作下一段开始，普通文本被屏蔽；同值第二戳后必须回到非时间戳。用高文本/EOT logit压住总质量规则以单查语法 |
| W07/功能 | 两文字质量.30/.28，两个合法时间戳.22/.20：时间戳总.42小于文字总.58却大于单一最大文字.30，原规则应屏蔽文字。不能解释为时间戳总概率超过一半 |
| W08/功能 | GreedyDecoder温度0取argmax；已EOT行保持EOT且累计分数不变。温度2从作者.25/.75两候选采样，固定seed20261016，记录实际选中值；分数须用未除温度的log概率。finalize追加EOT不增加分数，不冒充实际采样到结束符 |
| W09/功能 | 两作者候选长1/4，累计log分数-1/-2；默认长度归一化选长4，length_penalty=0或1都选长1。仅测非空候选，不声称所有空输出已处理 |
| W10/功能 | 3×3代价[[0,9,9],[9,0,9],[9,9,0]]，原CPU DTW路径成本0，与独立最短路一致 |
| W11/缺陷诊断 | 2×2代价[[0,0],[1,0]]，源码严格比较平局疑点：预期原CPU选路径(0,0)→(1,0)→(1,1)，成本1；独立最短成本0。此项若证实是缺陷确认，不算DTW功能通过；不外推真实音频受影响比例 |
| W12/功能 | median_filter([0,9,0,9,0],3)反射边界结果[9,0,9,0,9]；长1/width7按原短输入分支不变 |
| W13/功能 | Basic('[noise] CAFÉ, 看看!')保留结果前后空格：' café 看看 '；remove_diacritics后' cafe 看看 '；split_letters('看看！')为'看 看 '。English的can't/twenty one与can not/21两句同为'i can not read 21 pages'；Colour/centre/theatre→color center theater；one hundred and five dollars→$105；John's book→john is book，说明规则不保证语义无损 |
| W14/功能 | 作者WordTiming：' ('/[10]/0..0.1/.8，'read'/[11]/.1...4/.9，'.'/[12]/.4...5/.7。合并后中间项' (read.'和[10,11,12]，原read的start/end/prob保留；标点项清空，不当实际对齐结果 |
| W15/功能 | 原_get_initial_tokens在明确作者状态上调用：n_ctx20/sample_len6、7个prefix编号100..106、12个prompt编号200..211；应保留prefix末4、prompt末9，顺序sot_prev+prompt+sot_sequence+prefix，总17。不构造或运行模型 |
| W16/边界观察 | 上例sample_len10使max_prefix_len=0；源码[-0:]实际保留全部7个prefix，总20。记录原行为，不能宣称按0预算截成空；不判断作者意图或把该观察当上下文预算保证 |

浮点比较采用float32规则容差1e-6；符号集合与路径成本精确比对。W11要在报告单列diagnostic_confirmed/conformance=false，W16单列boundary_observation。其余预期匹配是相应有限功能检查，不是ASR质量。初次失败保留，不根据输出重写期待。

B1不覆盖完整transcribe的回退/skip/seek/提示重置执行，不覆盖真实模型attention或词时间准确性；B2控制策略、C编辑距离/归一化指标、D资源/模型设计与正文后半仍待。普通文件原始输出与规范化后的字/词序列须并存。
