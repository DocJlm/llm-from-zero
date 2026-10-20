# B素材：接收用户完整听核结果

2026-10-20记录。用户回复原异步听核问题：“已完整试听，与脚本一致且清楚”。原问题要求完整试听原讲解和更正、对照`speech-scripts.json`，核12题/9有回答/6有充分依据，更正6到7而12和9不变，以及漏读、错字、清晰度。这是用户实际听核反馈，不是助手自己听过。

dc59d2运行`research/record-evidence-audio-user-review-v1.py`，先核现有WAV与原生成清单字节和SHA一致，再新增`labs/114-multimodal-evidence/material-b-v1/material-review-v2.json`。绑定：

| 原件 | 字节 | SHA-256 |
| --- | --- | --- |
| speech-main.wav | 605326 | c08864a9df30e4ba67cb3f68d1075d68478d230d8e371ed866ac4c8b5242a5c7 |
| speech-correction.wav | 439726 | 23845bae89e880a85056c62240c7f4e96bc635ee8a630349ddedb8a74b4f1ad7 |
| speech-scripts.json | 597 | 3f5cb76f985b8a42f74efcb498992b626042dc7ea8177c578277297cb49a25b0 |

旧`material-review-v1.json`、生成记录、格式记录、首次结果与历史验收文件保留当时的pending语义，不回写成当时已通过。569654读回新记录中的反馈、原件和脚本身份。

`questions-reference-v2.json`将B05更新为用户核过的整段语义参考：9与12分别是已回答和全部问题的分母。B06的整段更正内容也已核：充分依据数6改7；独立的首秒短窗没有在这次问题中要求定位或对齐，仍不自动通过短窗检查。词时间保持null，不编造时间戳，不把该反馈转成ASR/VLM成绩。

两份当前README指向新状态，旧版本设计和历史结果仍可追查。完整两段听核已关闭，不再重复询问；公开前TTS产物再分发审计仍需独立完成。本批没有重新生成媒体、执行识别、加载权重或把音频加入公开站下载包。
