# 1009 现代合并工程研究交接

完成日期：2026-09-20。仅研究交接，未写正式课程或实验，未提交/部署。

## 已完成范围

- 官方 arcee-ai/mergekit 固定 `9eeb539892c6753b032ea164e818b44a8c7a401b`，2026-09-12 提交，pyproject 版本字段0.1.5。
- 仓库30个文件全文、2个文件部分，共6649行（含Markdown/配置）；PEFT v0.21.0三个页面按明确章节阅读。没有声称整个库或全部PEFT文档已读。
- 38份源身份实际复核：32份仓库文件、3份官方HTML及3份提取TXT。`.references/` 不提交，manifest保留URL/commit/字节哈希。
- 11个标准库独立机制算例实际通过；额外用AST核registry四种方法默认值，只把AST当静态常量检查。
- 未安装/导入上游、下载模型权重、调用任何API、训练、模型合并、推理、评测、量化转换或付费。

## 采用时最需要保留的区别

1. 当前 DARE 的 rescale=true 对每个张量按随机保留后的 L1 比值恢复尺度，不是论文的1/保留概率。完整4-mask枚举 delta=[1,3]、keep=.5 得期望[1.25,1.75]，不能套逐坐标无偏解释。原论文及作者代码由root另核，本批不替代它。
2. 当前 ties 默认 normalize=true/rescale=false；dare_ties 和 dare_linear 则 normalize=false/rescale=true。density默认1，TIES先加权再选符号，恰好零和选正号；top-k按单张量取floor，tiny tensor可能k=0直接assert。
3. 架构/尺寸合同不验证共同训练祖先或隐藏坐标语义；tokenizer union也不融合全部分词流水线。顶层没提供tokenizer配置时，不会自动走union。
4. force是合并前替换行，不保证所有合并法的最终行等于来源；normalize=false线性weight=[1,1]会将两份相同行加倍。扩词表影响输出归一化，模板复制不等于能力训练。
5. `base+adapter`先物化单个LoRA再参加普通模型合并；不要与PEFT多adapter算法混同，也不能把分别平均A/B当作平均BA。extract_lora是SVD近似当前权重差，部分矩阵仍全量保存，base revision需额外记录。
6. 浮点合并后再量化是清楚的建议流程；某些backend可支持不同路径，但本批未验证任何API兼容性。LoRA cache键不包含dtype，改精度应隔离缓存并核实际输出身份。
7. out_shard_size默认“5B”实际计字节，帮助文字称参数数目不准确。分片大小不是峰值内存约束，单大tensor不在writer中拆半；任务差堆叠仍有资源代价。
8. evolve当前标记弃用；benchmark名称黑名单不等于样本隔离。选超参数/候选应使用验证数据，测试数据留在选择之后，计入全部搜索成本。文件写出成功不等于实际模型可加载、可部署或有质量收益。

以上源码调用路径、固定链接、条件及正文建议见 notes。未扩大到其他merge方法内核、其他产品审计、PEFT内核或TIES/DARE论文重复通读。

## 文件

- `research/reading/mergekit-engineering-notes.md`：1009可采用的完整工程笔记、公式与限制。
- `research/reading/mergekit-engineering-reading-ledger.{md,json}`：逐文件实际阅读范围、具体观察、SHA和固定源码URL。
- `research/manifests/mergekit-engineering-{source,supplement}.json`：获取身份，保留获取时acquired_not_read状态。
- `research/mergekit-engineering-checks.py`、`research/reading/mergekit-engineering-checks.json`：实际11例结果；报告SHA `51e4b37d2d47caabb85d6cd6d6c958737c265dd004d281670eb4788332c464d9`。
- `research/reading/mergekit-engineering-freeze.json`：本批产物/来源冻结身份。
- `research/mergekit-engineering-closeout.py`：台账具名记录及冻结复核工具，不会从下载推断已读；拒覆盖已存在产物。

实际执行命令：

```powershell
.venv/Scripts/python.exe -B -X utf8 research/mergekit-engineering-checks.py --out research/reading/mergekit-engineering-checks.json
.venv/Scripts/python.exe -B -X utf8 research/mergekit-engineering-closeout.py ledger
.venv/Scripts/python.exe -B -X utf8 research/mergekit-engineering-closeout.py freeze
.venv/Scripts/python.exe -B -X utf8 research/mergekit-engineering-closeout.py verify
```

第一个输出已存在，复核时不应重复写同一路径；使用freeze verify即可检查保存身份。算例是枚举/代数/字节算术，并非模型合并的端到端行为测试。没有实际质量、速度、内存峰值或部署兼容性主张。研究任务已完成；后续1009设计/正文及模型实验属于新的明确范围。
