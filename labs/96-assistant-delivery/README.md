# Lab96：交付一个能排错的课程学习助手

这是1514配套实验的制作目录。147份原输入保留。现已实现开发阶段的共用运行层、源码CLI、固定本地vLLM协议、恢复/容量控制、HTTP队列与Vue页面。同源码采用核心29/网络38/进程12/状态12/前台21共112个案例通过，另19项补充检查；两视口实际提问/来源/保存/修改/刷新重连已查。真实模型调用0。现有独立开发包完成P01/P02/P05作者侧构建/安装/CLI/坏Schema步骤；尚未完成其余5项产品检查、独立复核和1514正文，不把当前源码结果当成完整交付。

完成后，读者应能安装独立发行包，通过CLI或本地Vue页面提出新的课程问题，查看真实检索原文、请求阶段和生成/核查状态，保存笔记，再重新打开查看同一任务。默认原文摘录不需要模型、API密钥或GPU。明确选择本地模型生成时，才使用已配置的固定接口；固定响应重放用于教学回归，始终标明来源。

- 合同与行为：CONTRACT.md、HTTP.md、PERSISTENCE.md。
- 将随安装包提供的Schema、原创课程资料和算法参数：src/llm_study_assistant/schemas与data。
- 作者回归输入：fixtures；不能被普通运行层读取以查表回答。
- 来源与改造说明：SOURCES.md。上游快照不随包分发。
- 进度及尚缺项：research/application-delivery-progress.md（仓库根下）。

源码运行方式见IMPLEMENTATION.md；当前HTTP/界面实查、驱动失败与剩余范围见HTTP-AND-UI.md。147冻结文件的设计文字保留；修订身份见input-amendment-v2/v3/v4.json。安装身份与首次失败见DISTRIBUTION.md；现剩P03/P04/P06/P07/P08。原N29、容量和浏览器驱动失败保留，不改标通过。

## 试运行已检查的开发包

在本实验目录使用Python3.13、新建独立环境。下面采用v3归档；前两份归档保留失败证据，不作为当前安装入口。整体产品验收仍未结束。

```powershell
python -m venv .reader-env
.\.reader-env\Scripts\python.exe -m pip install .\results\release-build-v3\llm_study_assistant-0.1.0.dev1-py3-none-any.whl
.\.reader-env\Scripts\llm-study.exe doctor --workspace .\my-study --json
.\.reader-env\Scripts\llm-study.exe init --workspace .\my-study
.\.reader-env\Scripts\llm-study.exe serve --workspace .\my-study
```

已有工作库不要再次init。按终端给出的本次地址打开页面，粘贴令牌；默认原文摘录不调用模型。Ctrl+C结束服务。当前安装版已验证CLI、资源与诊断；完整安装版网页验收继续进行，具体已执行/未执行范围见DISTRIBUTION.md。
