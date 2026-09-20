# 第25批：PDF及原图证据补齐

累计1538唯一记录路径：893 full_text_read、375 duplicate、269 non_tutorial、1 partial。此批新增7路径（DIY英文4/5章、规模作业PDF、数据作业中英PDF、MoE讲义及重复副本），并将5篇PPL图像型文档由partial补齐为full_text_read。译文和同一讲义副本不算独立新教程。

台账language-batch25a至25e.jsonl。DIY固定提交仍为3afe8d3883167c1417d796f50c24e1f039f34a01。11份PDF已按Git blob验证下载；下载/提取本身不代表阅读。

已完成范围：英文第4/5章约15.8万字符全部正文及代码；规模作业7页文本+全部视觉；数据作业英文17页与译文17页文本+全部视觉；MoE讲义47页全部视觉+提取文字；5篇PPL文档的9张远程图片通过浏览器查看，未下载远程媒体。47页讲义两个目录下SHA256相同，已去重。PDF读到图片/公式/脚注，图内论文与WandB外链未打开。

新发现：数据作业中文PDF把import、API、adapter、Slurm参数等翻成中文，max_workers=num_cpus变成1；源文档也有2018描述与2025URL矛盾。MoE讲义p19/p43混淆选中sigmoid分数归一化与softmax；p43把V3误写V2、258专家与p23的256矛盾；p27+=噪声代码与乘性文字不符；p40 Qwen/Gemma分数行与p9对调；MLA缓存文字漏掉图中的RoPE键。PPL图中无RMSNorm仅23步，不能据此断言一定无法训练；postNorm验证图疑似与original相同但未做像素哈希。

剩余清单19路径：DIY 12份英文正文、6份PDF；base PDF为partial（12+6+1），以language-remaining-queue.json实际条目为准。另所有仓库图表资产与正文引用外链仍需范围核查，algo文字清单完成不等于所有媒体/外链完成。

仅阅读和渲染，没有运行上游教学代码、训练模型、调用受限作业API、下载375GB语料、产生云费用或编辑网站。
