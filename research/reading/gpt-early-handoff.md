# GPT2018→GPT2→GPT3五页与Lab29交接

2026-09-20，作者检查完成，待root独立审校与网站整合。没有修改docs、共享导航/配置、依赖或冻结来源，没有运行全站构建或浏览器。

## 五篇完整草稿

| 草稿相对`research/reading/gpt-early-drafts/`路径 | 最终正文路径 | ID / order |
|---|---|---|
| `models/gpt-early.md` | `docs/zh-cn/models/gpt-early.md` | model-gpt-early / 109 |
| `papers/gpt-2018.md` | `docs/zh-cn/papers/gpt-2018.md` | paper-gpt-2018 / 109 |
| `papers/gpt-2.md` | `docs/zh-cn/papers/gpt-2.md` | paper-gpt-2 / 110 |
| `papers/gpt-3.md` | `docs/zh-cn/papers/gpt-3.md` | paper-gpt-3 / 111 |
| `labs/gpt-early.md` | `docs/zh-cn/labs/gpt-early.md` | lab-gpt-early / 111 |

每篇6个有解释答案的练习，共30个。模型页从中文学习助手的判断任务比较改参数与改输入；三篇带读分别深入监督目标/任务头、统一LM任务接口/byteBPE/cache、规模/数据/评测。没有将这条历史分支写成当前全GPT家族或聊天/RLHF流程，也没有将原文疑点堆成文章。

新页只相互链接及使用实际已有主线；没有引用605/606等未发布课程。root仍可按全局排序调整order。初稿中的元数据与正文内链已用虚拟最终路径检查。

## Lab29与来源

`labs/29-gpt-early/`含主程序、19组检查、独立保存报告验证器、可选官方分词器探针、默认/可选依赖、README、SOURCES、真实分词fixture与正式报告。

默认标准库实验：5档GPT2018/2精确参数，8档GPT3 6NT，人工二维候选头的一步真实更新、辅助目标算术、候选评分排名反转、GPT2缓存mask与GPT3文档边界示意、实际分词fixture的提示预算。没有大模型训练/API/权重。

可选探针先核原始GPT2源码/词表/合并的SHA，实际执行9例编码与roundtrip；K0/1/2/4提示分别66/93/135/218 token。默认实验使用已保存完整文本和IDs，不依赖私有缓存或联网。可选复测才需要用户已有的3份小文件与regex2026.9.10。没有复制上游代码/配置文件，SOURCES给出精确URL、SHA和原许可入口。

完整来源范围见`gpt-early-sources.md`和`gpt-early-reading.jsonl`：root的2018/GPT2全篇记录作为协作来源，不伪记本代理全文；本轮直接核了相关原文页及实际源码段/完整小文件；GPT3沿用上一项真实75页完成记录。未将引用列表计被引文献全文。

## 实际验证与可复验命令

以下命令从根目录运行；本地`.venv` Python3.12.10，无修改共享环境：

```powershell
.venv/Scripts/python.exe -X utf8 labs/29-gpt-early/check_examples.py
.venv/Scripts/python.exe -X utf8 labs/29-gpt-early/verify_results.py
.venv/Scripts/python.exe -X utf8 research/reading/gpt-early-verify.py
```

19组检查通过；±1000logit仍有限、差分/解析梯度一致、真实一步头损失下降、无符号/概率clip技巧未使用、输入布尔/非整数/空候选/非有限值与mask/预算边界按函数约定检查。独立验证器不导入主程序，用Decimal和另外的公式复算，默认CLI重跑一致，旧目录拒覆盖且旧报告不变。

作者总验证还执行了4个独立正文Python块、重新编码9例并与fixture全JSON比较、解析2018原146形状与计数比对。`gpt-early-validation.json`为真实保存的检查记录。总验证器默认不写文件；需要保存新的检查记录时可用`--output 一个尚不存在的JSON路径`。

脚本统计30个答案容器，作者另按推理人工核算30题；**容器数不证明答案正确**。下一阶段需root独立技术审读、站点构建、公式/图片/移动端验收。当前没有新增数值图，由root决定是否用真实正式报告绘图。

## 冻结摘要与剩余范围

- 正式输出：`labs/29-gpt-early/outputs/formal-20260920/report.json`。
- 正式输出SHA256：`1b55044bde4a6eb4916ef0e4351761de01b944075cabca2b8240deed71a75308`。
- 全部交付文件SHA/字节数见`gpt-early-delivery-sha.json`；该清单自身不递归包含自己的SHA。
- README提供模7合成任务的完整划分/小模型/优化/多seed/基线与消融设计，但尚未实施训练，所以没有训练结果和曲线。无须为本历史专题另造难以解释的训练日志。
- 原始预训练源码、Books1/2详细身份、完整训练流、GPT3精确投影布局和集群账仍未公开齐备；不补猜测。当前任务没有扩为最新GPT模型调查。

交接后作者冻结这些路径，root接管移动及整合；若提出具体技术修正，再在明确窗口内处理。
