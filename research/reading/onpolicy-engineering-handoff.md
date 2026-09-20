# 1008：现代 on-policy distillation 工程研究交接

完成日期：2026-09-20。此包仅研究，供1008/Lab56作者择要使用；没有写章节或实验，没有修改旧蒸馏freeze，没有提交或部署。

入口：

- `research/reading/onpolicy-engineering-notes.md`：方法、工程、预算与证据边界。
- `research/reading/onpolicy-engineering-reading-ledger.json`：4页官方网页正文、46条博客边注、逐源码文件SHA与真实行范围。
- `research/reading/onpolicy-engineering-figure-ledger.md`：全部15原图（含封面）和4表的观察；recipe检查点表也已读。
- `research/reading/onpolicy-engineering-checks.json`：16项原创标量/AST检查全部通过，无模型/API运行。
- `research/reading/onpolicy-engineering-freeze.json`：本包产物与来源的精确身份；`research/onpolicy-engineering-freeze.py --verify` 可重新核验，不修改内容。

阅读范围：博客全文及全部图/表/边注；当前recipe全文及6行checkpoint表；官方loss overview和IS loss两页全文；cookbook固定commit `1e53aa3d1cdd6389b3290c2574641eccc0503242`，10文件全文、3文件部分共2569行。`distillation/train_off_policy.py`仅获取和定义索引，未读正文；它不是本次off_policy_reasoning调用的训练器。没有把获取等同于阅读，也没有重算前一研究包三篇论文为本轮全文。

给作者的优先事实：

1. 2025 Qwen3实验与June2026 Qwen3.5配方替换要分开。旧图不证明新模型有相同结果；公开checkpoint身份本轮未访问。博客reasoning脚注还注明实际teacher8B、比较成本按32B。
2. 教师返回的是学生已采样token的logprob；实验不使用top-k/full-vocab蒸馏。单token log-ratio可以负，KL的非负性是期望性质。
3. 默认gamma0是当前token局部反馈；不等于完整sequence KL梯度。原创两步例子当前梯度+0.0242818741、完整梯度−0.1341245987，枚举与差分一致。
4. stop-gradient系数与当前policy的IS比值要讲清。库的实际损失逐token求和，advantage=0屏蔽位置，不是自动sequence/token平均。
5. 9.036倍和29.518倍对应两个不同教师成本分母，且offline到2M的性能是外推；共同400K起点另列。50—100倍不计造出RL教师成本，并混合了更小batch/短context收益。
6. 原本QA/IF18/85，经70%文档混合36/79，蒸馏41/83，只支持这两个评测的改善，不支持所有能力无遗忘。数据/内部QA私有。

两处固定源码问题（默认配方均不受触发；不应把课程写成上游问题清单）：

- **gamma>0 mask泄漏**：[incorporate_kl_penalty L103–107](https://github.com/thinking-machines-lab/tinker-cookbook/blob/1e53aa3d1cdd6389b3290c2574641eccc0503242/tinker_cookbook/distillation/train_on_policy.py#L103) → [future sum L192–211](https://github.com/thinking-machines-lab/tinker-cookbook/blob/1e53aa3d1cdd6389b3290c2574641eccc0503242/tinker_cookbook/rl/metrics.py#L192) → [发送前删mask](https://github.com/thinking-machines-lab/tinker-cookbook/blob/1e53aa3d1cdd6389b3290c2574641eccc0503242/tinker_cookbook/rl/train.py#L270)。mask[0,1,0,1]、已mask奖励[0,−1,0,−2]、gamma.5生成[−.75,−1.5,−1,−2]，两个忽略位置变非零。若以后采用正折扣须再mask并定义观察token/拆datum的时间语义。没有修改或运行上游训练。
- **temperature未传递**：[single CLI L154](https://github.com/thinking-machines-lab/tinker-cookbook/blob/1e53aa3d1cdd6389b3290c2574641eccc0503242/tinker_cookbook/recipes/distillation/on_policy_distillation.py#L154) 和 [multi-teacher L165](https://github.com/thinking-machines-lab/tinker-cookbook/blob/1e53aa3d1cdd6389b3290c2574641eccc0503242/tinker_cookbook/recipes/distillation/on_policy_multi_teacher.py#L165)构造Config时漏掉已声明temperature，底层仍1.0；Harbor入口正确传递。不要给新手一条修改了却不起作用的命令。

原始来源保存在 `.references/onpolicy-engineering/`，不提交；研究manifest/台账可由root按其备份流程提交。HTML与图获取首次失败/重试、预览字体回退和旧loss链接404均已在研究中保留说明，不掩饰为一次完美获取。

未做：Tinker/API、费用、模型或tokenizer下载、训练/推理、沙盒、显存/吞吐/质量复现。未全文读整个cookbook/Harbor后端；SDFT只保留下一步入口，不扩展成额外论文任务。
