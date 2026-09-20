# Lab23：逐步采样与语言模型计分

CPU、Python3.12标准库，无需模型权重或第三方依赖。使用原创的七词符条件概率表；这是给定规则下的抽样与算术，不是训练好的神经语言模型。

## 运行

在仓库根目录执行：

```text
python -X utf8 labs/23-language-generation/language_generation.py --out labs/runs/language-generation-first
python -X utf8 labs/23-language-generation/check_examples.py
```

不提供`--out`时仅打印JSON。`--seed 8`可更换局部随机种子。指定输出目录后要求该目录不存在，保留以前的实验。报告记录脚本SHA、Python版本、全部输入与逐步结果。

## 词符与接口

本实验ID0—6为`我、学、用、AI、。、你、<EOS>`，`<BOS>`仅作为上下文标记。它们与Lab21的字节分词ID不是同一协议，不能混用。可见词符都是完整Unicode字符串，显示时拼接这些字符串，隐藏实际生成的EOS。原始轨迹仍保留EOS编号。

`model_logits(prefix)`读取手写概率表，另有一个明确的上下文条件：最后一个词符为AI时，最近三个词符包含我则句号概率0.9，否则0.4。其余非句号项按比例分配剩余概率。这只展示有限上下文如何影响下一个分布，不包含Attention或训练。

`decode_distribution`采用temperature→top-k→top-p，保存每阶段概率。Top-k保留第k项阈值上的全部并列候选，因此有时超过k项。Top-p采用概率从大到小的最小达标前缀，并列按ID排序。`choose`保留实际均匀随机数，边界按左闭右开区间。

`generate`不断将真实选出的词符接回前缀，局部Random实例只创建一次；停止原因区分eos和max_new_tokens。后者不额外伪造EOS。函数支持指定温度、top-k、top-p及贪心，可在Python里独立调用：

```python
import sys
from pathlib import Path

sys.path.insert(0, str(Path("labs/23-language-generation").resolve()))
from language_generation import generate

result = generate(seed=7, temperature=0.8, top_k=3, top_p=0.9)
print(result["full_text"], result["stop_reason"])
print(result["trace"][0])
```

若接入字节级tokenizer，应重新实现增量解码和停止时的字节完整性处理，不能用本实验的完整字符串拼接来处理截断的UTF-8片段。

## 可核对的结果

- 四项概率`[.5,.25,.15,.1]`，温度0.5后约为`[.724638,.181159,.065217,.028986]`。先k=2再p=.6只留第一项；先p=.6再k=2则保留前两项，概率2/3与1/3。
- 默认贪心生成ID`[1,3,4,6]`，提示我得到“我学AI。”并因EOS结束。seed7纯采样得到“我学AI。你学AI学AI我学用AI”，因12个新增token达到上限结束。这些是给定条件表的实际运行，不是任何现成模型输出。
- 一份1目标、NLL为log2的文档与一份3目标、每项NLL为log4的文档合并：有效数4，平均NLL约1.213008，PPL约3.363586。各文档PPL的算术平均3不是同一指标。
- `AI`按两项各概率1/2与一项概率1/4编码，指定路径概率相同；PPL分别2与4，统一原文2个UTF-8字节且正文口径下BPB均为1。
- 九位置序列`BOS 我 学 AI 。 你 用 AI 。`，窗口4、步长1或3均覆盖8项正文。PPL分别约2.531810与2.801909；差异来自位置4的上下文。步长4漏掉原位置4、8，仅计6项，单列覆盖缺口，不与前两项作纯上下文差额解释。
- 加入EOS后变为9项目标、PPL约2.310413；去掉BOS则漏掉第一项。BPB只对完整正文覆盖且不含EOS的协议输出，避免拿部分NLL除全文字节数。

## 验证与边界

23项检查覆盖已知概率比、温度平方关系、过滤顺序、边界并列、CDF端点、20,000次固定seed抽样频率、局部随机流、贪心手算路径、EOS/长度区别、稳定NLL、联合概率与PPL、跨批权重、UTF-8字节单位、滑窗目标枚举、首token/EOS和输出保护。

参考的Transformers v4.57.6 PPL示例将原有效标签数一律减batch大小；在重叠首标签已忽略时会少计。本实验独立数`row[1:]`的有效标签，反例`[-100,-100,2,3]`明确为2项。固定版本实际`ForCausalLMLoss`先在尾部补ignore再取右移标签；末尾补项不增加有效数。

概率表由人指定、文本也未被当作真实留出基准，所以报告不提供训练收敛或泛化能力结论。过滤后的分布用于生成；所有似然评测都用原始条件概率表。

## 固定原始来源

- Transformers [v4.57.6采样流程](https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/src/transformers/generation/utils.py)与[三类warper](https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/src/transformers/generation/logits_process.py)，commit `753d61104116eefc8ffc977327b441ee0c8d599f`。
- 同commit的[PPL文档](https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/docs/source/en/perplexity.md)及[ForCausalLMLoss](https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/src/transformers/loss/loss_utils.py#L45)。
- [Python3.12随机数文档](https://docs.python.org/3.12/library/random.html#notes-on-reproducibility)。

缓存SHA与实际阅读范围在`research/manifests/language-generation-primary.json`和`research/reading/language-generation-primary.md`，下载不等于通读整个上游文件。
