# Lab63 优化模式入口修复独立复核

2026-09-20。仅审查优化模式保护与历史来源兼容这一补丁。结论：当前两入口修复了原实现审校 I1 指出的条件性问题；历史 driver 兼容范围精确，原 report/context 与旧源归档身份正确。未发现本补丁的实质问题。原问题不否定已保存的普通执行结果，也没有证据表明首次正式运行启用了优化模式。

## 实际读取与执行范围

全文读取 `verifier-course-optimization-fix-plan.md` 1–9 行、`verifier-course-optimization-fix-results.json` 1–41 行、当前 `run_lab.py` 1–127 行与 `verify_saved.py` 1–55 行。使用只读文本 diff 比较两份当前源码和 `labs/63-answer-verifiers/archived-source/cpu-formal-v1/` 中的对应旧源；旧版全文已在前一轮实现审查读过。本轮对补丁、归档、三项未改生成依赖及原 report/context 计算 SHA-256。

**本轮没有导入或执行任一 Lab63 模块，没有重放 36 例，没有执行正常/优化模式 CLI，没有新数值、随机采样、故障注入、模型/API或训练。** 实际工具行为只有文件读取、文本差异、身份计算及新审校记录写入。未修改旧独立记录、设计、源码、原产物或 Git。

## 模块保护的位置与行为

两个当前模块的第 2–3 行都使用普通语句：`if not __debug__: raise RuntimeError(...)`，不是会被优化器一起移除的 `assert`。

- `run_lab.py:2–3` 在第 5 行第一个 import、14 行 checker 导入以及 96 行输出目录创建之前。
- `verify_saved.py:2–3` 在第 5 行第一个 import、9 行 run_lab 导入以及 36 行原报告读取之前。
- Python 优化模式使 `__debug__` 为假，入口会先抛异常，无法进入依赖 assert 的 evaluate/保存核验或打印通过。直接导入当前 run_lab 时也会经过同一模块级保护。

旧 driver 与新 driver 的文本差异只有这三行保护，没有改 evaluate、案例输入、结果写入、计数、异常保存或数学比较。验证器的其它差异限于同样的保护、历史生成来源核对函数及输出 `generation_match`，未改变原 results/context 重建比较。

归档源码仍保留旧字节和旧行为，这是历史证据，不应作为受修复的现行入口运行。本复核不把保留归档理解为还要修改所有历史代码。

## 精确历史白名单与其余来源

`verify_saved.py:12–27` 的逻辑有两条明确路径：

1. 记录的完整来源列表等于当前固定 SOURCE_PATHS 的真实身份列表，按当前版本接受。
2. 否则，唯一允许的历史替换是 `labs/63-answer-verifiers/run_lab.py`、5644 字节、SHA `7818b72689bdd236811f957d3e2704666c9d2ed5bf478fecb496dab4b85bd6c5`。从固定的 `archived-source/cpu-formal-v1/run_lab.py` 读取真实字节，先核大小与 SHA，再把当前清单中对应 driver 行替换为这条已知历史行；记录列表必须与这一完整 legacy 列表相等。

这里没有“报告自报哪个 SHA 就接受哪个归档”的宽松映射。历史报告中的路径仍须是已知原路径，归档的读取路径由代码固定；归档路径不同于原生成路径，因此核其原字节大小/SHA是正确的。列表全等还保留顺序、完整性及其它字段要求，不能缺项、增项或用未知 driver 行蒙混。

checker、fixture、design 三行完全取当前真实身份，未被历史分支替换。本轮三项当前字节/SHA均与首次报告绑定相同；任何一项变化都不能仅凭旧 driver 白名单自动放行。当前 driver 身份没有伪写回首次报告，验证器身份仍在独立审计输出的 `verification_tool` 中。

`verify_saved.py:37–46` 保留 schema、scope、results 和独立 context 核对；这些断言现在受模块级非 assert guard 保护。结果/来源核对语义依然是固定实现重放与身份一致性，不是新数学证明或模型评估。

## 已保存修复结果的证据范围

本轮读到的结果文件记录：

- 一次正常保存重放通过，`generation_match=known_cpu_formal_v1_driver_archive`，重放 36 例，工具 SHA 与本轮当前验证器相符。
- 两个优化模式 CLI 均 exit code 1，stdout 为空，stderr 指向各模块第 3 行的 RuntimeError。
- `probe_output_directory_created=false`；原报告前后 SHA 相同；新增检查器调用 36 次来自正常保存重放，优化模式调用为 0；模型与训练均为 0。

以上是 root 保存的执行证据，不是本代理再次运行得到。两个 traceback 在模块第 3 行退出与源码位置相互支持，因此 0 新优化模式检查器调用、在目录前拒绝的解释合理。本轮没有单独探测目录存在性，也没有扩大为 `-OO`、环境变量矩阵、篡改白名单或存储故障测试。计划没有新正式运行，现有原 report/context 的身份也未变；不能把一次保存重放算作新的正式候选实验。

## 身份核对

以下大小与 SHA 均由本轮只读命令获得。归档两旧源分别匹配前轮审阅的原版本；report/context 匹配前轮保存身份。

| 文件 | 字节 | SHA-256 |
| --- | ---: | --- |
| `research/reading/verifier-course-optimization-fix-plan.md` | 1248 | `1558d9617cc7d7e5f2ac947e2627e8faf2365a57b0ac8e1b0c6b2d05b0ce7a3e` |
| `research/reading/verifier-course-optimization-fix-results.json` | 1970 | `75b5033b9a9fd0c40929f842724aaf8b610d90764c8b7e8c43624f8efcaa4c1e` |
| `labs/63-answer-verifiers/run_lab.py` | 5757 | `aa6ffb926a5728586219dea19aedd26abb6adba077c4b0a960290115a45c7d35` |
| `labs/63-answer-verifiers/verify_saved.py` | 2579 | `b4bd96a70307d368ae97cefb93bf3e878f2e08ef308572e301f6bef537f1298e` |
| `labs/63-answer-verifiers/archived-source/cpu-formal-v1/run_lab.py` | 5644 | `7818b72689bdd236811f957d3e2704666c9d2ed5bf478fecb496dab4b85bd6c5` |
| `labs/63-answer-verifiers/archived-source/cpu-formal-v1/verify_saved.py` | 1510 | `9b2f22c612841e0e50939a76179b1464767a8ccd1e6b76bd4c2aa8910e5ea647` |
| `labs/63-answer-verifiers/checker.py` | 3901 | `e1349e4d6468477fb02589db7c3dc0db73c8bd9a46362964b54f9b39f4470bff` |
| `labs/63-answer-verifiers/fixtures.json` | 8660 | `0abd10d66f9a77b19fbbda6b29ce385e57eb39bc8b744c33dd46aae7a83abfde` |
| `research/reading/verifier-course-design.md` | 7021 | `aa684530717af234cc559b1edfba0949c0562ea2320450574405c3330618aa74` |
| `labs/63-answer-verifiers/outputs/cpu-formal-v1/report.json` | 25991 | `7191df5ce88d5a1ba3049067463699dcf26f1960270db3fadbec03cd5f93a2f9` |
| `labs/63-answer-verifiers/outputs/cpu-formal-v1/context.json` | 972 | `423b951ce2437cc5255adf90943fe5163620e8fafcf75f74bd8e2f99268b8a37` |

原 I1 在本次补丁范围内已解决。此次只新增本记录，既有独立实现审校保留其原时点结论；解析器其它行为、36 例数学结果、完整正文/网站不在本次窄复核中重审。
