# LoRA / QLoRA 原始资料研究交接

2026-09-20，作者 `/root/read_foundations`。本批仅研究与CPU机制算术；没有新建课程、Lab编号、公开页面，没有改docs/shared/旧冻结包，没有安装依赖、训练语言模型或下载权重。完成后本批路径冻结，待根代理审读。

## 已完成范围

1. 先全文读 `systems-finetuning-primary-crosscheck.md`，确认旧零散记录不是原论文已读依据。
2. 浏览官方arXiv版本历史，固定LoRA `2106.09685v2`、QLoRA `2305.14314v1`。两篇各26页，正文/附录/参考列表均真正顺序读完；参考列表不扩记其被引论文已读。
3. LoRA实际看18页原PNG覆盖全部图1–8/表1–18；QLoRA看21页原PNG覆盖全部图1–6/表1–13。52页全部PNG都已获取并有SHA，但“已获取”和“实际已查看”明确分开。
4. 微软LoRA所选7文件、QLoRA所选6文件全文读；按QLoRA requirements另查PEFT0.4.0/bnb0.40.0必要实现，10文件中7个仅读明确范围、1个短实现全文、2个许可全文。源码共23条真实范围记录，不声称全库通读。
5. 原创float64 CPU研究算术与独立解析/差分检查，实际正式输出保留。没有伪造SFT能力、NF4 CUDA速度、GPU显存或分页性能。

## 阅读交付

- `research/reading/adaptation-primary-lora.md` / `adaptation-primary-lora-reading.jsonl`：LoRA全文笔记、26条逐页记录。
- `research/reading/adaptation-primary-qlora.md` / `adaptation-primary-qlora-reading.jsonl`：QLoRA全文笔记、26条逐页记录。
- `research/reading/adaptation-primary-code.md` / `adaptation-primary-code-reading.jsonl`：四个固定仓库的精确范围、实际行为/版本差异。
- `research/reading/adaptation-primary-teaching-design.md`：后续100x的两章细纲及CPU机制/负例/资源设计，尚未分配编号。
- `research/manifests/adaptation-primary-*.json`：2篇论文+4个仓库共6个获取manifest，131个文件SHA。获取记录仍保留acquired_not_read，实际阅读由独立台账证明。
- `.references/adaptation-primary/`：只读研究快照，仍按项目约定不提交上游快照。

论文笔记首段的“代码尚待阅读”是论文完成时状态；代码后续完成情况以本交接及code笔记为准，未改写旧阅读时序。

## 复验入口与真实结果

```powershell
.venv/Scripts/python.exe -X utf8 research/adaptation-primary-probe.py
.venv/Scripts/python.exe -X utf8 research/adaptation-primary-validate.py
```

两个命令默认只stdout。可加`--output 新文件路径`独占写入，已有路径拒覆盖。验证器会对131个快照SHA和75条记录做结构/哈希检查，再从系统临时目录调用probe并比较整份JSON，然后检查覆盖保存路径被拒绝且原文件SHA不变。哈希检查不证明理解，阅读事实范围仍来自人工逐页/逐范围记录。

已保存 `adaptation-primary-probe.json`、`adaptation-primary-validation.json`。验证器最初发现LoRA原台账哈希字段名为text_sha256，已兼容；不是源文件哈希失败。末次验证器改为默认不落文件后再次完整复验通过，输出数值与保存验证结果相同。

22个X/A/B标量中央差分最大误差2.661408871063031e-10，标准库解析梯度与autograd最大差1.1102230246251565e-16；无dropout merge最大差1.6653345369377348e-16。零B初始A梯度为0而B非零，双零均不动。固定dropout给1.7109375差异；量化顺序反例.1044717492。NF4奇数3值打包`07f7`，尾部按真实长度截去；全零块独立处理。

代码SHA `b8ab966fa09985112d84447960fde86e6728de5ffd24261efa5e5c350f4e03f5`；正式probe JSON SHA `1c2ce139641dc6f51fef4e75666b36b2196d4499f2fb8a45ab25a16cef0ab9f1`。全部交付哈希另见本批freeze清单，避免手抄几十个SHA。

## 后续采用时优先注意

- LoRA低秩的是增量；W0不必低秩。adapter-only文件仍需原基座、模块位置和缩放配置。输入梯度路径不能用整段no_grad切掉。
- 论文A Gaussian、微软Linear A Kaiming/B0、Embedding A0/B normal，源码注释有交换字母。普通merge、训练dropout、4bit重合并各自有条件。
- 微软GPT2例merge_weights=False；不要把README的默认eval merge无条件套上所有实现。
- QLoRA大规模33B/65B对照并非全量微调证明。4bit保存与BF16计算/adapter梯度分开；paged32bit状态不是4bit或8bit状态。
- QLoRA表6的99.3%是两种顺序评分的相对均值，有CI且仅80个Vicuna问题。论文自己指出裁判、数据任务匹配和评测局限。
- NF4附录E的码本可作数值例；DQ原0.40.0实现用动态8bit codebook，不能换成E4M3后称原实现。
- 原QLoRA脚本打印trainable_params除2不是真实LoRA元素数；seed设置在adapter初始化之后；恢复adapter权重不是完整恢复。只采用方法原理，未来完整实践由本书自行固定并验证。
- 原论文LoRA附录G存在归一化公式问题（p24）、p20预算数字与表15不同；具体原位置/反例见笔记。课程只在采用相关结论时说明，不堆勘误。

## 未读 / 未运行边界

两个仓库未选的训练器、评测脚本、外部notebook和数据、权重/模型卡仍未读；PEFT/bnb未列行仍未读；两篇参考列表不代表其引用作品通读。没有检查完整PEFT封装序列化、全部CUDA/编译/多卡实现。未做LoRA/QLoRA真实SFT、训练质量比较、GPU/BF16实测、DQ动态量化器实现、分页性能和作者规模复现。原始来源研究任务完成，课程/正式实验的制作及网站验收待根代理后续安排。
