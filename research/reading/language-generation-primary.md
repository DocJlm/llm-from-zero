# 第五编505/506一手资料阅读与设计记录

2026-09-19。已完整接读现有 `embedding.md` 与 `next-token-objective.md`，包含公式、教学代码、边界与全部练习。Lab23采用独立的完整词符小表，避免未经本轮实现的字节级增量解码；不读取/更改Lab21权重，也不下载模型。

## 固定来源与实际范围

Transformers固定版本v4.57.6，与现有环境版本一致；tag由`git ls-remote`核对，解引用commit为 `753d61104116eefc8ffc977327b441ee0c8d599f`。初查网页曾读v4.57.1 PPL文章，最终内容与代码证据采用v4.57.6固定源。没有安装或切换环境，没有执行上游源码。

完整SHA与缓存路径保存在 `research/manifests/language-generation-primary.json`。下载状态不等于已读，实际范围如下：

| 源文件 | 实际阅读 | 未读范围 |
|---|---|---|
| `docs/source/en/perplexity.md` | 全部文字、公式和代码、注释；8,587字节 | 三个远程GIF仅见alt与入口，未看完整动画；外链文章/Colab未读 |
| `generation/logits_process.py` | TemperatureLogitsWarper、TopPLogitsWarper、TopKLogitsWarper三类全文及示例 | 其他processor未系统通读；相邻片段不冒记整文件 |
| `generation/utils.py` | 1208—1367行片段中采样warper顺序、停止条件构造；完整`_sample`方法，包括前处理、softmax/argmax、追加token与停止 | `_get_logits_processor`前半、其他生成策略和缓存辅助函数未读 |
| `generation/stopping_criteria.py` | MaxLengthCriteria、EosTokenCriteria类完整 | 字符串停止/其他criterion未系统通读 |
| Python3.12 `random`文档快照 | 总览、seed/getstate/setstate、random/choice/choices与再现性说明；依据网页可见正文及缓存 | 其他分布生成器不作为本章技术证据，未追底层C实现 |
| `loss/loss_utils.py` | fixed_cross_entropy与ForCausalLMLoss完整定义（28—68行） | 其他任务损失未读 |
| `models/gpt2/modeling_gpt2.py` | GPT2LMHeadModel.forward完整方法、标签文档、self.loss_function调用与返回 | GPT2结构其他模块未在本批通读 |

仅把相应范围作为已读证据，不称整个Transformers仓库或完整随机数模块通读。

## 具体发现

1. Temperature类把logits除以正温度，源码拒绝0；文档的零温度说法是极限直觉，实际贪心需走`do_sample=False`。并列最高分时趋近零温度可仍有并列分布，不等于所有实现都选同一个候选。
2. `_get_logits_processor`在采样分支依次添加temperature、top-k、top-p，后面还可有其他processor；`_sample`再softmax并multinomial。这里讲清这一固定顺序，不把它写成所有框架不可改变的自然规律。
3. TopK源码按第k高logit阈值删更低值，因此边界并列可保留多于k项。课堂实现采用同样阈值规则并记录ID顺序；TopP采用按概率排序累加保留，保留越过阈值的那一项。浮点边界与并列规则单独说明，不承诺跨后端逐字相同输出。
4. TopP源码从低到高排序，删除累计概率小于等于1-p的尾部；课堂从高到低取最小前缀，更直接解释保留概率质量。始终至少保留一个候选，p=1为禁用过滤。
5. `_sample`每步读取当前最后位置logits，处理后选一个token，接回input_ids，再检查停止。EOS在已生成编号中，解码显示可隐藏；max_length包含提示，实验则显式使用max_new_tokens计新增位置，停止原因分别记录。
6. Python同seed重现的是同算法和调用顺序下的伪随机流；choices与逐次choice即使同seed也可能不同。局部Random实例避免全局随机调用扰动，固定seed不改变理论分布为单点，也不保证跨后端/版本/并发逐字重现。
7. PPL是有效token平均NLL的指数；分词直接影响token单位与分母。BPB由自然对数NLL转成bits后除统一UTF-8字节数，是本书单位推导；需要同文本、规范化、边界、计分覆盖与上下文条件，不能靠换分母消除所有协议差异。
8. 官方PPL文章建议滑窗保留上下文，并用mask排除重叠位置。其v4.57.6示例将`num_valid_tokens`一律减batch_size：当窗口首标签已是-100时，该标签原本已不在valid计数，再减会少计。反例`[-100,-100,2,3]`，错位后的`[-100,2,3]`有效数是2，源例算成1。Lab23据实际`labels[1:]`逐项计数，不照抄此分母，也不运行或修改上游。
9. 官方文档的GPT-2 PPL数字来自其示例；本书不将其变成本次实测，也不外推小采样器能力。文档正文中“更多上下文通常改善”带经验条件，不是任意模型必然成立的定理。
10. 补核同commit的GPT2LMHeadModel.forward，传labels给self.loss_function；ForCausalLMLoss先在尾部补ignore_index，再取labels[...,1:]，默认fixed_cross_entropy按有效类别标签取mean。这与直接数原labels[...,1:]有效数一致，尾部新补的ignore不增加计数；因此第8项不是仅凭概念猜测，而有固定源码支持。源码未执行，数值反例由原创标准库脚本验证。

## 课程衔接

505沿504的教师强制/生成区别，从四项概率的小数开始，连到逐步条件采样、过滤顺序、随机性、EOS和长度限制。用手写条件概率表展示真实随机抽样轨迹，公开每一步原分布和解码分布；不称它是已训练语言模型。

506沿504的mask与有效目标计数，推导几何平均意义的PPL、跨批累计、统一文本字节口径、首token/BOS/EOS边界，以及窗口内可用上下文。滑窗planner将目标位置只计一次，同时列出不重叠切块遗漏的首位置，避免拿不同覆盖集的PPL直接比较。
