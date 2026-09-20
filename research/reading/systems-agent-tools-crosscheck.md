# Agent 工具经验文的管道语义核查

日期：2026-09-19。范围：Extra09 第三章管道失败例，固定提交 b4aca1af44b7a492b4bfdec5aa100d556c65db54。未运行上游代码。

[GNU Bash 手册 Pipelines](https://www.gnu.org/software/bash/manual/html_node/Pipelines.html) 直接打开超时，随后搜索结果返回完整 3.2.3 节文本，全文阅读该节；没有阅读整本 Bash 手册。普通 `|` 连接标准输出，`|&`（等价 `2>&1 |`）才合并错误流。默认状态取最后一个命令；`pipefail` 开启后返回最右侧非零状态。

因此文中 `rg ... | grep ... | sed ...` 的 stderr 不会仅因普通管道就被 grep 过滤。可能原因还包括封装层忽略 stderr 或末级状态掩盖上游失败，需要检查实际 ToolRunner。本次仅核对语言规范，没有作者运行日志或源码证据支持具体根因。教程可以教同时保留 stdout、stderr、各级退出状态与 cwd，而不能写成 shell 管道天生不可诊断。
