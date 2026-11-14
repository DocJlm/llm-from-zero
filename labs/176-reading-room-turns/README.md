# Lab176 · 阅览室的两轮问答怎样排成输入

读者先问三号桌，助手确认了桌号；读者再问今天是否空闲。第二种场景在末尾多放一份查询桌位的调用记录和一条人工填写的返回值。两段助手记录各有一个手写的标记，CARD-OLD、CARD-NEW。它们只是便于核对的字符串。实验让两个版本的原版分词器接收相同消息，打印实际送出的字符和词元编号。它不执行查桌工具，也不让模型生成答案。

先准备 Python 环境和两个固定的分词器目录。在实验目录中执行：

~~~sh
python -m pip install "transformers==4.57.3" "tokenizers==0.22.1" "jinja2==3.1.6"
python -B prepare.py --sources ./tokenizers
python -B run.py --sources ./tokenizers --version 4.2 --stage after-tool
python -B run.py --sources ./tokenizers --version 4.2 --stage after-tool --mode direct
python -B run.py --sources ./tokenizers --version 4.1 --stage after-tool --mode low
python -B check.py --sources ./tokenizers
~~~

准备脚本按 sources.json 中的 revision 取每个版本的五个小文件，写入前逐项校验 SHA-256。重跑时会复用校验通过的文件；整个实验不需要下载模型权重。选 question 可以停在最后一个用户问题，after-tool 则保留这一轮的查询和返回。加 --keep-old 可查看保留旧标记的效果；--without-prefix 让渲染器停在已有消息之后。

先比较 4.2 的 default、direct：两者可能有相同词元数，最后几个编号却不同。low 模式把提示插到最后一个用户问题的正文末尾。再对照当前工具循环和先前已结束的对话，看看哪一轮的标记保留、助手已经给读者的桌号有没有丢。4.1 模板处理这组输入时采用另一套角色标记，未读取这几个 4.2 模式参数。运行 check.py 可以复核全部 48 组，并对照模板直接分词与渲染为文本后关闭额外特殊词再分词的结果。

单卡扩展可另选相应许可的模型权重，固定上述输入编号、生成上限、停止词和采样设置。跟踪每个生成词元，分别计算第一个输出与最后答案开头的等待时间、总生成长度和桌位答对的比例。两个版本的同名模式先核输入是否真的不同。多卡评测按问题分配，使用相同条件的种子与采样设置；按问题和设置合并记录，同时报告无答案、截断和格式不匹配的样本。若测试批量服务，再单独测预填充与解码吞吐。已执行的是 CPU 模板与分词检查。
