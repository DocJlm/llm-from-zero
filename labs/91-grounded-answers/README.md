# Lab91：资料装进去了，答案就有依据吗？

[返回课程：资料装进去了，答案就有依据吗](../../docs/zh-cn/course/15-applications/retrieval-grounded-answers.md) · [实验入口](replay.py)

输入沿用Lab90保存的最终检索列表，并补充明确标成作者编写的边界材料。程序使用固定Qwen3分词器构造完整消息，再重放完整人工响应，检查结构与引文位置。它不运行生成模型，不重新执行Lab90，也不计算模型准确率。状态`needs_support_review`表示机械检查通过、支持关系待审核；所有响应的`deliverable`都保持false。

## 从已有检索结果开始

`sources.json`绑定八份Lab90请求文件及报告，保留原query、actor、索引、权限、向量空间、视图和pipeline身份。Lab91检查最终列表仍对应那个已保存的允许视图；历史S0请求拒绝。这里重放固定快照，没有连接线上身份认证或监听权限变化，不能作为当前线上访问许可。

Q01实际最终列表是T05、T06、T03。程序不会把参考答案需要的其他记录补进来。作者来源按`authored-corpus.json`的角色组筛选，再按指定顺序编号。被过滤的材料不进入消息；被预算排除的材料保留原局部编号，因此E01过长时后面的短条仍叫E02。

`FIXTURES.md`和`research/application-rag-fixtures-freeze-v1.json`是实现前冻结输入的历史记录，其中“尚无实现”指冻结时状态。当前实现为`answers.py`，CLI为`replay.py`，检查组为`test_answers.py`。最初12份输入保持不变，维护进度另记在`research/application-rag-progress.md`。

**次数的精度与旧记录**　用 F20 中第二处“读数8”试验。把次数 2 改为 1.99999999999999999，旧程序先转成浮点数，会误选第二处。当前程序先读十进制原值，只把数值恰好为整数的写法转成整数，随后检查 1 到 64 的范围。新增的第八组测试也覆盖 2.0 和 20e-1。保存的 reference-v1 对应原来的七组测试。程序文件的摘要参与生成合同与资料包标识，所以新运行要写入新目录。Lab92 仍读取原来固定的参考文件。

## 环境与执行

在项目根目录使用Python3.13/Windows x64。`requirements-win-cpu.lock.txt`复用Lab90的32项CPU环境锁和选定wheel哈希；保留原锁来源注释。已经有相同环境时直接复用，不必另装。

```powershell
python -m venv .venv-rag
.\.venv-rag\Scripts\python.exe -m pip install --require-hashes -r labs/91-grounded-answers/requirements-win-cpu.lock.txt
.\.venv-rag\Scripts\python.exe -X utf8 -B labs/91-grounded-answers/prepare_tokenizer.py
```

准备脚本默认只校验四个固定revision的配置/分词文件。新环境缺文件时显式加`--download`；仅下载这四个文件，逐一检查大小与SHA，不下载权重，也不覆盖损坏缓存。`.references/`不上Git，首次迁移需要重新取得这些文件。网络下载路径与其他平台依赖安装需要在相应环境单独验证。

```powershell
.\.venv-rag\Scripts\python.exe -X utf8 -B labs/91-grounded-answers/test_answers.py --report research/my-lab91-tests.json
.\.venv-rag\Scripts\python.exe -X utf8 -B labs/91-grounded-answers/replay.py --output labs/91-grounded-answers/results/my-run
```

测试与CLI都是有限集合：22个请求、51个人工响应、16个异常输入。测试额外查看预先冻结的`expectations.json`；打包、响应处理和CLI不读取该文件。测试检查的是程序合同，不把语义错的样例改成“程序自动判错”。输出目录必须不存在，已有产物会拒绝覆盖。若新目录内执行失败，保留部分产物供检查，重试换一个新目录。

## 完整消息怎样计数

固定Qwen/Qwen3-0.6B@c1899de289a04d12100db370d81485cdf75e47ca，Transformers4.57.3、tokenizers0.22.1、Jinja2 3.1.6。本地fast tokenizer，`local_files_only=true`、`trust_remote_code=false`；system/user两消息，不含历史或工具。`enable_thinking=false`、`add_generation_prompt=true`。用户内容按question/evidence及id/record_id/source_revision/text的既定顺序生成缩进2格JSON，无末尾换行。

先渲染chat template，再以`add_special_tokens=false`编码，禁用padding/truncation；每次同时核对直接`apply_chat_template(tokenize=true)`所得全部IDs。2048是实验操作窗口，预留512输出，通常输入上限1536；不代表模型原生窗口、显存或长文质量。

先计只含规则、问题和空evidence的基底。基底超限就停止；否则逐条尝试完整加入、重计整组消息，超限就排除这一条并继续下一条。全部装不下时明确`empty_after_budget`，不截断原文。候选、每次尝试的全部消息/IDs、入包registry和最终消息均保存。

原文保留Unicode，不跟随tokenizer的NFC结果改写。引文按提供给模型的原始字符串精确匹配。保留角色分隔符字面的完整输入和拒绝原因：遇到`<|im_start|>`、`<|im_end|>`或`<|endoftext|>`则拒绝该请求。这个有限政策不能证明能防住一般提示注入。

## 响应与原件定位

人工响应事件来自夹具外层，只有`stop`才进入JSON检查。`length`即使看起来是完整对象也标incomplete；refusal/service_error/incomplete保留各自状态。它们是本实验的事件词表，接真实服务时须显式转换供应方协议。

检查依次覆盖包与外层请求身份、响应字节上限、UTF-8/BOM、严格JSON、深度、重复键、有限数字、Unicode、2020-12 Schema、空白文本和引用。拒绝围栏包装、多个对象、NaN、1e400产生的无限浮点及孤立代理字符；不自动截取或修补JSON。Schema的integer允许1.0，范围检查后转int用于次数索引，布尔值不被当作次数。

每条引文必须引用本包实际入包EID，并指定非空原文和从1开始的出现次数。重叠匹配也算一次。程序算出码点与UTF-8字段字节的左闭右开区间，再与原件parts交叉：

- 作者JSON和toy来源标`json_string_value`，保存快照文件身份、JSON pointer及解码字段中的位置；不是整个JSON文件字节坐标。
- Lab87来源使用固定`index.py`的`normalize`处理LF/CRLF/CR映射，标`raw_file`并回到原Markdown字节；不另做NFC。
- 合成换行标`synthetic_separator`，原件坐标为空。一条跨标题、分隔、正文的引文保存三个片段，不能伪称来自原件一个连续区间。

模型不负责数输出位置。程序把claims渲染为纯文本，计算每条claim的输出范围，附引文编号和limitations。显示这些文本的前端还须使用安全纯文本呈现；本实验不执行来源或回答中的HTML/Markdown。

## 产物与可信边界

输出含`packets/`、`prompts/`、`raw-responses/`、`checks/`、异常检查、冻结输入副本、源快照和执行代码副本。`report.json`绑定其他所有产物的原字节大小与SHA，记录真实环境、计数、执行范围和耗时口径。零字节not_requested响应也原样保存，不解释为模型拒答。

packet_id包含原请求、合同身份、候选及来源registry、预算尝试和最终消息；响应外层必须绑定原请求及已发出的packet_id。引用E01不能跨包借用。执行进程保存已发出的包身份，改完包重新计算SHA也不能伪装为原包。恢复进程需从已核输入重新构造或使用单独的可信请求存储，不能直接接受客户端自报的SHA。

SHA用于检测相对固定可信快照的漂移，不是签名，也不抵抗有人同时替换代码、冻结清单和所有快照。`source_scope`始终是离线重放，不是生产认证系统。核心没有语义裁决器：F02把计划当实际、F03把定义当具体数值、F19给半句无依据的batch，均应保留机械通过而支持关系待审。

## 可另行执行的生成实验

`generation-design.json`冻结六个请求R01/R02/R03/R04/R09/R10、权重预期身份、CPU FP32两线程/batch1、max_new_tokens512、贪心、seed0、停止ID和不重试政策。它是生成实验设计，不是当前已实现的生成CLI或已执行记录；本实验只加载分词器。

实际执行时，另建运行目录，先核权重真实字节和环境，冻结包ID/全部输入ID，保存新生成token、未修补响应、停止原因、错误及分阶段耗时，再送同一机械检查与逐claim人工审核。输入用预先记录的完整IDs，不得因服务隐式模板而换请求。不得只报告成功样例或把最终机械状态当正确率。

单GPU记录实际卡、dtype与同步计时；BF16是单独实验，不预设与FP32逐字相同。多GPU设计为按request_id分片的独立副本，合并时保留每个原请求的一条结果和失败，不需要把0.6B模型拆成张量并行。训练原论文的RAG目标属于另一个架构与训练实验。这里不产生云GPU支出，没有GPU延迟、显存或费用实测数字。
