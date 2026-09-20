# Systems reading checkpoint 45

新增25条，Qwen-Audio两篇、Qwen2五篇/Notebook/重复源码、Qwen2.5七篇/Notebook/测速源码/README，及6张原图。累计1291记录/489独立全文，2815下载SHA全部通过；剩余1779（P1=127/P2=1149/P3=503）。记录systems-batch45-self01..03.jsonl。

本书可用的教学观察与技术界限：
- 多模态：Qwen-Audio输入音频+文字、输出文字；界面根据生成时间戳裁切原音频不等语音生成。模型的采样率/编码器/长音频处理仍需一手模型实现，不从接口猜架构。
- Attention：Qwen2与2.5 Notebook明确28层hidden3584，q投影3584、k/v512、FFN18944；可解释GQA的投影宽度与KV成本，头数需配置佐证。Qwen2.5 tokenizer有vision token不等所加载文字模型有视觉能力。
- 标签与检查点：Qwen2/2.5 pad151643与eos151645不同，教程仍监督pad作末尾；Qwen2无train输出仅checkpoint10回复。2.5完整699步603.8093秒/69行loss/TrainOutput，但save100后示例reload checkpoint10，不能认定本run最后权重成功重载；两者把PeftModel加载称合并却没有merge。
- 测速版本：Qwen2源码与1.5全字节相同；Qwen2.5完整22194字符已读，同步计时改为llm.generate，不能复用旧版_add_request在计时外的描述。仍声明输入+输出、未核hi实际token长度、不乘n、不统一EOS；9.14vs6.99约30.76%，正文34%不同。所报为作者4090D案例而非本项目实测。
- 推理模型：o1-like只是多次API+JSON提示、不改权重。四步答3与普通答2单例，162.61秒是API墙钟。图示128K且只传input+output，但实现32768并回填全部step_data；不可画作本代码精确图。正文“pretrain内置CoT”与开头RL冲突；后续直接据一手训练资料区分提示编排/后训练/测试时预算。
- 数据与评测：法律LoRA实际训练4995条、固定前5主观测试，r64alpha16缩放.25。训练loss下降/grad_norm升不证明过拟合，更不能指定统一最多2epoch。0.5/1.5/7/14B图只支持本训练数据CE不同，没任务正确率。硬件图只证机器可见4卡，不证DDP或有效batch64。

未执行上游/模型/训练/服务、未下载权重或访问外部运行平台；图片是作者证据，不是实测。剩余外部实现和图片保持缺口。下一批Qwen2-VL多模态数据/标签/LoRA与Coder。阅读范围不决定本书选题，应用界面内容不迁入课程。
