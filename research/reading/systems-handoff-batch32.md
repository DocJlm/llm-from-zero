# 系统应用组第32批交接

2026-09-19。新增20份：12篇独立教程、2份完整Notebook、6份配套源码/脚本。累计1010条记录、337篇完整独立文章；2747份下载SHA256核查全通过。余2005项（P1 306 / P2 1189 / P3 510）。全库与图片审查仍未完成。

- systems-batch32-self01.jsonl：Atom四篇正文。
- systems-batch32-self02.jsonl：Atom五份源码/命令。
- systems-batch32-self03.jsonl：BaiChuan四篇与28单元Notebook全部文本/HTML输出。
- systems-batch32-self04.jsonl：BlueLM四篇与25单元Notebook、Python源码。

关键差异：Atom正文8bit而配套LLM.py是FP16；正文shell注释破坏续行，配套train.sh没有该问题。续训checkpoint/check_point拼写不一致且未恢复优化器；源与正文RAG prompt不同。

BaiChuan正文3epoch/lr5e-5/目录Baichuan2，Notebook4epoch/lr1e-4/目录Baichuan6；重载又指Baichuan5/checkpoint-1100，保存记录本次只有932步，不能串成同次复现。作者输出已提示max_new_tokens2048覆盖max_length512。其推理原题来自训练样本。

BlueLM正文LoRA模块c_attn/c_proj/w1/w2，Notebook和Python实际q/k/v/o_proj、gate/up/down_proj；正文目录Qwen、Notebook BlueLM。WebDemo路径错误，streamer只在end存结果，界面不是逐字更新。三个版本均未形成独立泛化评测。

所有上游训练/API/界面代码均未执行；保存运行时间、参数打印、loss归为作者报告。Notebook widget与文中图片像素尚未审；BaiChuan配置仅在截图部分下一批补读。继续self-llm尚未读正文、Notebook及对应源码。
