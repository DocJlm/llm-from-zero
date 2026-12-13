# 同样的 3,729 条，为什么第一条对不上

2026-12-13 查看固定截图与历史版本，12 月 14 日完成数值复核。原来已有[百川](systems-batch32-self03.jsonl)、[BlueLM](systems-batch32-self04.jsonl)、[CharacterGLM](systems-batch33-self01.jsonl) 的文字、代码和保存输出笔记。这次把配图、训练记录和不同时间的题库联系起来。Notebook 单元与输出从零算，媒体行号从一算。没有重新执行模型、训练或部署。

## 先核第一条，再核整份文件

三份 Notebook 都先从 JSON 读表，再显示前三项。百川第 3 格、BlueLM 第 4 格、CharacterGLM 第 5 格显示的内容逐字段完全相同。在[固定树](https://github.com/datawhalechina/self-llm/tree/e0fe14a35123f5cab6d32cb9e716b571bf0994cf/dataset)中，这三条都只出现一次，位置却变成了 **1,235、2,427 和 2,087**。

按这三个文件在固定树中的路径查提交，均能追到 [5877a4145 的版本](https://github.com/datawhalechina/self-llm/tree/5877a4145103b8a4c57a54b0dac6bf019537aa08/dataset)。当时的 huanhuan.json 与 [2023 年版本](https://github.com/datawhalechina/self-llm/blob/84c3486aeee22cd6585c21771924cd538a081295/dataset/huanhuan.json)以及[变更前一版](https://github.com/datawhalechina/self-llm/tree/1c5790c2f5ccd7c54dcac4d6767f347fd01991e6/dataset)的 Git 对象号均为 693c2525 开头。在这份文件里，三条恰好就是开头的第 1、2、3 条。再查[变更提交](https://github.com/datawhalechina/self-llm/commit/42c1bff4334f4c21c33e5791f29e9cdca5d47c61)时的 JSON，对象号与固定树相同。能确认哪一版的内容对得上，无法据此证明作者运行时从哪个目录取了数据。

| 文件与版本 | instruction | input | output |
| --- | --- | --- | --- |
| 旧 JSON | 每条的问题 | 空字符串 | 回答 |
| 同期 JSONL | 3,729 次相同的 291 字符说明 | 每条的问题 | 回答 |
| 固定版 JSON、JSONL | 每条的问题 | 空字符串 | 回答 |

- 两份旧文件逐行核对。把旧 JSONL 第二列挪到第一列、第二列置空，回答保持不变，3,729 行都对得上旧 JSON。照相同拼接代码直接换文件，会多放一段重复说明。字符数按 Python 字符串长度计，未折算词元。
- 固定版的两个文件解析后逐条相同。新旧 JSON 比较时保留每个三元组出现的次数，共有 3,617 种三元组，次数全部相同，**相同下标处的三元组一条也没对上**。若按固定下标划训练集和验证集，哪怕随机种子没变，也要核对下标指向的具体材料。
- 固定版有 3,491 个不同题面，其中 50 个有多个不同回答，另两个只重复了相同回答。相同题面不能当唯一编号。短版 100 条逐项对应固定版前 100 条。以上均为字段级比对，未逐条阅读或评价台词，不把样本文件增列为教程正文。保留[旧数据范围说明](systems-batch171-sample-data-and-author-output-roles.jsonl)。
- 百川第 8 格解码的是第一条完整输入，第 10 格筛选可计分标签时却取了第二条。不能把两格当作同一行遮罩前后的对照。BlueLM 用第 9、10 格，CharacterGLM 用第 15、16 格，均可从第二条分别对回问题和回答。只匹配输出中出现的文字，未重跑分词器。

## 为什么 930 和 932 能同时正确

[百川的训练文件](https://github.com/datawhalechina/self-llm/tree/e0fe14a35123f5cab6d32cb9e716b571bf0994cf/models/BaiChuan)第 22 格有 HTML 表和训练结束摘要。表格每十步显示一次，最后显示 930，摘要已经到 932。媒体第 163 行上沿裁掉的部分不计，从 790 至 930 的 15 个完整数值逐项与表格一致，末项是 1.709400。另一张没有表头的第 162 行图片在 930 处是 1.492900，还列到了 1160。两者不能接成一条训练曲线。

同样复核 [BlueLM](https://github.com/datawhalechina/self-llm/tree/e0fe14a35123f5cab6d32cb9e716b571bf0994cf/models/BlueLM) 第 22 格和 [CharacterGLM](https://github.com/datawhalechina/self-llm/tree/e0fe14a35123f5cab6d32cb9e716b571bf0994cf/models/CharacterGLM) 第 32 格。表格数值与日志都是上游保存的，未把聚合损失当作每个单步的原始损失。

| Notebook | 每设备批量 × 累积次数 | 配置轮数 | 记录间隔 | 表格行数 | 表末步 | 结束步 |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 百川 | 8 × 2 | 4 | 10 | 93 | 930 | 932 |
| BlueLM | 8 × 2 | 3 | 10 | 69 | 690 | 699 |
| CharacterGLM | 1 × 8 | 1 | 20 | 23 | 460 | 466 |

185 行均核了列名、间隔、有限非负的损失和末步。另把摘要的步数除以训练时长，按显示精度核每秒步数，并按可训练参数与总参数复核比例。

若只用一个数据并行进程、保留末批，前两份每轮 467 个微批，最后一批只有一个样本。按[百川说明页指定的 Transformers 4.33.1 的 Trainer 步数计划](https://github.com/huggingface/transformers/blob/v4.33.1/src/transformers/trainer.py#L1441-L1459)，每轮按整除算 233 次，乘四和三分别得到 932 与 699。第三份按同样假设每轮 3,729 个微批，整除八得到 466。数字相容不证明三次运行都用了同一版本，或每一条样本都进入了更新。

## 同一个名字在不同位置指什么

- 百川说明页写三轮，输出目录末段为 Baichuan2，加载示例却从 Baichuan3 下取 checkpoint-600。Notebook 第 20 格配四轮，目录为 Baichuan6，第 24 格从 Baichuan5 加载 checkpoint-1100。1100 已超过上表的 932。第 22–26 格执行计数依次为 21、22、5、13、12，保留这些差异，不能把后面的角色问答认作这次训练的独立验收。
- 百川图 161 的滑块叫 max_length，程序把它交给 max_new_tokens。图 164 指定新增 100，图 165 写总长 512，但保存的警告说明新增上限还设为 2048。按 [4.33.1 的生成代码](https://github.com/huggingface/transformers/blob/v4.33.1/src/transformers/generation/utils.py#L1513-L1522)，后者优先。举例说，假设输入占 40 个位置，按这条分支计算上限会得到 2,088，实际序列可以更早终止。两处版本源码只核相关段落，未作版本通读。
- BlueLM 教程里的批量、累积和轮数在三份材料中一致，但文稿输出目录末段为 Qwen，脚本和 Notebook 为 BlueLM。图 174、175 带出提问，两个例子都从输出矩阵取完整第一行解码。图 176 则先有两个助手气泡。网页程序在构造提示时带上历史中的问和答，重画历史时只显示每一对的答，当前用户输入另画。截屏里少一问无法证明实际提示中也少一问。
- CharacterGLM 说明页给出每批 4 条、累积 2 次、3 轮，配套脚本和 Notebook 设置为 1、8、1。图 183 的第二次请求带上了首轮记录，不能拿这张图证明服务器记住了用户。图 184 打印对象再打印回答，示例辅助函数只返回回答字段。两图在目录中可定位，未核实外链图片与本地副本是否相同。

## 范围与复核

本次用 15 组本地画面核 [32 个新增目录对象](self-chat-outputs-20261213.jsonl)以及两幅原先标为部分阅读的截图。20 个新增对象对回 24 处文件路径引用，另 12 个未列本地引用。第 151、152 行重看后仍有红框遮盖，维持部分阅读。第 181 行已在[上一批](self-atom-bge-20261213.md)按同一对象登记，未重复计数。六份目录补表合计 236 条，原 2,106 条中仍有 1,870 条在补表之外。

[复核程序](self-chat-outputs-20261213.py)使用 Python 3.13 和 Pillow，在项目根运行 `python -B -X utf8 research/reading/self-chat-outputs-20261213.py`。固定树位于本地 .references 下，两个历史文件放在 .references/self-historical-20261213/提交号/datawhalechina/self-llm/dataset 下，具体快照与摘要见[结果清单](../manifests/self-chat-outputs-20261213.json)的 data.files。程序离线核对象号、字段、表格和对应关系，不重查在线提交历史。固定仓库许可字段为 Apache-2.0，未推定第三方截图、台词和模型权重的再分发权限。本批只存记录与检查，不提交原材料。
