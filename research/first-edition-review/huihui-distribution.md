# 谁听过这两段录音，哪些交付物含有原声

2026-12-10。Lab114 的[原版和更正脚本](../../labs/114-multimodal-evidence/material-b-v1/speech-scripts.json)由本书编写。[生成记录](../../labs/114-multimodal-evidence/material-b-v1/speech-generation.json)显示使用本机 Microsoft Huihui Desktop 合成，没有使用麦克风或网络。[听核记录](../../labs/114-multimodal-evidence/material-b-v1/material-review-v2.json)中，用户已确认完整试听、与脚本一致且清楚。原版 12 题、9 题有回答、6 题有充分依据。更正只将 6 改为 7。两份原件和脚本的 SHA-256 与听核记录相同。无需重复听核同一对原件。该记录没有词级时间，也没有授予语音输出的公开分发许可。

## 分发核对的范围

[文件核对](huihui-distribution.json)绑定 `0e106cb4c`。用两个原件的 Git blob 查固定树中的散文件。对 450 条 ZIP、wheel、tar、tar.gz、tgz 路径按 Git 对象去重，得到 342 个顶层归档。检查了嵌套容器，候选成员再逐个核 SHA-256。没有发布文件或改动历史。

| 位置 | 核实结果 |
| --- | --- |
| Lab114 原件和导入结果 | 两份原件，加上三处成对的 B5/B6 导入结果，共八个散文件。 |
| [Lab184 读者页](../../docs/zh-cn/labs/audio-frame-ledger.md) | 页面使用的两个散文件与听核原件一致。声学帧实验 ZIP 含相同的两个原件，是扫描范围内唯一命中的归档路径。 |
| [语音转写读者包](../../docs/public/labs/evidence-transcripts/evidence-transcripts.zip) | 没有这两份原声。文字、摘要及已有转写仍可独立复查。 |
| 已有历史 | 用 Git 直接取出祖先提交 `a195ed581` 中两份原声，以及 `cd2fad7b5` 中的声学帧 ZIP，三份文件分别与本次快照逐字节相同。仅改当前网页不能改变这两条历史记录。 |

[运行核对脚本](huihui-distribution.py)会复查固定树与归档，要求这些归档的工作区版本与指定快照相同。报告只寻找完整字节相同的原件。重编码、截短、数据库内部媒体和其他格式不在这项检查内。历史只另查上面两处祖先，没有遍历所有历史版本。

## 已核到的许可材料

2026-12-26 补核两条容易被误用的问答。[中文社区问题](https://learn.microsoft.com/zh-cn/answers/questions/3906973/windows-huihui)中写出的语音标识与[生成记录](../../labs/114-multimodal-evidence/material-b-v1/speech-generation.json)末段同为 `TTS_MS_ZH-CN_HUIHUI_11.0`。提问场景为软件商用，回答者明确说明自己是社区用户。[另一条 Windows SAPI 问答](https://learn.microsoft.com/en-gb/answers/questions/5884453/licensing-constraints-for-commercial-ai-training-a)涉及训练数据与批量公开音频，答复建议向许可团队核实。这两处均未给出针对本书两份录音在网页、下载包和 Git 历史中公开的授权文本。保留原听核记录，不据此推定允许或禁止，不改变音频和发布状态。

- [Windows 11 预装软件条款](https://www.microsoft.com/content/dam/microsoft/usetm/documents/windows/11/oem-%28pre-installed%29/UseTerms_OEM_Windows_11_English.pdf)第 1 节说明预装软件和随附声音文件的适用范围，也提到某些功能另有条款。没有在所核段落中找到对用 Huihui 新合成的 WAV 放入公开仓库和下载包的明确说明。另在本机 Windows 通用许可文本中检索中英文语音合成名称，未命中，不能单凭关键词缺失推断禁止或允许。
- [Windows 语音合成接口说明](https://learn.microsoft.com/en-us/uwp/api/windows.media.speechsynthesis.speechsynthesizer)介绍已安装的语音及如何生成音频流。产品能力说明没有解决这两份输出的分发问题。
- [Azure 产品条款的 TTS 段](https://www.microsoft.com/licensing/terms/en-US/productoffering/MicrosoftAzureServices/MCA)对使用指定付费服务生成的预置神经语音输出有明确条款。这两份文件没有经过该服务。[Microsoft Q&A 上的相关讨论](https://learn.microsoft.com/en-us/answers/questions/326449/using-microsoft-tts-for-commercial-use)也没有提供针对 Huihui Desktop 的正式许可文本。

**公开分发依据仍待核实。** 本批维持私有备份和原件不变。若能取得覆盖网页播放、ZIP 下载和 Git 仓库公开的依据，将其和这两份原件一起归档。若改用可公开的新录音，需要重新听核，并更新时长、帧数、转写实验及证据引用，旧音频的听核结果不能移给新录音。公开原仓库时还要把旧提交里的副本纳入处理范围。本次未重写历史、联系第三方或产生语音服务费用。

## 同名 Huihui 的软件包核对

2026-12-10。按 Lab114 合成记录中的完整 token 路径回读 Windows 注册项。显示名为 `Microsoft Huihui Desktop - Chinese (Simplified)`，语音资源指向系统目录下的 `Speech_OneCore/Engines/TTS/zh-CN/M2052Huihui`。Windows 服务组件目录可见中文 TextToSpeech 清单。微软也把 Huihui 列在 Windows 简体中文语音表内。[生成记录](../../labs/114-multimodal-evidence/material-b-v1/speech-generation.json) · [Windows 语音目录](https://support.microsoft.com/en-gb/accessibility/windows/narrator/appendix-a-supported-languages-and-voices)

微软另有 Speech Platform Runtime Languages 11 的下载项 `MSSpeech_TTS_zh-CN_HuiHui.msi`。已在下载页定位配套 RTF，取回原件，SHA-256 为 `7ba59a973cf36e4ffebbcd502faeb964c2a67d4603b2715e46eb1ef5994d527d`。实际读了英语与简中段落。两者把这个补充程序的使用条件接回相应 Speech Platform Runtime 或 SDK 的许可；简中段落还写明 v10.1。仅凭 Huihui 名称和版本数字，无法把这份电话语音补充程序条款适用到本次由 Windows 桌面语音生成的两个 WAV。本次只取许可原文，没有安装语音包。两份原件的公开分发依据仍待确认。[Runtime 11 语言包目录](https://www.microsoft.com/en-us/download/details.aspx?id=27224) · [原始许可 RTF](https://download.microsoft.com/download/4/0/d/40d6347a-afa5-417d-a9bb-173d937beed4/TTS%20Supplement%20License.rtf)
