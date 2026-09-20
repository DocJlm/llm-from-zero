# Systems reading checkpoint 41

新增20条：10篇独立全文、1份完整Notebook文字/代码、6份配套源码、1份源码重复映射及2幅教学图。累计1198条记录/448篇独立全文；2786份下载SHA核验通过；剩余队列1849（P1=177/P2=1166/P3=506），相关语料尚未全部通读。

记录：systems-batch41-self01..02.jsonl；systems-minicpmo-audio-text.txt / systems-minicpmo-audio-assets.json；systems-minicpmo-train-code-map.json。范围：MiniCPM-o四篇正文、语音Notebook与七份配套源码，MiniMax-M2.7及M2.5各三篇。

对本书的具体价值：
- 多模态输入与对话状态：MiniCPM-o Web示例显示历史但每次仅把当前用户输入给模型；API普通分支忽略prompt，只用history。视频按约1 fps抽取并最多64帧，不能把模型支持视频等同于每一帧均被看见。
- 训练与评测证据：996条训练/4条留出，max_steps=1000、batch=1并非正文声称2轮。modules_to_save构造后没有传入LoRA配置；数据集将预测标签预先移位，Trainer不再移位是相互配套的设计。坏样本无限递归随机替代会改变实际采样分布。
- OCR例子证据不一致：998号测试输入与结果图是Yang–Mills拉氏量，正文“微调后回答”却是另一条迹公式，不能作为该例OCR成功证据。已逐像素查看两幅图；结果图右侧原始LaTeX字段被裁切，但公式渲染区域可读。
- 语音Notebook的17个单元已读完文字、代码与HTML结构，6段嵌入WAV仅记录格式、时长及SHA，未试听；保存音频时长不能当推理耗时。正文和NB鸟鸣例子的文字输出不同，作为两个保存版本记录。
- 部署资源：MiniMax教程把单请求196K与并发总KV容量区分开，此组织方式值得学习。220GB权重、每百万KV token 240GB与96G×4/144G×8均是作者给定条件下的说法，缺少量化与KV精度等配置，不作通用硬件保证。
- 生成接口：M2.7 Transformers示例裁去输入后解码，M2.5版本解码包含完整输入。工具天气例只返回字符串且未回送模型，不能据此宣称完成真实工具循环或评测Agent能力。

本批只做静态全文、代码和两图阅读。未执行上游脚本、模型、安装、服务、API或GPU。MiniCPM原始语音未试听；原框架版本与外部官方文档未固定阅读。下一批继续MiniMax-M2/M3与剩余模型教程；阅读范围不等于本书选题范围。
