# Lab121：从原始语料组织一项小语言模型研究

**当前阶段：数据准备与CPU工程训练、评测和磁盘恢复检查已完成；公开语料研究及GPU/DDP入口仍在制作。** 完整研究合同见`research/reading/small-lm-project-design-v1.md`、`profiles-v1.json`及评分前新增的`training-contract-v1.json`。CPU操作和结果解释见[CPU阶段说明](CPU-README-v1.md)，本项目尚未完成正式课程验收。

研究问题是在共同模型、目标呈现预算和确认材料下，比较保留训练精确副本与去重后的表现。现有原创材料与短程CPU运行用于检查工程行为，尚未得出哪种条件更好的科学结论。

## 已有材料与入口

- `data/author-v1/`：24篇原创短文、12来源组及6个故意训练副本，原始共30条；test只是工程角色，作者已观察过。
- `prepare_v1.py`：标准库原件校验、有限规范化、来源组检查、精确去重/跨split重复暂存、两条件流和共同评测材料。
- `verify_prepared_v1.py`：不导入生产程序，从原始字节独立重建规范正文、代表、分组和token流。
- `test_prepare_v1.py`：具体行为和异常检查，包含Unicode、完整目标覆盖、两种副本边界、非法输入和不覆盖原输出。
- `profiles-v1.json`：评分前冻结的结构、优化、目标预算和恢复设计；其中pending字段保留当时状态。当前实现范围与更精确的学习率/基线定义见`training-contract-v1.json`、CPU说明及真实结果，不能把旧pending字段当作当前进度。
- `source-lock-v1.json`：公开扩展的固定TinyStories入口与文件身份；不随包包含上游完整文本。
- `model_v1.py`、`train_v1.py`：原创decoder与受限CPU训练，保存完整状态，恢复须匹配数据/配置/代码/环境身份。
- `test_training_v1.py`、`audit_cpu_v1.py`：因果性/参数/计数前置检查，以及真实连续与恢复对照、拒绝条件、保存权重的独立算式核对。

## 现在可以运行的命令

Python3.12或更新版本，只用标准库。从项目根运行，输出目录必须不存在：

~~~powershell
python -X utf8 labs/121-small-lm-project/prepare_v1.py --index labs/121-small-lm-project/data/author-v1/records.jsonl --output labs/121-small-lm-project/results/my-data
~~~

再用独立程序读回，审校结果保存在准备目录外的新文件，避免它成为未列入数据清单的额外成员：

~~~powershell
python -X utf8 labs/121-small-lm-project/verify_prepared_v1.py --index labs/121-small-lm-project/data/author-v1/records.jsonl --prepared labs/121-small-lm-project/results/my-data --output labs/121-small-lm-project/results/my-data-audit.json
~~~

生产程序不读取任何预期答案文件。检查器与独立验证器各自保存真实输出；上面的数据阶段只用标准库。CPU训练另需PyTorch，不需要预训练权重。

## 数据决定怎样发生

1. 检查唯一ID、来源组、角色、原路径与SHA。来源组跨split拒绝；非法UTF-8或空正文不静默吞掉。
2. NFC、CRLF/CR转LF、仅删首尾LF。保留其他空白；原SHA和规范正文SHA不同字段。
3. 同规范正文精确分组。跨split重复整组暂存；其余代表取最小ID，与输入行顺序无关。
4. train-retain保留全部剩余训练副本；train-dedup每正文保留一份。validation/test各自精确去重，两臂共用。
5. 每文档编码为BOS、UTF-8字节、EOS，再形成小端uint16流。输出文档偏移和身份，不能把整个二进制流当成一个未知来源字符串。

词表固定259项：0—255为字节，256/257/258分别为BOS/EOS/PAD，不学习词表且无UNK。对规范化文字可逆，不意味着能恢复规范化前的原字节。字面`<|endoftext|>`不变成内部特殊ID。

训练设计采用固定大小流窗口，允许跨文档历史且预测边界标记；评估则按文档及固定context切块，每个字节与EOS恰好计一次。字节NLL与EOS损失分开，PAD不作目标。两种角色的上下文约定须在正式正文中解释，不能说成无限文档上下文。

## 如何读准备结果

每个角色有JSONL正文、u16流和偏移记录，另有tokenizer、report和manifest，共15文件。report保留每条原来源、组、split、原/规范身份与处理决定；manifest核本次输出字节。

人工构造的副本使训练两条件不同。数据计数只能证明准备流程的行为，不能证明去重提升模型质量。不同split不共享检测到的精确正文，也不意味着解决全部近重复、相同生成提示或语义污染。

缺少某个split时程序拒绝生成可训练包，而不是写一个测试0分。要试自己的材料，建立新原始目录和元数据，不覆盖作者材料。

## 尚未完成的项目工作

公开源的完整获取/故事转换与固定子集划分、单GPU与DDP入口、研究运行组织及报告仍须实现。CPU连续12与5＋7恢复已经实际通过，证据在`results/cpu-stage-v1/`，不推广到GPU。主研究两臂各用seed17/29/43，按最终预算检查点比较；不默认运行完整训练或产生云费用。

后续还需完整课程正文、练习答案、保存结果互动、独立读者包和网站验收。当前没有正式站点入口，不能将数据与CPU阶段或本README当成1707验收完成。
