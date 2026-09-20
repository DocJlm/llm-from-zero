# Systems reading checkpoint 43

新增21条：OpenELM两篇/Notebook/README；早期Qwen八篇正文（01–07、09）与LoRA/CPU两Notebook、两微调脚本、环境、RAG三源码及导航。累计1246条/466独立全文，2804下载SHA通过，剩余1813（P1=156/P2=1153/P3=504）。记录systems-batch43-self01.jsonl；两份RAG源码重复映射systems-qwen-rag-code-map.json。

对本书的价值：
- 小模型实验：OpenELM的模型与Llama2分词器分开下载；LoRA数据取en_*字段，虽数据集名含Chinese，本实验实际是英文。正文漏注入PEFT/数据步骤，Notebook补齐，但trainer.train没有任何保存输出，不声称已完成训练。
- 训练与精度：Qwen LoRA Notebook25cells、69行loss、TrainOutput全部读。作者保存699步/632.6556秒/epoch2.99、17,891,328个LoRA参数；源码torch.half但模型自动转BF16且dtype输出可见，说明配置意图和实际状态须分开。
- 模板：训练ChatML而“经典推理”改Assistant:；CPU直接generate用human/bot亦不同。角色回答又有system角色提示，不能把效果全归给微调。
- 资源：Qwen fullFT的stage2+offload_param不等权重已卸载；fp16auto与Trainer没传fp16要核；4×24G不是脱离长度/CPU内存的保证。CPU16GB准备与2G运行说法没有内存实测，Notebook只保存界面探活。逐字sleep动画不是真模型流式生成。
- RAG：从字符分块到向量/召回/prompt展开的顺序可用作教学观察。500字符不是500token；展示history不等模型接收history；返回source_documents后仅显示result，不等已经给用户可靠引用。本书按自有学习助手数据设计检索与引用实验，不照搬工具教程选题。

未运行上游、模型、训练、API/服务或安装；外部框架/模型代码与正文图片仍有缺口。下一批Qwen低精度LoRA两Notebook/脚本及Qwen1.5等。
