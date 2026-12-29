# 生成下一项时，箭头、下标和程序保存的编号

2026-12-29。对照 Datawhale 的三个 Notebook 与代码目录里的三张图。格号从 0 起。[逐项核验](greedy-rounding-20261229.py)及[记录](../manifests/greedy-rounding-20261229.json)沿用原清单与固定提交。对应[第 505 课](../../docs/zh-cn/course/05-text-language/sampling.md)与[第 1408 课](../../docs/zh-cn/course/14-evaluation-reliability/calibrating-confidence.md)。

## 逐格重读的范围

- [4.7 中文分册](https://github.com/datawhalechina/llms-from-scratch-cn/blob/0c6bdb805bfc7b5bd5f23b641daf81d126e16c25/Translated_Book/ch04/4.7%20生成文本.ipynb)第 0–13 格及[4.6 末尾](https://github.com/datawhalechina/llms-from-scratch-cn/blob/0c6bdb805bfc7b5bd5f23b641daf81d126e16c25/Translated_Book/ch04/4.6%20编码GPT模型.ipynb)的第 16–29 格逐格重读，包括 Markdown、代码和已有文本输出。原去重记录在[语言组第二批第 12 行](language-batch02.jsonl#L12)。原笔记中分数与概率取最大项等价的表述应加精确运算与相同并列规则两个条件。
- [代码目录的整章](https://github.com/datawhalechina/llms-from-scratch-cn/blob/0c6bdb805bfc7b5bd5f23b641daf81d126e16c25/Codes/ch04/01_main-chapter-code/ch04.ipynb)重读第 78–91 格、输出与第 8、13 格配置和分词器入口。原[阅读记录](language-batch05m.jsonl#L8)保留。分册第 5、8、9、11 格对应另两份的第 21、24、25、27 格及第 83、87、88、90 格。前两份的这四格代码逐字相同。第三份调用时使用 `ctx_len`，另两份用 `context_length`。统一这一个键后语法树相同。四组保存输出逐一相同，包括函数定义格的空输出。
- 第三份多出第 86 格，取最后一行的视图改前三项，显示其中一项分数 4.4812，随后全行归一化的第二项约 0.0012。输出省略了中间的值，无法从打印的三项独立复算。生成函数内会重新前向，不能把该格的手改分数直接当成后面那次生成的输入。
- 中文分册末尾的脚本和练习文件在当前目录不存在。实际入口见[同提交脚本](https://github.com/datawhalechina/llms-from-scratch-cn/blob/0c6bdb805bfc7b5bd5f23b641daf81d126e16c25/Codes/ch04/01_main-chapter-code/gpt.py)和[练习解答](https://github.com/datawhalechina/llms-from-scratch-cn/blob/0c6bdb805bfc7b5bd5f23b641daf81d126e16c25/Codes/ch04/01_main-chapter-code/exercise-solutions.ipynb)，练习阅读范围见[旧记录](language-batch02.jsonl#L18)。本次未重读这些文件，未执行上游代码。

## 图上哪些数字能当作运行记录

从原仓库取回下列三个固定 WebP，逐一查文件长度和 Git 标识，另计摘要，均查看整幅图。只存核对记录。图观察针对该固定版本。

1. [迭代图](https://github.com/datawhalechina/llms-from-scratch-cn/blob/0c6bdb805bfc7b5bd5f23b641daf81d126e16c25/Codes/ch04/01_main-chapter-code/figures/iterative-gen.webp)把第一次新选的内容放进下一行蓝色输入里。最末行共有十块。按块数很容易看出四项输入和六次追加，但不能据此认为一个块一定是一个词，也不能推论达到窗口上限后模型仍能接收整个前缀。
2. [单步图](https://github.com/datawhalechina/llms-from-scratch-cn/blob/0c6bdb805bfc7b5bd5f23b641daf81d126e16c25/Codes/ch04/01_main-chapter-code/figures/generate-text.webp)给出四个输入编号，模型输出四行、每行 50,257 列，抽最后一行处理。图底部从 0 起却把最右项标成 50257。按配置与图上列数，合法范围为 0 到 50256。最大编号与总数要分开。
3. [编号图](https://github.com/datawhalechina/llms-from-scratch-cn/blob/0c6bdb805bfc7b5bd5f23b641daf81d126e16c25/Codes/ch04/01_main-chapter-code/figures/iterative-generate.webp)用 257 和 2746 的颜色追到第二轮和第三轮前缀。前四项与 Notebook 相同。图上的第一项新增编号是 257，三份 Notebook 保存的均为 27018，长度均为 10。图示和未训练模型的保存样例要分开读。模型处于评估模式和关闭梯度记录有各自的作用，生成循环没有按 EOS 退出。

单步图还可以做一次分母消去。若分数 2.4812 与 −0.4929 来自同一行，两项 softmax 概率之比应是分差的指数。允许两个数分别四舍五入到小数点后四位，上界仍小于 20。图中概率 0.0200 和 0.0001 以同样方式放宽后，比值下界是 0.01995 除以 0.00015，等于 133。仅靠四舍五入无法解释。图适合说明先取哪一行和下一步往哪儿接，图里的示意数字不能拿来校验具体张量。

两份译稿引用外部图片。通过网页查看了[第 16 幅](https://sebastianraschka.com/images/LLMs-from-scratch-images/ch04_compressed/16.webp)与[第 17 幅](https://sebastianraschka.com/images/LLMs-from-scratch-images/ch04_compressed/17.webp)的预览，第 18 幅原地址未取到可看的内容。不能确认三份外链文件与代码目录的版本逐字节相同。没有增加独立教程计数。

## 看程序到底比较了什么

[固定 Transformers 实现](https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/src/transformers/generation/utils.py#L2802-L2844)中，最后位置复制成 float32，再经过分数处理器。抽样分支给处理后的分数做 softmax 后抽取，贪心分支直接对处理后的分数找最大项。对照[温度](https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/src/transformers/generation/logits_process.py#L293)、[Top-p 与 Top-k](https://github.com/huggingface/transformers/blob/753d61104116eefc8ffc977327b441ee0c8d599f/src/transformers/generation/logits_process.py#L519-L580)相关行。这里只查对应语句及上下文，不主张这些处理器总是开启。

[PyTorch 的最大项规则](https://docs.pytorch.org/docs/2.9/generated/torch.argmax.html)取第一个并列最大项。[softmax 的 dtype](https://docs.pytorch.org/docs/2.16/generated/torch.nn.functional.softmax.html)说明计算前可以转换输入类型。[浮点差异说明](https://docs.pytorch.org/docs/2.16/notes/numerical_accuracy.html)提示区分跨版本和设备结果。复算另用了 [Python struct 中的 e 与 f](https://docs.python.org/3.12/library/struct.html#format-characters)作半精度和单精度往返。Lab23 实际比较什么、何时会产生并列，见[本书 CPU 程序](../first-edition-review/greedy-rounding-20261229.py)和[实测结果](../first-edition-review/greedy-rounding-20261229.json)。没有测试模型质量或 GPU。

运行 `python -I -B -X utf8 research/reading/greedy-rounding-20261229.py` 复核三份 Notebook 及表中标识。加 `--fetch` 重新在内存核验三图和两份实现文件。运行 `python -I -B -X utf8 research/first-edition-review/greedy-rounding-20261229.py` 用标准库核实验包与分数，另加 `--torch` 在相同 PyTorch CPU 环境重做张量比较。
