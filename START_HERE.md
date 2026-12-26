# 从这里开始

第一次读这本书，可以打开[第一课](docs/zh-cn/course/01-understanding-models/model-parameters-training.md)。想先跑一段代码，请跟着[仓库首页](README.md)下载前四个实验的小包。已经在读，可以从[实验目录](docs/zh-cn/labs/index.md)按编号查找。

## 换机交接记录

以下说明保留了上次迁移到新电脑时的目录结构和进度。第 1502 课是当时的停点。后续章节和实验见[现行交接记录](HANDOFF.md)。普通读者不需要迁移包、制作账号或任务记录。

这是《零基础入门大模型》的工作交接包。用户已明确要求：**完成1502后停止，在新电脑继续原来的Goal目标。** 这次迁移没有结束总目标，也没有公开半成品。

1. 将ZIP解压到本地，包内顶层文件夹为 `llm-handoff`。Windows建议解压到 `C:\work` 这样的短路径，避免原始资料嵌套目录触发解压工具的路径长度限制。用新版Codex打开解压后的 **`llm-handoff/project`目录**，它包含完整Git项目与研究快照。
2. 打开同目录的 `CONTINUE_PROMPT.txt`，把全文作为新电脑Codex的第一条消息发送。它会要求先读 `HANDOFF.md` 和 `AGENTS.md`，再恢复目标。
3. 在新电脑登录自己的Codex与GitHub账户。仓库是 `DocJlm/llm-from-zero`，仍为私有；无需重新确认写作或逐批push的授权。

正文、教学代码、已有实验产物、研究台账、原文快照和任务记录都在包中。新电脑不必重新询问课程范围，也不必把已经读完的资料或已通过的旧实验全部重做。

## 目录说明

| 位置 | 用途 |
|---|---|
| `project/` | 可直接打开的Git项目，含`.git`与当时的工作版本 |
| `project/.references/` | 本地原始资料快照；继续保持Git忽略，不能push |
| `HANDOFF.md` | 工作停点、已经完成的检查、下一步与完整目标约束 |
| `CONTINUE_PROMPT.txt` | 给新电脑Codex的完整续接指令 |
| `task-records/` | 本任务和子任务的可见对话、工具记录及目标快照 |
| `MANIFEST.json` | 包内文件字节数、SHA-256和具体Git提交 |
| ZIP旁的`.verification.json`与`.sha256` | 本次打包检查结果及整个ZIP校验值 |

`task-records`是结构化导出，不是一个经官方保证可导入侧栏的ZIP格式。已经核到的官方资料支持本地历史恢复与已连接设备间handoff，但没有确认任意ZIP可直接导入桌面侧栏。因此本包采用“打开项目＋发送续接指令”的确定工作入口；旧记录留作追溯，不覆盖新电脑的Codex数据库或其他对话。

需要保留同一条原生对话时，可另按官方[设备间handoff](https://learn.chatgpt.com/docs/remote-connections#hand-off-a-chat-between-hosts)操作；这需要先连接目标电脑并保存相同仓库项目。本次没有建立新电脑连接，也没有执行该迁移。参考：[CLI历史恢复](https://learn.chatgpt.com/docs/codex/cli)、[会话记录位置](https://learn.chatgpt.com/docs/reference/troubleshooting)。

## 依赖在新电脑重新安装

项目的Node版本范围以 `project/package.json` 为准：`^20.19.0 || >=22.12.0`。在项目根目录运行 `npm ci`，本地阅读用 `npm run dev`。只有需要重新构建时才运行 `npm run build`；这不是要求重跑全部实验。

Python虚拟环境、node_modules、下载的模型权重、构建缓存和登录凭据没有复制。各Lab使用自己的README与锁定依赖；先安装要继续的那一部分。旧机器的盘符、用户名、PID、端口占用和临时运行会话都不能直接沿用。

请保留ZIP原件和旁边的SHA文件；无需把任务记录或整个交接ZIP上传到公开GitHub。
