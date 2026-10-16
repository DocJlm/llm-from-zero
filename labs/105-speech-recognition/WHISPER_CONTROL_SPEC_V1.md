# Lab105 B2：长录音控制流执行前规格

2026-10-16。固定原Whisper提交31243bad24cc746f07d4c8bfdd2d974872cb1803，源码身份复用multimodal-asr-whisper-code-v1。512316/e90412复读transcribe.py120—514及签名/DecodingOptions/DecodingResult；此前全文状态不新增计数。

## 执行对象与替身

调用未修改的原`transcribe`函数，限定`word_timestamps=False`、显式language=zh、task=transcribe、fp16=False。真实执行原循环、fallback/skip、窗口切片与pad_or_trim、原tokenizer、段落组装和提示政策。**声学前端与神经解码均以作者替身提供**：前端返回80行、content_frames+3000列的作者计数矩阵，只有首行有效帧依次为1..content_frames，其余为0；它不是log-Mel实测或波形。窗口的首个计数与非零计数用于独立辨认起点和有效帧数。

`ScriptedDecodeSource`只提供原函数所需的device/dims/is_multilingual/num_languages元数据和逐条返回作者候选的decode回调，不继承或构造神经网络。n_audio_ctx1500/n_mels80/n_text_ctx448（除专门预算例）。每条候选的文字/时间戳编号、avg_logprob/no_speech_prob/compression_ratio均由作者预先给出；temperature取本次真实传入的选项。元数据容量是合同材料，不是加载的检查点配置证明。

回调逐次记录窗口起点、未补齐长度、最终形状、temperature/beam_size/patience/best_of/prompt和原返回候选。未安排的额外调用立即报错，不能无限循环或自动补候选。禁止调用load_model/Whisper构造器/神经decoder/真实log_mel_spectrogram/detect_language/add_word_timestamps；这些入口设拒绝哨兵。保存原始候选与原函数最后输出，不能用最终输出倒改预期。

这里的“转写结果”仅指原函数返回对象；内容全为脚本材料，不是声音识别结果。没有模型质量/耗时/吞吐/成本结论。B1、A1/A2不重跑，旧源码和结果不改。

## 作者规则与15项预期

除另述，阈值为compression2.4、logprob-1、no_speech.6；好候选为compression1/logprob-.3/no_speech.1；无时间戳候选结束后窗口按实际segment_size推进。时间戳下标乘.02秒；100Mel帧=1秒。普通文字用真实中文99语言tokenizer编码。

| ID | 作者输入与事先预期 |
|---|---|
| L01 回退及参数清理 | 1000帧，温度0/.2/.4，beam5/patience1/best_of3；三个候选甲(comp3)、乙(logp-2)、丙(好)。同一frame0调用3次，最后输出丙；T0删除best_of，T>0删除beam/patience而保留best_of3 |
| L02 全部重试仍差 | 1000帧，温度0/.2，甲/乙均comp3，其他好。2次后仍返回乙及comp3；不抛质量错误、不声称阈值已经通过 |
| L03 无语音低分 | 1000帧，候选看为comp3/logp-1.1/no_speech.9，温度0/.2。第一候选取消fallback且被skip，1调用/0段/空文本 |
| L04 四个等号边界 | 四次独立运行：a logp=-1/ns=.9不fallback但skip；b logp=-.999/ns=.9不skip；c logp=-1.1/ns=.6仍fallback，第二好候选ns=.6保留；d comp=2.4不fallback。调用数1/1/2/1，输出空/看/看/看 |
| L05 三种None | a logprob阈值None，两个comp3/ns.9候选仍重试两次后skip；b三个阈值均None，即使comp3/logp-2/ns.9也1次保留看；c no_speech阈值None，两个logp-2/ns.9候选重试两次后仍保留最后看 |
| L06 窗口与尾部 | 6500帧，三个无时间戳好候选看/书/页。调用起点0/3000/6000，有效3000/3000/500，形状均80×3000；段0..30/30..60/60..65秒，第二/三prompt为前面已接受编号，最终看书页 |
| L07 段末不等于seek | 6500帧，首候选[ts0,看,ts500]，后两为书/页。首段结束10秒，但下一调用frame3000，不是1000；保存尝试窗口覆盖与输出段区间的区别 |
| L08 未完成尾段 | 4000帧，首候选[ts0,看,ts500,ts500,书]。只交付看0..10秒，未完成的书尾部暂不计入；下一调用frame1000，好候选书覆盖10..40秒。第二prompt只含已接受的[ts0,看,ts500]；最终看书 |
| L09 两段均结束 | 4000帧，首候选[ts0,看,ts500,ts500,书,ts1000]，随后页。先两段0..10/10..20秒，下一调用frame3000而非2000；最后页30..40秒，最终看书页 |
| L10 历史重置 | 4000帧、initial_prompt=上下文，两个好候选看/书。三个条件：previous=True/T=.5时第二prompt含初始提示+看；previous=True/T=.6时第二prompt空；previous=False/T=0时第二prompt空。最终文本都不包含初始提示 |
| L11 初始提示携带与预算 | 4000帧、n_text_ctx20、initial_prompt=a；首候选为真实encode(' a')重复12次，第二为书。断言该文字单元在固定词表长1。carry_initial_prompt=True：previous=True时第二prompt=初始1项+最近8项；previous=False时第二prompt只保留初始1项。最终文本不混入初始提示 |
| L12 选择clip | 6500帧，两次条件：'5,12,40,45'得到frame500/4000、有效700/500、段5..12/40..45；'5,12,40'末端补内容结尾，第二有效2500/段40..65。未选区间不算处理成功，跨clip历史按原政策保留 |
| L13 空候选 | 1000帧，好指标但tokens=[]。原函数保留1个0..10秒段记录，text/tokens/words清空，最终文本空；与L03的0段skip不同 |
| L14 瞬时段清理 | 作者故意给[ts0,看,ts0,ts0,书,ts500]，第一个0..0段清空但段记录保留，第二0..10秒为书；最终书。该输入违反常规时间戳严格前进规则，只检查后处理分支，不声称原正常decoder会产生它 |
| L15 skip绕过高温重置 | 6500帧，温度0/.6；frame0好候选看；frame3000首候选comp3/logp-.3/ns.1触发重试，第二T.6候选comp3/logp-2/ns.9取消fallback并skip；frame6000好候选书。4调用，最后prompt仍为之前已接受的看；最终看书，段0..30/60..65，跳过的高温候选未进入历史也未执行后面reset |

浮点时间与分数按1e-6容差，其余编号/调用数/窗口起点/有效帧/字符串精确核对。条件共24个独立函数调用场景（L04四个、L05三个、L10三个、L11两个、L12两个，其余各一个），每个场景可能含多次decode回调。完整输入、每次回调与输出、检查结论分文件保存；报告区分15检查、24场景和decode调用次数。

不覆盖真实语言检测、beam/cache、声学特征、attention/DTW词时间、hallucination_silence分支、真实错误恢复、真实吞吐或全部任意参数。控制流结论仅对应固定源码与本组作者材料。
