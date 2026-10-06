# Lab96：交付一个能排错的课程学习助手

配套课程：[《把整个助手交付成一个能排错的程序》](../../docs/zh-cn/course/15-applications/delivering-a-debuggable-assistant.md)；[运行入口](src/llm_study_assistant/cli.py)。

这是《零基础入门大模型》1514的配套开发目录。可以安装独立Python包，通过命令行或本地Vue页面提出课程问题，查看原文、实际阶段和候选，再单独保存笔记与回执。默认原文摘录不需要模型、密钥或GPU。

目前8项产品输入已有作者侧执行证据；基础112案例保留各自源码身份。1514正文已接入书站并通过限定构建/网页检查，独立审阅仍待，不能把私有备份或作者检查当成完整首版验收。模型与真实分词器调用0；协议替身中的token IDs/usage/回答均为作者输入。

## 开始使用

当前候选归档在`results/release-build-v6/`；其运行成员须与经过安装和网页检查的v5清单逐字节一致，身份以构建及接收报告为准。在本实验目录、Python 3.12或更新版本下，可用PowerShell创建读者环境：

```powershell
python -m venv .reader-env
.\.reader-env\Scripts\python.exe -m pip install .\results\release-build-v6\llm_study_assistant-0.1.0.dev1-py3-none-any.whl
.\.reader-env\Scripts\llm-study.exe doctor --workspace .\my-study --json
.\.reader-env\Scripts\llm-study.exe init --workspace .\my-study
.\.reader-env\Scripts\llm-study.exe serve --workspace .\my-study
```

已有工作库不要再次init。打开启动终端给出的地址，粘贴本次令牌。页面刷新需要重新连接；终端Ctrl+C结束服务。完整操作、源码重建与排错见[INSTALL.md](INSTALL.md)。

## 找到过程与依据

- [PRODUCT-CHECKS.md](PRODUCT-CHECKS.md)：安装版键盘/两视口、CLI联动、撤权、取消、缺资产与首次失败；不把受控协议响应算模型质量。
- [DISTRIBUTION.md](DISTRIBUTION.md)、[HTTP-AND-UI.md](HTTP-AND-UI.md)、[STATE-AND-LIMITS.md](STATE-AND-LIMITS.md)：分阶段身份、实际范围及历史失败。
- [CONTRACT.md](CONTRACT.md)、[HTTP.md](HTTP.md)、[PERSISTENCE.md](PERSISTENCE.md)、[CLI.md](CLI.md)：冻结输入时的合同。其“未实现”文字保留历史状态，实际进度以上述记录为准。
- `src/llm_study_assistant/schemas`与`data`：对象Schema、原创课程材料及算法参数；`fixtures`是作者检查输入，不供普通查询查表回答。
- `input-freeze.json`锁定原147文件；`input-amendment-v2/v3/v4.json`保留测试期限、分层容量及只读笔记来源入口的明确修订。
- [SOURCES.md](SOURCES.md)、[ui/SOURCES.md](ui/SOURCES.md)、包内`licenses`：来源、原许可与修改说明。上游快照和模型权重不随包分发。
- [MODEL-DESIGN.md](MODEL-DESIGN.md)：CPU至多GPU的完整实验设计。此处没有把未执行计划写成实测结果。
