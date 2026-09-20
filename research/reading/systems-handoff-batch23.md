# 第23批：Qwen3/3.5、Phi4微调与部署

2026-09-19。20份完整静态阅读记录保存 systems-batch23-self01–09.jsonl：15篇独立正文、5份完整Notebook文本/代码/文本HTML输出。累计830条记录、283篇完整独立正文；2734下载文件SHA通过。未执行上游程序，Notebook旧输出不当作本次结果，图片/widget未审阅。

Qwen3.5 LoRA、Qwen3模板/部署/评测/8B与MoE LoRA/医学SFT/GRPO/AMD服务，Phi4四类部署微调、NER均已全文阅读。逐篇细节见JSONL。

- Qwen3-30B-A3B文字说仅四项注意力，而代码七项还命中全部专家MLP。上游打印421920768可由48×8×[2×6144+2×2560+128×3×2816]解释；激活3B不等于仅储存3B权重。
- Qwen3 GRPO网页有Python续行后注释语法问题、没有trainer.train调用，Notebook补足。网页四奖励，Notebook仅三奖励，exact格式奖励已注释。数字解析/零答案除法/近似容忍改变奖励定义，基线提示和生成预算不一致，不能归因GRPO。
- GRPO Notebook所谓LoRA更新检查把零值比例与元素总数比较；numel>1时即便全零也通过。Notebook说推理已merge却未见merge调用；实际Unsloth版本行为待核验，非已复现失败。
- 医学SFT只看loss及少数输出，不能据此宣称临床可靠或一epoch覆盖2000条；保留任务方法，不沿用未经核验医学结论。
- AMD线程服务无取消/队列边界，generate子线程异常不被外层try捕获，streamer缺timeout可能等待；这是静态路径疑点。
- Phi4网页与Notebook模板和LoRA目标不一致。Notebook7372800参数吻合40×8×[(5120+5120)+(5120+7680)]，实际注入o_proj/qkv_proj。保存进度358/2796仅epoch0.38，不能写训练完整完成。
- Phi4 NER正文5000条，代码2000取90%=1800；目标JSON串连、未转义、缺system角色/错im_sep、无NER指标，都应在原创实验中修正。正文链接Notebook错指角色微调，下一批读独立NER源码。

继续第24批NER配套源码、Phi4 GRPO及Notebook、其余self-llm主线。所有硬件资源数字仅保留上游条件声明；未经独立验证不得升级为硬件保证。
