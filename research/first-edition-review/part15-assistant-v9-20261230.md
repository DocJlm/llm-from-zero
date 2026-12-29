# Lab96 在当前读者包里保存一条笔记

2026-12-30，核私有作者库 `98b85f7b64967f3dc44f05bf949aa3cee39cbe6e` 的 `assistant-workbook.zip`。旧的 `part15-installed-assistant.json` 指向 release-build-v7。当前读者包 START.txt 指明 v9，两次构建沿用相同开发版本号。本次按完整摘要区分，未复用旧安装记录。见[本次结果](./part15-assistant-v9-20261230.json)。

1. 从 Git 取 ZIP，核下载清单和包内 CRC。对 wheel 的全部 64 行 RECORD 依次核文件集合、长度和 SHA-256，RECORD 自身按格式无自摘要。程序目录 47 个文件与随包源码中的对应文件逐字节相同。未从源码重新构建。
2. 用 Python 3.13.7 在临时目录创建不带 pip 的虚拟环境，外部 pip 离线安装这个 wheel，使用已有 CPU 环境中的依赖，jsonschema 为 4.26.0。安装后再核 47 个文件。未执行联网安装。
3. 初始化前检查工作库尚不存在，初始化后重复执行得到 workspace_exists。doctor 报 ready，包内清单摘要相符。随后创建 delivery-reading 任务，原样执行固定版本第 1514 课 8.1 节中含 `$saveInput` 的 PowerShell 块，使用实际返回的草稿编号。
4. 按 delivery-cli-save 查询回执。结果为 committed，笔记 delivery-cli-note 的修订为 1，标题和注释与输入相符。用同一份保存输入重放，得到相同回执。改标题沿用原操作号得到 operation_conflict，再查原回执与笔记都没有改变。
5. 此次只检查安装包和命令行。未启动网页服务，未调用模型，未把命令行结果外推为页面验收。临时环境、工作库与草稿均已释放。

在已有上述依赖且可调用 pwsh 的 Windows CPU 环境运行以下[程序](./part15-assistant-v9-20261230.py)可复核。

```powershell
python -B -X utf8 research/first-edition-review/part15-assistant-v9-20261230.py
```
