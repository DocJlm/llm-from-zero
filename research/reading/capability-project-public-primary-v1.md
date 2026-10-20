# Lab122公开模型前置实现：来源与实际阅读

2026-10-21。上一批CPU实验已结束，本次不重跑CPU148更新或1120次生成。685e58读到实际环境Transformers4.57.3/tokenizers0.22.1/Torch2.9.1+cpu，PEFT未安装。0ab3c9仅构造一个22720参数随机小Qwen核可导入，不是加载公开预训练权重或一次效果实验。

## 固定tokenizer与源文件

1ef42a按模型提交c1899de289a04d12100db370d81485cdf75e47ca取得tokenizer.json，11422654B/SHA aeb13307a71acd8fe81861d94ad54ab689df773318809eed3cbe794b4492dae4；与发布者LFS身份一致。加上三份既有元数据副本和四个v4.57.3源码/文档文件，共8份11709195B。清单在manifests/capability-project-public-runtime-v1.json，所有上游字节保留于.references/capability-project-public-v1并忽略，不提交。

[固定tokenizer](https://huggingface.co/Qwen/Qwen3-0.6B/blob/c1899de289a04d12100db370d81485cdf75e47ca/tokenizer.json)被程序完整解析、用于编码和词表结构校验，不标成人工全文通读。实际tokenizer大小不等于模型输出空间；预训练权重未取得，metadata的SHA仍仅是将来的核对目标。

2a3968第一次终端一行式探针因PowerShell字符串引号而在Python解析阶段失败，没有加载tokenizer；2b0213改为here-string后实际运行，确认完成对话以非思考生成前缀开头，尾部是im_end与单独换行，前缀仍含空think块。此语法失败不记成模型失败或数据结果。

## 阅读范围与采用点

9138b2实际读取[固定tokenization_utils_base.py](https://github.com/huggingface/transformers/blob/v4.57.3/src/transformers/tokenization_utils_base.py)第1651—1700行：render_jinja_template先生成文本，后续编码显式add_special_tokens=False，continue_final_message与生成前缀不能混用。由此采用两次模板编码的前缀相等检查；不按字符长度构造监督mask，也不声称本模板提供了已验证的assistant mask。

同次读取[固定chat_templating.md](https://github.com/huggingface/transformers/blob/v4.57.3/docs/source/en/chat_templating.md)第121—134行，采用控制符重复添加的边界。没有全文阅读整份模板指南。

同次读取[固定modeling_qwen3.py](https://github.com/huggingface/transformers/blob/v4.57.3/src/transformers/models/qwen3/modeling_qwen3.py)第429—503行：共享语言头声明、forward参数、logits切片和labels触发内部loss。项目在数据层已shift一次，因此外部损失不再给模型传labels。完整from_pretrained权重加载分支尚未执行；不能用随机对象构造或meta检查替代它。

Context7定版本查询返回了固定文档与部分main分支片段，main片段只作定位，没有把它冒充v4.57.3固定源码。LoRA初始化采用上一批已读的PEFT v0.17.1普通Linear默认方式作为参照，本次实现原创wrapper；不增加PEFT全文/当前运行版本验证信用。

## 依赖草案变更

旧依赖草案4.57.1/PEFT0.17.1没有被执行。本阶段选择4.57.3与原创LoRA，发生在任何公开权重效果评分之前。原始contract保持，public-contract补充说明；数据/模型提交/seed/LR/rank/模块/预算不变，软件实现条件改变。

初稿public-contract-v1用了过宽的`scientific_conditions_changed:false`，可能把软件实现变更也说成未变。55e500保留原JSON后，改为分别声明数据/模型提交/超参数不变、实现环境改变、格式不同于PEFT草案。v2真实重新准备及独立核对，八个payload字节全同，仅manifest的补充合同SHA改变；初稿、v1运行和明确修正记录runtime-decision.json都保留。后续身份绑定实际4.57.3及原创源码，不能与旧草案环境互换恢复或混为同一次实验。

## 已有证据与尚未取得的证据

75fcd6/b468e3实际执行九检查、全部1680题编码、独立字面模板重建及已有目录拒绝，退出0/0/0/1。b85831读9 tests/OK、两空stderr与全部目标统计。该独立重建不导入生产模板/标签函数，仍使用同一tokenizers后端。

九检查的两rank算式样例虽有不同microbatch目标数，但两rank总数恰好19/19。随后4f66d5新增20/16目标的定点反例，正确梯度误差5.96046448e-8，错误局部均值平均差0.0282269493，证明这个有限样例确能区分错误分母。旧检查/生产源未改，新增5次CPU构造输入backward，无optimizer.step。

完整Qwen只构造meta形状，随机小Qwen用于CPU梯度；没有预训练模型前向、真实DDP/NCCL/CUDA、完整研究训练/恢复或效果评分。没有新论文、Datawhale全文阅读或新代理审阅，不能把这阶段当完整1708或公开研究完成。
