# 1309：固定 llama.cpp v0.4.1 的本地 CLI 接口研究

状态：限定源码阅读完成，2026-09-21。只取得官方 API JSON 和小型源码文本，未 clone 全库、取得权重或二进制、构建、运行 `--help`、启动模型或发出推理请求。本记录可供编写命令与实验设计，不能当作运行验收。逐文件实际范围见同前缀 `reading.jsonl`；源字节、Git blob 和 SHA-256 见 `research/manifests/inference-local-cli-v041.json`。

## 1. 固定的究竟是哪一份源码

官方 [tag ref](https://api.github.com/repos/ggml-org/llama.cpp/git/ref/tags/v0.4.1) 指向 annotated tag 对象 `29aaf1c27faa48292357cea2120d94114a545006`；[tag 对象](https://api.github.com/repos/ggml-org/llama.cpp/git/tags/29aaf1c27faa48292357cea2120d94114a545006) 再指向 **`b29c606e28a01b1bc8c1351026a0fa6e616bf6c4`**，tagger 时间为 `2026-09-14T18:27:23Z`。固定树响应有 3962 项，`truncated=false`；树用于定位文件，不是 3962 项全文阅读。

本批由官方 API/raw URL 取得并读取实际字节；最初网页工具未能打开 GitHub 页，不把那次失败算作网页正文已读。release 的 `target_commitish=391fac…` 不是以上解引用结果。release 资产及构建合同继承根任务的 `inference-local-build-v041-notes.md` 对应段，本批不重复资产/后端调查。

固定 [README](https://github.com/ggml-org/llama.cpp/blob/b29c606e28a01b1bc8c1351026a0fa6e616bf6c4/README.md) 的快速入口已是 `llama cli`。但 [tools/cli/CMakeLists.txt](https://github.com/ggml-org/llama.cpp/blob/b29c606e28a01b1bc8c1351026a0fa6e616bf6c4/tools/cli/CMakeLists.txt) 第 18–27 行仍建立独立 `llama-cli` 可执行目标；`main.cpp` 调用同一 `llama_cli`。`app/llama.cpp` 的分派器通过 `cli` 子命令进入它，`app/CMakeLists.txt` 将包装应用命名为 `llama`。因此可以用已构建的独立 `llama-cli`，而不能把历史不同版本的同名程序语义套过来。

本批全文读了根 README Markdown 和 CLI README 全部 231 行，包括表格/链接文字；没有观看根 README 的外链视频，也没有沿表格每个选项追实现。CLI README 是接口清单，不是实际运行的 `--help` 输出。

## 2. `-p` 在这个入口是一条 user 消息

这一版的本地主线为：

```text
llama-cli 的参数
  → common_params
  → cli_context：system/user/assistant 消息列表
  → 同一进程内的 server 线程和回环 HTTP
  → /v1/chat/completions
  → 模板渲染、分词、生成
  → SSE 中的 reasoning_content / content
  → 终端与可选输出文件
```

完整读取的 `cli-context.cpp` 第 94–183 行 `init()` 检查本地模型参数，启动 `cli_server`，等待健康接口并取属性。`cli-server.h` 第 34–56 行 **复制** `common_params`，选择空闲端口，使用 `std::thread` 调用 `llama_server(server_params,0,nullptr)`；不是注释中曾沿用的“子进程”。其客户端地址为 `127.0.0.1`；默认 hostname 同样为回环地址。这里限定没有改 host、API 前缀、鉴权或其他高级配置的本地命令。它不需要用户另外开一个模型服务，但不能描述为完全没有网络套接字。

`add_system_prompt()`（278–285）把 `-sys` 放入 `role=system`；`push_user_message()`（287–304）把 `-p` 或终端输入放入 `role=user`。`run()`（413–666）先消耗一次 `params.prompt`，随后正常模式等待新输入、保留消息历史。`-st` 使这一轮结束后退出；只有 `-st` 而没有非空首条输入仍会等待用户。`-p` 配 `-st` 是单轮聊天，不是“把参数字符串原样当完成式模型前缀”。`--conversation/--no-conversation` 在本版参数定义中只给 COMPLETION 入口，本地 CLI 不采用它们。包装器另有 `completion` 入口，本批未审其补全执行实现，不给补全命令。

完整 `generate_completion()`（350–411）向请求体写入 messages、stream 和可选 model；生成参数不是在此逐项写进请求体。它们经本地 server 的参数默认值传递：`server-schema.cpp` 的完整 `eval_llama_cmpl_schema()`（519–571）从 `params_base` 复制 sampling、n_predict 和 antiprompt，再允许请求字段覆盖。本批也完整读了 `oaicompat_chat_params_parse()`（server-common.cpp:1151–1425）和相应路由/任务创建调用点。未展开整个 HTTP 引擎。

因此不要把本章命令加上 `--server-base` 后，仍称 `-n`、温度、设备 flags 一定配置了远程服务。外部模式没有本地参数副本，且上述客户端请求体没有传这整组 flags；本章不采用外部模式。

## 3. Qwen3 架构和模板是两件事

固定 `src/models/qwen3.cpp` 全部 159 行已读：包括超参数识别、张量加载、Q/K RMSNorm、RoPE、注意力与门控 FFN 构图。`llama-model.cpp:111–114` 的工厂分支把 QWEN3/QWEN3MOE 分别交给对应模型类。这支持“此源码含 Qwen3 dense 架构实现”，不证明某份未取得的 GGUF 已加载成功，也不能把 Qwen3.5 等其他类当作同一架构。

`common_chat_templates_init()`（common/chat.cpp:757–855）默认从 `llama_model_chat_template(model,nullptr)` 读取模板；后者（llama-model.cpp:3135–3152）查 GGUF 元数据。缺省/覆盖/回退存在不同路径；不能写成无条件从外部 Hugging Face tokenizer 文件读取。`--chat-template`/`--chat-template-file` 是另行覆盖，本章正常路径让已核对的 GGUF 模板负责格式，避免手写 `User:`/`Assistant:` 或任意改成 `chatml`。

另全文读了固定库内 `models/templates/Qwen-Qwen3-0.6B.jinja` 的 85 行。无工具时，它使用 `<|im_start|>`、角色、换行、内容与 `<|im_end|>` 包装消息，并在需要生成时增加 assistant 前缀；历史 assistant 的思考文本和工具消息也有单独分支。第 80–84 行：`enable_thinking=false` 时，assistant 前缀后加空的 `<think>…</think>` 区段。

**确切关闭开关是 `--reasoning off`。** arg.cpp:3676–3693 将 `enable_reasoning` 设为 0，并在模板 kwargs 中写入布尔 false 的 JSON 文本。server-context.cpp:1449–1490 将选项与模板能力组成 chat 参数；完整 OAI 转换函数再传给 `common_chat_templates_apply()`。完整读了模板初始化、thinking 能力检查（358–371）、Jinja 应用（1215–1356）及入口分派（1424–1429）；Jinja 引擎/差分 autoparser 的内部实现未展开。这个开关控制生成模板条件，不是把已经产生的所有推理文本事后删掉，也不是能力或质量开关。

库内这份示例模板 SHA-256 为 `87a2728cb8dc9fe424d624542f6060ec05a1d285ebbec578bb078900e33396b5`。它不是本批从 GGUF 本体提取的模板。B 任务已分别记录原模型 API 与 GGUF API 的模板身份，不能把三份来源说成同一字节；本批只读 B 笔记的对应段，未亲读 B 的全部 API 原件。

## 4. 这些 flags 分别控制什么

以下是所采用的完整参数定义块与必要传递函数，全部属于固定提交。`common_params_parse_ex()`（arg.cpp:762–964）还显示：系统配置、环境变量先于命令行应用；未显式项可能继续受模型元数据影响。正文不能把 README 的初始默认值当作所有运行的最终配置。

| 参数 | 本章可讲的含义及限定 | 固定 arg.cpp 行 |
|---|---|---|
| `-m PATH` | 指定本地模型文件；路径有空格时完整引用。不是 tokenizer 目录，也不是 revision 锁。 | 3030–3037 |
| `-p TEXT` / `-sys TEXT` | 首条 user / system 内容；与聊天模板共同组成输入。 | 1766–1779 |
| `-f FILE` / `--system-prompt-file FILE` | 从文件取对应文本，读取后可移除一个结尾换行；不等于文件内容逐字节成为最终模板前缀。 | 1797–1818 |
| `-st` | 一轮聊天后退出；配非空 `-p` 才不再等待首条输入。 | 1909–1917 |
| `-n 256` | 最多新增 256 个 token；不是 256 字/完整答案保证，也不是总上下文。CLI 默认 -1 不设此上限；不要给本入口套旧 `-n -2` 语义。 | 1654–1664 |
| `-c 2048` | 请求上下文容量；系统、模板、历史与生成都会占位置。默认 0 从模型取得；不等于一定能输出 2048 新 token。 | 1635–1645 |
| `-t 4` / `-tb 4` | 分别设置生成及批次/提示处理线程；省略后者会继承前者。这里的 4 是示例条件，不是最佳线程数。 | 1513–1532 |
| `--device none` | 不选择 GPU 设备；CPU 对照采用此项。设备解析完整函数 1116–1136，none 产生仅 null 终结的列表。 | 2733–2741 |
| `-ngl N` / `-ngl auto` / `-ngl all` | 设置卸载层数/自动/全部，具体设备能力和内存另有条件。`-ngl 0` 不能单独当作绝不使用 GPU 的保证。 | 2783–2801 |
| `--list-devices` | 查看可见后端设备；列出设备不证明模型已在那里执行。 | 2742–2748 |
| `--temp` / `--top-p` / `--top-k` / `--min-p` | 设置采样阶段参数，不关闭 thinking、不保证正确率。 | 2010–2043 |
| `--presence-penalty 1.5` | 有限数值的出现惩罚，与 repeat 乘法项不同。 | 2100–2110 |
| `--repeat-penalty 1.0` | 1 关闭此重复乘法惩罚；不会关闭 presence 惩罚。 | 2086–2099 |
| `--reasoning off` | 将非思考条件传入支持它的聊天模板。 | 3676–3693 |
| `--offline` | 文档规定只用缓存，避免模型获取阶段下载；本批核 flag 定义，未审完整下载路径。它不是禁用回环 HTTP 的开关。 | 3918–3924 |
| `--help` / `--version` | 分别显示本版入口帮助/构建信息；本批仅读定义与控制流，没有调用。 | 1440–1454 |

`common_model_params_to_llama()`（common.cpp:1679–1716）传设备和 GPU 层设置；`common_context_params_to_llama()`（1718–1755）传上下文、两类线程和卸载设置。另读完整 `--no-kv-offload`（arg.cpp:2410–2417）及 `--no-op-offload`（2942–2949）定义：分别关闭 KV 和主机张量操作卸载，不替代 `--device none` 的教学含义。设备实际选择/内存性能的进一步证明依赖构建与运行记录，本批不审所有后端。

`common_init_sampler_from_model()`（common.cpp:1213–1271）全文显示：对部分未显式指定项，可读取 GGUF 的 `general.sampling.*`，显式配置位保护对应用户选项。初始 sampling 默认 min_p=0.05、presence=0、repeat=1、重复历史窗为 64、动态温度范围为 0、Mirostat=0；不应只写温度/top-p/top-k，然后宣称完整复制了另一套引擎的有效采样行为。B 笔记的固定模型卡非思考建议是 0.7/0.8/20/min_p0/presence1.5，params 的 repeat1.0；本批确认本版本 flags 可表达这组数值，推荐值的证据继承 B，而不是 A 新做了质量实验。

### `--temp 0` 可以讲机制，不能替代模型推荐

完整 `common_sampler_init()`（common/sampling.cpp:187–438）建立 sampler 链；默认顺序先经过惩罚、top-k/top-p/min-p 等，再到温度。完整 `llama_sampler_temp_impl()`（src/llama-sampler.cpp:265–291）在温度不大于 0 时保留当前候选中最高 logit，其余置负无穷。完整 `temp_ext_apply()`（2133–2202）表明动态温度范围大于 0 是另一分支。因此在普通默认温度分支中，temp0 表示对**经过此前处理的候选**贪心，不能笼统叫“对模型原始输出无条件 argmax”，也不能承诺不同设备/数值精度逐 token 相同。本章命令采用卡的非思考采样建议，而不是将 temp0 推荐给 Qwen3。

## 5. 一轮什么时候结束

1. **新增量上限：** server-schema.cpp:44–48 定义 `n_predict`；默认值从 CLI 传入。server-context.cpp:1818 设该槽的上限；完整 `n_remaining()/has_budget()`（457–464）及 `process_token()`（1833–1962）处理预算。到上限不证明句子完整；上下文不足和其他停止条件可以更早结束。
2. **词表的 EOG：** `process_token()` 第 1952 行用 `llama_vocab_is_eog()` 判断。common.cpp:1364–1382 的初始化段枚举词表中 EOG，`--ignore-eos` 会向活动 logit bias 加入这些抑制项。不要把 EOG 硬编码成从别的框架抄来的单个 token ID。本批未读取实际 GGUF 词表，不宣布其所有 EOG ID。
3. **反向提示/停止字符串：** `-r` 向 CLI antiprompt 列表追加字符串（arg.cpp:1884–1890）。完整 `find_stopping_strings()`（server-context.cpp:567–596）及 `process_token()` 对完整/部分匹配分别处理，完整停止串从待输出文本去掉，部分匹配先留住不发送。该规则不是 token ID 停止，也不是保证模型生成该字符串。
4. **模板路径的限制：** OAI 转换函数先构造 stop，再追加模板的 `additional_stops`（server-common.cpp:1172–1177、1377–1379）。schema 的 stop handler（487–503）仅在有效 stop 为空时回退 CLI antiprompt。因此不能不加条件地宣称 CLI `-r` 总会与模板停止串合并；这里不提供“给 Qwen3 加 -r 必然生效”的教程命令。
5. **交互退出/中断：** `run()` 完整读到 `/exit`、`/clear`、`/regen` 等；信号处理见 cli.cpp。它们是用户控制流程，与模型自己输出 EOG 不同。

`-c` 是容量边界，`-n` 是新增预算，两者不可互换。默认 `--context-shift` 禁用；其开关定义完整读到，但复杂长会话重排、滑窗与多槽缓存实现不在本次范围。短提示、有限输出的设计仍需将模板和 special tokens 算入实际上下文，不能按中文字数直接扣除。

流式边界也不能当作一个 token 对应一个汉字：`process_token()` 在生成文本 UTF-8 尚不完整时延迟发送；完整 `cli_client::post_sse()`（cli-client.cpp:55–108）把 HTTP 数据片段累积为完整 SSE 行后再解析。网络片段、SSE 事件、模型 token、Unicode 字符属于不同边界。本批不测试终端编码、断连或不同平台字符显示。

## 6. 给 1309 的命令模板

这些是**未执行的命令设计**。先由构建部分得到本固定源码的独立 `llama-cli`，模型路径指向读者另行取得且已经核 SHA 的唯一选定 GGUF。路径、线程值、上下文与输出预算是显式实验条件，不是硬件适配结果。这里不使用 `-hf`，也不将模型名称当作下载版本锁。

Linux shell：

```bash
LLAMA='/absolute/path/to/llama-cli'
MODEL='/absolute/path/to/Qwen3-0.6B-Q8_0.gguf'

"$LLAMA" --version
"$LLAMA" --help

"$LLAMA" -m "$MODEL" --offline --device none \
  -t 4 -tb 4 -c 2048 -n 256 \
  --reasoning off --temp 0.7 --top-p 0.8 --top-k 20 --min-p 0 \
  --presence-penalty 1.5 --repeat-penalty 1.0 \
  -sys '你是一位中文学习助手。请用简短、具体的语言回答。' \
  -p '请用一个生活例子解释，为什么模型文件小不代表回答一定快。' \
  -st
```

PowerShell 使用实构建得到的 exe 路径，避免猜 CMake 的 Release 子目录：

```powershell
$llamaExe = 'C:\absolute\path\llama-cli.exe'
$modelPath = 'C:\absolute\path\Qwen3-0.6B-Q8_0.gguf'

& $llamaExe --version
& $llamaExe --help

$cliArgs = @(
    '-m', $modelPath, '--offline', '--device', 'none',
    '-t', '4', '-tb', '4', '-c', '2048', '-n', '256',
    '--reasoning', 'off', '--temp', '0.7', '--top-p', '0.8',
    '--top-k', '20', '--min-p', '0',
    '--presence-penalty', '1.5', '--repeat-penalty', '1.0',
    '-sys', '你是一位中文学习助手。请用简短、具体的语言回答。',
    '-p', '请用一个生活例子解释，为什么模型文件小不代表回答一定快。',
    '-st'
)
& $llamaExe @cliArgs
```

需要多轮时从同一命令去掉 `-st`；它仍先提交 `-p`，随后等待新输入。若文本含多行或引号，可预先保存 UTF-8 文本，改用 `-f prompt.txt` 和 `--system-prompt-file system.txt`（短名 `-sysf`）；模板仍由模型提供。需要保留字面反斜线时采用 `--no-escape`，不要误把转义后的不同输入视为同一请求。文件读取/参数转义控制流已读，中文 argv/文件路径的真实平台表现未执行验证。

若构建的是包装应用，对应形式为 `llama cli <同一组参数>`；不要在 `llama-cli` 后再添加 `cli` 子命令。本文选独立目标以和根构建设计一致。

**预算记录：** 默认 warmup 开启。完整读到 common.cpp:1511–1547 的 warmup 块：它构造少量特殊 token，调用模型 encode/decode 中适用的路径，然后清缓存、同步、重置性能/采样状态；不是“仅仅设置计时器”。若后续设计要求排除这次模型工作，需显式 `--no-warmup`（arg.cpp:1963–1970）；若保留默认，则真实记录它。此处不把一次 CLI 请求宣称为一次模型前向，也不预填总 decode 次数。

## 7. 错误与未完成边界应怎样写

本版 `cli_context::run()` 第 624 行调用 `generate_completion()` 时不检查它返回的布尔值，第 665 行正常路径返回 0。后者遇 HTTP/SSE 错误可以先报告错误并返回 false。因此 **exit 0 单独不足以证明回答成功生成**；真实实验要同时保存终端错误、实际可见回答与停止情况。这个结论来自静态控制流，未做故障注入；也不推断所有错误都会返回 0。

`-o` 的本地文件在 `init()` 第 175 行用普通 `std::ofstream(path)` 打开，后续逐段写；它不是自动排他、带完整上下文/采样参数的实验报告。设计上应使用新的输出路径，另存引擎与模型身份、命令、实际日志；不能把一次部分输出当完整回答或把旧输出覆盖后称留有完整历史。

本批未做：编译/链接检查；模型/词表加载；模板实际渲染；token ID/输出对照；采样；GPU 设备测试；性能/内存测量；断连/Unicode/路径边界测试；转换器或量化内核审查；远程模型路由、MCP、多模态、speculative 子系统或服务器安全/所有后端审计。下载的邻接文件若只用于 grep 定位或未使用，在台账明确标为未通读，不以取得字节充当研究完成。

## 8. 交接

A-CLI 的必要命令合同与源码范围已闭合；尚未闭合的是运行证据及实际 GGUF 内模板/词表行为，均属于根任务设计中的后续条件，不继续扩源码。根可据此采用独立 `llama-cli`、本地 `-m`、`-sys/-p/-st`、CPU `--device none` 和非思考采样组；实际输出一律待真实记录。本文件不修改已冻结来源，不建立实验，也不操作 Git。
