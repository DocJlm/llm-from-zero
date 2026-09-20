# Systems reading checkpoint 38

新增27条：10篇独立全文、1份26单元Notebook、16张实际像素审读图。累计1137条/419篇独立全文，2769下载SHA全过；队列1898（P1=209/P2=1180/P3=509）。没有完成全部研究。

记录：systems-batch38-self01..02.jsonl。范围：InternLM2剩余Web/Xtuner、InternLM3五篇+LoRA NB、Hy3部署、Kimi-K2.5论文解读、Kimi-VL技术报告解读+两篇全部本地图表。原论文/附录仍需一手通读，不把二手文章与截图记为原报告全文。

本书价值与证据疑点：
- 资源章：Kimi-VL表明确2.8B语言激活+.4B视觉，总16B；Hy3 MoE总参数/激活参数/FP8权重/FP8KV/长上下文不能互换。Hy3下载Hy3但挂载Hy3-FP8、servedname/request与端口不一致，256K未见实测闭环。
- 后训练章：K2.5解读图中的Token Efficient RL效率实验标明K2 Thinking，不能转成K2.5实验。直接Clip比值项越界梯度为零不等于整个RL目标无梯度，仍有logratio平方惩罚。预算分位数只取成功样本，空成功集fallback不在截图中。
- 多模态章：Kimi-VL阶段图写RoPE base50k→800k，正文却称频率下限；ViT图CoCa与正文SigLIP需原报告核实。语言5.2T、ViT2T+.1T、joint1.4T、cooldown.6T、long.3T不可混成一个阶段。
- 评测章：完整24项表显示Kimi-VL并非各项超过GPT4o，粗体排除灰色参考；Thinking也非整体超过72B。NIAH最后65–128K桶文本87、视频91.7，不是全长完美召回。K2早期融合时间和比例共同变化，不把整体方案消融说成单变量因果。
- 可复现章：InternLM3 LoRA NB保存双层PeftModel嵌套但代码只一次getpeft，保留静态运行顺序疑点，不推断重复参数；完整279行训练表、2796步2152.35秒均作者记录。Xtuner JSONL命名实际JSON数组、配置检查点/评估步数/导出路径须统一。
- 未公开信息：InternLM3/o1文章把树搜索/STaR等猜测写实，书中不得据此填充o1内部细节。

未执行上游/模型/安装/API/GPU。仅标准库读取、16张固定blob下载和实际view_image。Gemma3 AMD此前记录路径大小写已对齐清单，未重复计读。下一批继续Kimi部署/配套源码，随后Llama及其训练Notebook。只参考教程的教学表达和可核查LLM工程经验，不扩写无关工具/UI选题。
