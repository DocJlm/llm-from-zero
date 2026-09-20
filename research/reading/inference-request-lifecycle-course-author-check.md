# 1301 请求生命周期候选：作者检查

2026-09-21。完整候选已完成，自查结束，交根任务审稿。本文是作者检查，不是独立审读，也不表示正式网页已验收。

## 被检查版本

- 路径：`research/reading/inference-request-lifecycle-course-candidate.md`
- 字节：41,725；560行。
- SHA256：`11be2fde72ba3f4c95c510b3647e0ecfad289de6c582cc0254a9bbedf43326e3`。
- 标题：发出一个问题以后，模型程序依次做什么。
- id：`course-inference-request-lifecycle`；order：1301；part：`第十三编 · 推理与端侧部署`。
- 预期正式路径：`/zh-cn/course/13-inference-deployment/request-lifecycle`。本轮未创建正式页或修改目录。

## 完成范围

候选共12节，围绕同一条中文学习助手消息组织消息、模板、ID/mask、分数、选择、停止和显示。已有0505负责采样算法、1002负责完整模板与训练标签；本章用真实前置链接承接，只解释推理请求中的接口连接与状态边界。

内容包括权重/tokenizer/模板/生成器角色；逻辑前缀与实际forward宽度；eval、no_grad/inference_mode、do_sample三类开关；max_new_tokens与总长度；最新EOS、stop string跨token及提示边界；ID切片；streamer缓冲与Unicode字节；7种常见现象的排查表；6题完整详解、3个深入折叠段。

普通单请求decoder-only、每次选择一枚新token是主线。没有扩展并发调度、完整KV实现、服务接口、beam/推测生成或多GPU部署。相关缓存仅为说明逻辑前缀与文本缓冲的区别。

## 本轮实际阅读与来源继承

本轮组织正文时继承已封版并被根任务接收的研究包，复查其notes/reading/handoff及必要模式结论；既有0505、1002和Lab23范围按研究台账继承，重新核对前置frontmatter与Lab23 README、报告采用字段。没有将本轮写作记作重新全文阅读上游。

- Transformers固定v4.57.6，提交`753d61104116eefc8ffc977327b441ee0c8d599f`。此前实读两篇文档全文，及所采用模板、generate、单路_sample、停止和streamer函数/类，精确行范围见既有reading。
- PyTorch固定2.8，提交`ba56102387ef21a3b04b357e5b183d48f0afefc7`。模式源码补读由torch_mode_source子代理完成；本人已接收其全文笔记，不冒称本人新全文读了对应Python/C++实现。
- RFC3629此前只读第3–4节，GPT-2慢tokenizer只读采用部分；正文不把这一例推广为所有tokenizer内部实现。
- 本轮未新增下载、原页通读或外部版本核查；不采用浮动stable的行为。

当前依赖身份核对：

| 文件 | SHA256 |
|---|---|
| inference-request-lifecycle-reading.md | `951201b8979dad2f21086f2b7ac35ce57362162b47b3e742070217100f17d94a` |
| inference-request-lifecycle-notes.md | `f1604ba2cdd6ae11cc0c5228de77117c31661e3614c39e8cdfdeca32869c9768` |
| inference-request-lifecycle-pytorch-mode.md | `460ccd6a39a7719c426fcba4064db58b297075537d446c4ae33b9f5ca9af4f65` |
| inference-request-lifecycle-sources.json | `cfd23f33ae485d2f1e50416e58aaa28cefd49b39eb7a4698c3d99b9b43323e45` |
| inference-request-lifecycle-freeze.json | `7b19cb851c168e5e86291793a40140bb980463e684706a82baa131a3abfea26d` |

这些是只读哈希核对，没有重新跑旧研究freeze中的全部32条核验，也没有改其文件。

## 实际静态检查与唯一查看执行

1. 作者完整自读候选，检查12节顺序、对象名衔接与六题答案。普通提问使用`messages`，半段助手例独立命名`prefill_messages`，避免复制顺序意外更换后续输入。
2. 5段Python代码全部以标准库AST解析通过。前4段是消息/已加载对象的接口示意，未执行任何tokenizer或模型调用。
3. 第5段标准库JSON查看片段实际执行一次：只读取既有Lab23报告并打印greedy/truncated/base摘要及greedy四步trace，正常完成。没有导入Lab模块，没有重新计算模型分数、概率、采样、频率或PPL，也没有写结果。
4. 37个数学表达式（其中5块显示公式）通过严格KaTeX解析，Markdown插件实际渲染也得到37个；未见吞掉公式。9个details完整闭合，其中6个“展开详解”。最终两处纯中文指代修改不改变这些表达式或代码。
5. 2个prerequisite的id/title/path与现有正式页逐项一致；2个related ID存在；正文3条本地课程链接均落到现有文件。没有填入尚不存在的1302–1305。frontmatter id/order/part与分配一致。
6. 代码块数量使用能处理CRLF的匹配及AST分别核对为5。未运行课程全站构建、浏览器或视觉验收。

查看的旧报告：`labs/23-language-generation/validation/default/report.json`，52,331字节，SHA256 `6203a0b2706b46f37becf980df5bfc8d2851591d5ab3e20f78a9d9c50148ee43`。本轮解析整个JSON是读取方式，实际语义核对范围仅三份摘要与greedy四步trace，不称其余全部数组已审。

| 已存部分 | 正文采用的值 |
|---|---|
| sampling.greedy | 新IDs `[1,3,4,6]`；新文本“学AI。”；eos |
| sampling.truncated | `[1,3]`；“学AI”；max_new_tokens |
| sampling.base | `[1,3,4,5,1,3,1,3,0,1,2,3]`；“学AI。你学AI学AI我学用AI”；max_new_tokens |
| greedy.trace | 4步，每步prefix、selected_id、selected_token与正文表对应 |

## 教学结论与边界自查

- 纸面模板、十符号ID例、END片段和UTF-8拆分均明示是假设，不是假称真实模型回答或实际tokenizer切分。它们与Lab23七项词表严格区分。
- EOS计入新增预算；隐藏特殊ID不负责停机。新增上限不保证答案完整；有强制EOS等额外规则时需另看配置。
- stop string判定不自动删除已返回或已显示文本；多个停止条件可同一步成立，不声称Transformers固定返回Lab23式stop_reason。
- 逻辑ID序列长度不强制等于每轮实际forward输入宽度。末位分数FP32复制不等于整个模型FP32。
- Unicode解码的显示等式明确作为不能普遍假定的关系，而非推导定理。文本块数、token数与网络字节块数不可互代。
- Lab23是给定手写条件表；其旧输出不证明真实LM理解能力、质量、吞吐或字节级解码正确性。

本轮0模型forward、0生成/采样、0tokenizer调用、0训练、0权重下载、0新数值模拟、0服务/部署/计时。未跑上游示例、Lab23机制或频率套件。后续独立章审、正式接入、全站/窄屏公式与浏览器验收交根任务；本作者记录不代替这些验收。
