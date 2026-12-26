# 八份下载的来源和版本差异

作者库 7c7a17e5a。按当时的[离线索引](../../docs/public/notices/experiment-packages.txt)选「查来源记录」的八份，逐一确认包里能找到什么、要从哪份记录追溯。它们没有独立的全书许可文件。下列比对不能代替作者授权，亦不改变[本书声明](../../LICENSE.md)与[第三方说明](../../THIRD_PARTY_NOTICES.md)。

## 从清单走到实际字节

[核对程序](package-origins-20261227.py)和[固定结果](package-origins-20261227.json)以私有作者提交为准。29 个 Datawhale 固定版本的文件清单共 15,434 条，13,895 个不同文件对象。与 Git 树 125,590 个路径、101,295 个不同对象按 Git 文件对象号及长度比对。这里用索引清单和作者提交，不把本机按需检出的空位当作缺档。只对命中的非平凡条目打开上游原件核对。

- 4 份来自 [easy-vibe 固定版](https://github.com/datawhalechina/easy-vibe/tree/130e9b75b28b524e8cc74e615fd9733a4e2b330d)的站点文件，分别为 ChapterIntroduction.vue、对应的语言表、useI18n.js、upstream.css。每份在编辑前备份里还出现一次。逐项对上[导入清单](../easy-vibe-import.json)的目标路径与原始摘要。已修改的组件须另外按导入记录追溯。
- 两个路径存有同一份 [Apache 2.0 许可原文](https://www.apache.org/licenses/LICENSE-2.0.txt)。另外 1,324 个空文件和一个内容只有 `{}` 的错误样本也命中。后者与 [so-large-lm 的空画布](https://github.com/datawhalechina/so-large-lm/blob/2fe3caf27bc9f2f893c58ca1345cb0e05663baef/docs/content/images/gopher.png.canvas)同为两个字节。另从上游固定版本核对了画布内容。这种相同没有来源鉴别力。
- 200 个现用 ZIP（含分发计划另列的 29 个）和 20 个历史 ZIP 逐一比对外层摘要与树中对象。现用包各层普通文件数依次为 65,835、64,077、94，历史包为 11,240、6,135。层次按容器实际嵌套计算，含 wheel、源码包、可按 ZIP 读取的张量及数组容器。没有反序列化模型。排除零长度成员后，现用包只有 Lab110 的 Apache 许可原文和 Lab96 源码包里只含换行的 dependency_links.txt 命中，历史包为零。比对只认完整文件，不能发现改写、局部引用、重新编码和清单以外的材料。没有据此标记任何上游教程已读。

## 八份包的 24,950 个直接成员

24,672 个可按路径映射到上面作者树的同一文件，逐字节相等。另外有 3 个旧 README、1 个随包生成的清单和下述 274 个 CPU 记录文件。

| 包 | 追查结果与使用范围 |
| --- | --- |
| parallel-pairs | Lab34 的五个文件含六张自编卡片与对照程序。README 提到的 LeeDL 声明指向上游。 |
| meta-step | Lab201 的四个文件是一维回归例题、脚本与检查。引用 MAML 的方法，不能作为复现论文数据的证据。 |
| indexpool-v1 | 26 个同路径文件，另两项为 README 和 MANIFEST。对 955e3567e 的 README 仅把两个内部链接改成公开方法介绍即可逐字节复原。全部 27 条清单记录的源摘要、成员摘要、大小与改动标记相符。十个 PT 对应合成数据与教学训练，未附 GLM 权重。旧说明遗漏 NumPy，train.py 在算摘要时调用 numpy()。独立重启练习见仓库的 [RESTART.md](../../labs/133-index-pool/RESTART.md)。 |
| preserve-edits-complete-cpu-v1 | 5,223 个文件，其中 4,794 张 PNG。README 与 7613ebc5c 一致，其余均对到当前树。图、指令和评分的生成范围见包内 SOURCES.md。没有附模型检查点。 |
| turning-boat-complete-cpu-v1 | 19,382 个文件，含 18,748 张 PNG 和 8 份 GIF。README 与 5af882028 一致，其余均对到当前树。SOURCES.md 区分本书纸船任务与参考工作。没有附模型检查点。 |
| ptq-package-v1 与 scorer-package-v2 | 分别 25 和 9 个文件。按各自 manifest 复核其余 24 和 8 个文件。量化包有两个 PT、四个 qpack，评分包有 truth 和七条 controls。数据来源另见[实验说明](../../labs/156-reservation-translation/README.md)。 |
| inference-cpu-record | 168 个 JSON、29 个文本、27 个响应体、50 份日志。用整包摘要和既有运行证据绑定，没有从目录名推断运行时客户端。 |

Lab156 两包中五个文件同名，只有 protocol_contract.py 字节相同。inputs.jsonl 的 16 行和 8 行按原始字节没有一行相同。把评分包逐行解析、按紧凑分隔符写回，恰好得到量化包的前八行。对解码后的对象也逐字段核对。候选与 16 个键依序对应，参考与前八个键依序对应，手写对照只有前七个键。不能把两包说成 24 道不同的题，也不能凭题面相同交换两个 audit_entry.py。

## CPU 记录能支持哪几种复核

[重放程序](record-clients-20261227.py)与[结果](record-clients-20261227.json)使用 [既有运行记录](part13-model-run.json)、[权重标识](../../labs/79-local-deployment/artifact.json)、[Qwen 文件版本](https://huggingface.co/Qwen/Qwen3-0.6B-GGUF/tree/23749fefcc72300e3a2ad315e1317431b06b590a)和 [llama.cpp 版本](https://github.com/ggml-org/llama.cpp/commit/b29c606e28a01b1bc8c1351026a0fa6e616bf6c4)定位出处。本轮没有再下载权重、运行模型或重新评分。

1. 作者库 9c30f7456 中的实验包与旧计划五个输入的字节数和摘要均一致。其 Lab80 客户端也同 72e1ed025 的源码。现用包只有该项不同，从 13,122 字节变成 13,245 字节。发布用计划有路径替换，原计划摘要与导出件摘要分列。归档汇总绑定导出件。归档题表省去顶层 description，六题内容与现用题表一致。
2. 逐题检查 24 次调用的模板、发出请求、结果、外层引用和已存评分。流式开关由命令覆盖。取出 attempt 的 253 个文件，用现用 summary.py 重算，除时间和运行目录外所有字段与包内汇总相同。24 次协议完成，四轮按既有评分得到 1、2、1、2 次有效通过。
3. 对两版固定客户端各送回 27 份已有响应体，另做 26 个对照。只连本机回环测试服务，不还原原网络时序。未破坏传输时 27 对状态一致，含一次主动停止。故意不发送分块结束标记的 25 对流式样本，正文和 [DONE] 均保留。旧版判 24 次 completed_stop、一次 completed_length，现用版全部报告 IncompleteRead。另一个非流式对照把声明长度多写一字节，两个版本都报告 ProtocolError。由此不能推断原采集发生过截断。
4. Python 3.13.7 用下列第一条命令写入并重新复核回执。Python 3.12.4 的 32 位解释器另调用 run()，只替换结果的 python 版本字段后与回执完全相等。每轮 106 次本机交换，临时目录在退出前已确认释放。第二条命令需保留固定上游文件和作者 Git 历史。首次重读时，上游路径记录在内存为元组，JSON 回读为列表，已统一为列表并核对修订前后的数据。

```sh
python -B -X utf8 research/first-edition-review/record-clients-20261227.py
python -B -X utf8 research/first-edition-review/package-origins-20261227.py
```
