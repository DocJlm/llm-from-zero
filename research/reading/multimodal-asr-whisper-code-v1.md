# 1609：Whisper固定源码阅读与无权重规则实验

2026-10-16。采用v20250625提交31243bad24cc746f07d4c8bfdd2d974872cb1803，不称当前主分支。17份源/数据身份保存在同名manifest；11份新增完整文本共3398行。旧LICENSE、audio.py、model.py全文阅读复用，三数据资产只结构解析/限定选条目阅读，不把它们计为逐项通读。完整逐文件观察与工具证据见同名JSONL，共17条。

## 实际阅读范围

| 新完整文件 | 行 | 实际输出块 |
|---|---:|---|
| tokenizer.py | 1—395 | bd1730、bbe7c9 |
| decoding.py | 1—826 | fcf108、c354fb、25a446、3269c9 |
| transcribe.py | 1—623 | 97d4b1、db708c、8f0504 |
| timing.py | 1—388 | 999977、f9fe5b |
| utils.py | 1—318 | 888c08、23da1c |
| 包__init__.py | 1—161 | e2894d |
| version.py | 1 | e2894d |
| normalizers/__init__.py | 1—2 | e2894d |
| normalizers/basic.py | 1—80 | e2894d |
| normalizers/english.py | 1—550 | b283e4、a36f1e、45f412 |
| pyproject.toml | 1—54 | e2894d |

english.json解析1739个唯一字符串对，只人工查看colour/colours/centre/theatre/normalise五项。两份BPE表分别解析50257/50256个唯一rank；multilingual末项原文为`=`，rank50256，对应空bytes。首次strict Base64检查ebccb7拒绝，9b64db定位，7066db按原loader兼容的非strict解码完成，未改上游资产。解析成功不是词表所有条目的人工阅读。

c3a294核旧三文件身份；model.py62—253另作定点复读22e098/69e4db。Whisper正式论文旧27页全文记录复用；本轮物理第4页完整文字a3641b重读训练监督说明，前一次输出截断不计完成。未增加Datawhale唯一全文数，前章与CTC的去重映射不变。

## 从读源到实验的边界

B1执行前规格WHISPER_RULES_SPEC_V1在c3a294已冻结。manifest的`execution_state=not_yet_run_rule_probe`是这一执行前快照，实验报告绑定其SHA；不追改它来假装当时已经运行。后续状态由本记录及新acceptance承接。

新建忽略的.venv-asr，读取既有.venv-dense的Torch/NumPy，只新增tiktoken0.12.0、numba0.62.1、llvmlite0.45.1、more-itertools10.8.0，旧环境未升级。安装deaf58→session17746→45949e终态exit0；四wheel的官方URL/SHA和实际依赖版本保存于multimodal-asr-runtime-v1.json。第三方依赖没有逐库全文阅读。实际Python3.13.7、NumPy2.3.5、Torch2.9.1+cpu、regex2026.9.29；CPU两库线程均1。

原包从忽略缓存导入，全部17文件先核身份；不改源、不构造Whisper、不调用load_model。B1仅真实tokenizer、过滤器、候选选择/排序、Numba CPU DTW、中值滤波、normalizer、标点合并，以及原初始序列组装函数在明确作者状态上的调用。没有伪造声学网络，也没有完整decode/transcribe/find_alignment执行。

e6b477脚本AST检查后，一次B1执行session50736→48cab4 exit0。012946/bf38d5完整读16项report，无warning。16项预期匹配应拆成**14项功能检查、1项缺陷诊断确认、1项边界行为观察**，不能写成“Whisper16项功能全部正常”。

## 已执行结果如何进入教学

W01—W03把语言/任务/时间符号与文字token分开。中文99语言配置的开始/中文/转写为50258/50260/50359，timestamp_begin50364；100语言配置改变编号。真实“看看”一token，“页”两token。普通decode会删除时间戳，而decode_with_timestamps保留；一串文字不是完整解码证据。

W04—W07说明输出规则是算法的一部分。SuppressBlank首次屏蔽空格220/EOT50257，不是CTCblank。初始时间戳上限、配对/递增条件、下一段可共用上一结束值分别核对。作者两文字质量.30/.28、两合法时间戳.22/.20时，时间戳总.42小于文字总.58，却大于最大的单一文字.30，原规则仍屏蔽全部非时间戳候选。不要解释成“时间戳超过50%”。

W08/W09核温度2采样分布与累计未缩温度log分数不同；finalize追加EOT不加分。长1/4、累计log分-1/-2两候选在默认按长度排序与length_penalty=0/1时选择不同。没有跑神经解码器或完整beam，空候选排序也未执行。

W10在作者3×3对角矩阵上原CPU DTW与独立最短路都成本0。**W11**用预先规定的2×2矩阵`[[0,0],[1,0]]`，原Numba CPU路径(0,0)→(1,0)→(1,1)成本1，独立最短路对角路径成本0。源码严格平局比较使两个并列最优前驱未被选中，诊断conformance=false。只确认这一固定版本、CPU路径、构造输入的反例；GPU内核未读未跑，不估算真实语音受影响比例，不偷偷修正上游再报告通过。

W12/W14说明平滑边界和标点后处理：反射中值[0,9,0,9,0]变[9,0,9,0,9]；宿主read合并为“ (read.”后，token合并但原start/end/probability保留。这些是作者数组/WordTiming，不是真实词边界。

W13八例原normalizer结果保存，包含前后空格、去重音、数字/货币等价和John's book→john is book。它说明比较政策可改变文字乃至语义，不是已完成CER/WER评测。

W15/W16在SimpleNamespace作者状态上调用原_get_initial_tokens，无模型：容量20/采样6时保留prompt末9、prefix末4，总17；采样10使计算上限0，而`[-0:]`保留全7，总20。后者仅边界观察，不推断作者意图，不把它当上下文预算保证。

## 读过但尚未执行的采用路径

transcribe的温度回退、skip阈值、seek/末段处理、历史截取/重置，需要另立B2控制流规格与证据；不能用B1结果覆盖它们。直接ApplyTimestampRules上限0已执行，但高层构造器的真值判断对参数0如何处理未执行。无时间戳提示不等于全词表时间戳屏蔽。

find_alignment的真实attention、token轴标准化、DTW后词边界和启发式只完成源码追踪；本轮不输出真实词时间准确率。语言检测、完整beam缓存、原训练collator、GPU/Triton、输出writer及所有依赖源码均不在本轮运行范围。研究采用限于本章，不扩展成上游全部产品/功能审计。

## 配套CTC解码新增实验

CTC_DECODING_SPEC_V1先于实现80532e冻结；2722a8一次执行6/6，d11fbc读完整报告与关键trace。原创逐帧前缀合并分别保留blank/nonblank结尾质量，合并后剪枝、不重新归一化；保留log域排序，指数化只展示质量。它不是原论文图2最佳优先展开程序的复刻。

D01旧27路径/9标签总质量1，最大差5.55e-17；D02两步.6/.4，完整/beam2选看.64而逐帧/beam1选空.36；D03新表逐帧看书.32、beam1看.48、完整看.515，缺失.035来自被剪掉历史。D04重复标签最短长度、D05整数元组并列顺序、D06宽度/保留数量边界均有保存结果。旧A1十二项未重跑，旧输入及源SHA读取复用。

fetch_whisper_sources.py在38d34d运行现有缓存校验路径，17文件全部一致、无下载。缺文件网络下载分支尚未执行，不能把本次称为重新从网络完整取源。研究候选现到第6节；第7—9、六解答、整章审校与网站验收仍待。
