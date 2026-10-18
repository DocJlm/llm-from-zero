# Lab114：原生ASR派生证据接入

2026-10-19，父7a35e309ed496e4a585e5ffd94724f4c3916e3b8。上轮Qwen适配/第7节/D设计是progress；本轮完成ASR源码适配、真实前端和同库派生证据接入，继续完整综合项目。

## 实际阅读与采用

1c9f93核干净工作区、intake-v4，完整读取evidence_v1与build_bundle_v1，确认原输入上限与现有全件/片段的身份。aa1560完整读workspace_model_v1及Lab105获取脚本采用范围，MEMORY定向无相关命中。a822c8实际读原生Whisper load_model103—164行、transcribe38—180和486—526行；7543f2读audio.py91行至末尾mel_filters/log_mel。不是本轮重新通读整个库或Lab105全设计。

Context7只用于检索入口，它返回main文档，不能替代固定版本。采用以现有31243bad24cc746f07d4c8bfdd2d974872cb1803源文件为准，turn895view0/1在线核本地路径加载/16kHz数组接口。源码及数据18件由既有17件清单加已核mel_filters资产组成；faf58c生成新的引用锁，未下载或修改上游。没有新增论文/Datawhale整篇阅读信用。

具体教学观察：alias缺文件或坏摘要会走下载分支；本入口只允许已经核对的tiny.pt本地路径，因此不走alias下载。路径分支没有alias指定alignment heads，当前明确word_timestamps=False，不把它称为相同词时间实验。原生transcribe在末尾补30秒以处理窗口，补齐不是额外录音；其返回段时间保留为模型预测，不自动获得逐字时间信用。

## 实现

289979先核新路径未用，先ASR_DERIVATION_CONTRACT后实现。whisper_adapter_v1核18件源码/资产，真实PCM16→float32→原生log-Mel；可选run校验tiny.pt后按本地路径加载、核十项维度，显式语言/精度/解码。现有.venv-asr中没有已安装whisper包，采用受限固定源码目录导入并核实际模块路径；9f541b记录现有依赖，没有安装新包。完整权重/模型load/transcribe未执行。

workspace_asr_v1在旧三张扩展表增加不可变asr_run/asr_result/asr_derivation记录。启动落盘后关闭写者，转写结束归档原答和输入，当前合法非空文字才生成派生；空结果/坏结构/错语言/异常/撤权保留。新派生的run_id、原答SHA、文字、来源及窗口必须和同库记录完全相符。asr_model/asr_control分开，读回与回执遵从当前原件权限。

packet_v4生成含ASR的lab114.packet.v2，保留普通包v1；对每个ASR记录做同库核对，独立FileBundle没有该来源权限。workspace_v3、workspace_model_v2只接新验证器；Qwen入口model_cli_v3仍用qwen_adapter_v2，新workspace_cli_v3统一读写。旧版本和既有产物不改。fd9a9d读新增packet验证段，25097f完整作者读ASRWorkspace/CLI。

## 实际有限检查

02ae90启动11199；3f778e核仍运行，不重启。764c36原句柄终止exit0，37项全部通过；7543f2完整读保存报告和前端摘要。真实1秒合成音view有16000点，独立struct整数对照与float32样本一致；输入对应原样本[8000,24000)。原生补齐前端得80×3100，waveform SHA fe3ec41f29e2e7076dcbad65504a2a3d7cb8e27223e3e35f2e60fa0df8311ce7，log-Mel SHA 0bc68dd9184761870ceeb350f25e8e1b64661a8e6acb79356d2e39e38e9fd146，NPZ实际读取/有限性通过。

其余检查使用明确asr_control作者转写；纯音没有人声，不把作者文字称识别结果。实际贯通原答→派生→包v2→逐字引用→原声音窗口→unreviewed笔记。修改文字、origin、source_selector和run_id拒绝；预测0.2—0.8秒没有替换整view引用。旧operator包仍v1，旧验证器明确拒绝v2；坏UTF8/JSON、空/错语言/坏段、失败、撤权和换版均留存。运行期间旧写者可以写其他任务，结束后重试同一操作不重复写入。

五个实际CLI子进程分别做ASR preflight、缺权重运行、同ID重试、新workspace读取、Qwen-v3读取登记派生。缺权重返回3并归档failed，重试只查回执；新Qwen真实处理这段作者派生文字得到318个输入token、零图像。没有ASR transcribe、VLM generate、权重下载、GPU、TTS或核听。

README给出准备请求、前端、显式运行、status、引用准备/保存和退出码；忽略本Lab local-data。正文仅更新一处制作状态，将ASR派生接入标为已实现，七节课程文本及前置来源保持。前次静态v5仍是对应旧完整文件身份的历史结果；本批不重跑未改变的公式，另核去除制作状态后的整文件完全相同，不把新完整SHA冒称重新渲染过。

## 直接继续

ASR适配和同库派生链已经完成，不再列待首次实现；完整权重运行保持可选设计/未执行。B原创图页和实际语音来源/核对、新素材可信导入、新Vue本地界面、统一依赖与脱离源码安装、第8节六题/交互、全章审校正式1618及网站验收仍待。D完整设计沿用上批，不再重写或把GPU可选执行分支扩张成默认成本。

旧A/packet/持久/Qwen矩阵与源不改。正式站仍244+7，候选7节74小节81公式/30显示10来源4图；无新增build/browser、代理、依赖安装、论文/Datawhale信用。11199已终止，无待poll句柄。上轮本轮progress，Goal active；全书后续范围保持，持续私有提交和推送，不公开半成品。
