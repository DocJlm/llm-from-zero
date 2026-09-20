# 第五编505/506与Lab23冻结交接

2026-09-19。本批有界制作完成，未改docs或共享配置，未运行共享catalog/build；原Datawhale余项仍保留。

## 草稿与实验

| 草稿 | 预期集成位置 | ID / order |
|---|---|---|
| `research/reading/language-generation-drafts/sampling.md` | `docs/zh-cn/course/05-text-language/sampling.md` | `course-autoregressive-sampling` / 505 |
| `research/reading/language-generation-drafts/perplexity.md` | `docs/zh-cn/course/05-text-language/perplexity.md` | `course-language-model-evaluation` / 506 |

两篇各六题details答案。505包含真实条件抽样、温度、top-k/top-p顺序与重归一化、并列边界、seed、EOS和截断。506包含有效token权重、PPL、规范分词路径与UTF-8 BPB、真实前缀计分、BOS/EOS与滑窗覆盖，以及错位后标签分母的反例。另保留一个可折叠的编码路径/文本概率深入说明。

Lab23路径为 `labs/23-language-generation/`，主程序 `language_generation.py`、检查 `check_examples.py`、README及 `validation/default/report.json`。七词符和条件表均为原创、公开给定，未训练神经模型，不调用API，不兼容Lab21字节ID。每步保留随机数、前缀、logits、处理阶段概率与所选ID。

## 实际验证

- 23项检查通过，包括20,000次实际固定seed抽样频率、手算贪心路径、CDF端点、过滤顺序、边界并列、局部RNG、EOS/长度、稳定NLL、联合概率、分词/BPB、滑窗目标枚举、错位标签计数与重复输出保护。
- 默认报告已实际运行。贪心得到“我学AI。”并以EOS结束；纯采样seed7得到“我学AI。你学AI学AI我学用AI”，达到12个新增token停止。没有伪造模型输出或训练质量结论。
- 八目标固定例子，窗口4、步长1/3的PPL分别约2.531810/2.801909；逐行显示具体上下文差异。步长4漏掉两目标，只计六项；BPB在不完整或含EOS口径下不输出。
- 两篇frontmatter、真实先修ID、内部引用、先修图、KaTeX与Vue编译通过。中文顿号已移出数学环境，消除首次检查的KaTeX警告。
- 4段本书原创Python短代码已单独执行成功；上游下载/训练示例均未执行。
- 7份来源SHA一致；报告脚本SHA与当前实现一致。完整冻结清单在 `language-generation-freeze.json`，验证结果在 `language-generation-validation.json`。

## 固定证据与审校重点

Transformers v4.57.6固定commit `753d61104116eefc8ffc977327b441ee0c8d599f`，与根代理现有环境同版，未更改环境。读了三类warper完整定义、采样循环与停止条件必要范围、PPL文字代码全文、GPT2 forward和ForCausalLMLoss相关定义。文档三GIF未看，其他源码未全读，所以7条阅读记录均明确保留partial范围，不冒称全仓库通读。

固定PPL示例一律`num_valid_tokens-batch_size`会在重叠窗口首标签已ignore时少计。进一步回查GPT2 forward委托的ForCausalLMLoss，确认尾补ignore再取labels[...,1:]；故应数最终有效标签，不能机械再减一个。正文说明固定版本及适用条件，不扩张成框架所有路径都有缺陷的判断。

## 复验命令

```text
python -X utf8 labs/23-language-generation/check_examples.py
python -X utf8 labs/23-language-generation/language_generation.py --out labs/runs/language-generation-recheck
python -X utf8 research/reading/language-generation-check-snippets.py
node research/reading/language-generation-validate.mjs
```

第二条需要新输出目录。浏览器、移动端及整站验收由根代理集成后执行；这批子任务没有做这些检查。冻结后暂停上述草稿与Lab23路径，按新分工转入第六编601/602与Lab25，未经新指示不继续改本批内容。
