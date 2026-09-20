# Lab79：只读文件校验辅助脚本作者记录

封版状态：完成一次标准库 unittest，5 项通过。下面保留先于任何本批 unittest 写入的范围约定，实际结果另附。

## 固定目的与范围

只实现 `labs/79-local-deployment/verify_artifact.py`、`artifact.json`、`README.md`、`test_verify_artifact.py`。主任务另负责正文和设备设计。本辅助脚本不联网、不下载、不转换、不加载模型，只对用户提供的本地文件流式计数并计算 SHA-256。固定元数据是官方 Qwen3-0.6B-GGUF@23749fefcc72300e3a2ad315e1317431b06b590a 的 `Qwen3-0.6B-Q8_0.gguf`：639446688 字节、SHA-256 `9465e63a22add5354d9bb4b99e90117043c7124007664907259bd16d043bb031`。该内容身份来自已缓存 HF API，不是本次读取权重算出的值。

## 事前测试预算

只运行一轮标准库 `unittest`，计划 5 个具名测试。每个测试只创建临时目录；测试文件没有 `.gguf` 后缀，使用原创三字节 `b"abc"`，预期 SHA-256 使用已知字面值 `ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad`。不把它叫模型或 GGUF，不创建伪模型头。

1. 函数接收期望大小和哈希，正确值返回实际大小/哈希；复读字节确认输入未变化。
2. 相同输入、正确大小、错误哈希必须拒绝，文件未变化。
3. 相同输入、错误大小、正确哈希必须拒绝，文件未变化。
4. 不存在的文件必须报错，且没有因此创建文件。
5. 直接调用 CLI 的 `main` 函数入口，以缺失路径及短测试文件各一次确认返回非零、成功输出为空；使用正式清单，所以三字节文件只能失败，不能冒称验证真实 Q8_0。复读短文件确认未变化。

五个测试共直接或经 `main` 请求 6 次校验，其中两次缺失路径无法打开；成功打开的 4 次都只读三字节测试文件。另有测试自身复读字节用于确认无写入。无子进程 CLI、help、旧 Lab、真实权重、网络、模型、推理、采样或性能调用。

允许在运行前做标准库 AST/JSON/SHA 静态检查。若唯一测试失败，保留实际失败与范围，先判断实现错误；不静默追加轮次或下载产物。运行环境沿本项目 `.venv/Scripts/python.exe`。README 在测试完成后才写入实际结果。

## 实现与实际检查

`verify_file(path, expected_size=…, expected_sha256=…)` 只以 `rb` 打开文件，每次最多读 1 MiB，统计真正读到的字节并更新 SHA-256；两项匹配才返回身份。期望值可由测试传入小值，CLI 则只读取脚本同目录的固定 `artifact.json`。错误不会写出 `verified`，输入文件从不以写入模式打开。CLI 把缺文件等 OSError、无效配置值或身份不符变成 stderr 提示和退出码 1；参数解析的错误由 argparse 返回非零。

运行前全文静态审读实现与测试，两个 Python 文件通过 `ast.parse`；导入仅标准库及本地校验 helper。固定清单的 repo revision、文件名、大小和 SHA 与已封 API 研究记录逐项相符。没有导入旧 Lab、Torch 或转换代码。测试中临时目录 cleanup 只删除该测试自己创建的短文件，不涉及读者模型路径。

唯一执行命令（项目根目录）：

```text
.venv/Scripts/python.exe -B -X utf8 -m unittest discover -s labs/79-local-deployment -p "test_verify_artifact.py" -v
```

原始输出：

```text
test_cli_failures_are_nonzero_without_success_output (test_verify_artifact.ArtifactVerificationTests.test_cli_failures_are_nonzero_without_success_output) ... ok
test_missing_file_is_not_created (test_verify_artifact.ArtifactVerificationTests.test_missing_file_is_not_created) ... ok
test_valid_identity_and_input_unchanged (test_verify_artifact.ArtifactVerificationTests.test_valid_identity_and_input_unchanged) ... ok
test_wrong_hash_rejected_and_input_unchanged (test_verify_artifact.ArtifactVerificationTests.test_wrong_hash_rejected_and_input_unchanged) ... ok
test_wrong_size_rejected_and_input_unchanged (test_verify_artifact.ArtifactVerificationTests.test_wrong_size_rejected_and_input_unchanged) ... ok

----------------------------------------------------------------------
Ran 5 tests in 0.013s

OK
```

进程退出码 0；工具记录命令墙钟约 0.283 秒，属于辅助脚本测试用时，不是模型或下载性能。5 个测试、6 次校验请求，2 次缺失路径未能打开；4 次成功打开的是三字节文本。正确函数调用 1 次；错误大小、错误哈希均拒绝；CLI `main` 仅实测两种失败路径，未用假文件制造固定大模型校验成功。测试断言还复读确认内容不变。没有单独运行 CLI/help/verify，没有重跑测试。`-B` 禁止创建本地 Python 字节码缓存。

之后只更新 README 的实际测试状态和这份记录，未改已测 Python 源码或固定清单。

## 没有证明的事

本批未下载或读取真实 GGUF，未验证其文件 header、模板、tensor 类型、引擎兼容、模型质量、设备可运行性或性能。没有多平台运行、网络路径、文件并发修改、大文件压力和权限故障矩阵测试。只读字节校验不保证文件后来不会被改写；README 要求校验时停止写入，之后变化再核对。校验清单来源的信任与待验字节匹配是两件事，脚本不能补齐发布者未给出的精确转换链。

本工具可供根任务接入正文。脚本不替用户下载或更名；`.part` 到正式名的操作留给读者确认校验成功后手工完成。无 Git、无发布操作。

## 交接身份

实际测试解释器：Python `3.12.10 (tags/v3.12.10:0cc8128, Apr 8 2025, 12:21:36) [MSC v.1943 64 bit (AMD64)]`。这只属于维护执行记录，正文和 README 不据此声称跨平台实测。

| 文件 | 字节 | SHA-256 |
|---|---:|---|
| `labs/79-local-deployment/verify_artifact.py` | 2,928 | `ecd667a3c15d50b889d62dce6bfb8f2dd4ef6e3743a8c9b6740ab628efadaf49` |
| `labs/79-local-deployment/artifact.json` | 1,160 | `38bfd0581d15037c9923c66fd866505e6d561e9af51fdd4015016198fb0ab88e` |
| `labs/79-local-deployment/README.md` | 3,299 | `2bd754a704780dcec030e81e7da64daadceca0f47a1ef6f1ba14686411ddf731` |
| `labs/79-local-deployment/test_verify_artifact.py` | 2,569 | `0c91eb86f4907f620d3a86bf673d5521c230bf5dac9a48406f0d8108e4c1ac9e` |

目录最终只有上述四文件，无 results、GGUF、模型文件或 pycache。作者交接到此停止；本记录自己的 SHA 由交接消息提供，不在自身内容中循环引用。
