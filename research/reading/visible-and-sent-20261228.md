# 屏幕上的内容、提交的字段和下一步状态

2026-12-28。原始屏幕、作者说明、脚本和本书实验分开核对。沿用 [29 仓固定范围](datawhale-scope-20261227.md)中的提交。只保留[逐文件观察](visible-and-sent-20261228.jsonl)，未打包上游图片、程序或用户数据。

## 从两个窗口找请求的边界

[第十五章图 4](https://github.com/datawhalechina/hello-agents/blob/b4aca1af44b7a492b4bfdec5aa100d556c65db54/docs/images/15-figures/15-4.png)的对话区右边有滚动条。能看到上一条回复、关于项目的提问和本次回复。上方一行被窗口裁掉，只剩部分笔画。现在若把窗口关掉再打开，能否根据空白屏幕判断系统忘了上一轮？

1. [显示脚本](https://github.com/datawhalechina/hello-agents/blob/b4aca1af44b7a492b4bfdec5aa100d556c65db54/code/chapter15/Helloagents-AI-Town/helloagents-ai-town/scripts/dialogue_ui.gd#L84-L109)第 97 行清除原显示。第 180 行也有一次清除，却发生在收到回复之后，随后会把前面的行写回。单独查找清屏函数不能解释这两处操作。
2. [请求脚本](https://github.com/datawhalechina/hello-agents/blob/b4aca1af44b7a492b4bfdec5aa100d556c65db54/code/chapter15/Helloagents-AI-Town/helloagents-ai-town/scripts/api_client.gd#L33-L53)把接收角色名和当前消息序列化成一个对象。和[请求类型](https://github.com/datawhalechina/hello-agents/blob/b4aca1af44b7a492b4bfdec5aa100d556c65db54/code/chapter15/Helloagents-AI-Town/backend/models.py#L7-L18)、[接口入口](https://github.com/datawhalechina/hello-agents/blob/b4aca1af44b7a492b4bfdec5aa100d556c65db54/code/chapter15/Helloagents-AI-Town/backend/main.py#L104-L128)对照，两个值都能找到。发送时没有把整个窗口文字放进这份 JSON。
3. [服务端管理器](https://github.com/datawhalechina/hello-agents/blob/b4aca1af44b7a492b4bfdec5aa100d556c65db54/code/chapter15/Helloagents-AI-Town/backend/agents.py#L170-L255)能在收到消息后另外查找记忆，按时间和文字组装片段，再调用代理。一次对话里，用户和角色的发言分别写入两条工作记忆。检索上限 5 是记录数的参数，不能直接当成 5 轮完整问答。模拟回复还可以在这条路径前返回。成功字段、屏幕回复都不能单独证明推理发生过。

这次静态跟到代理调用的入参。没有启动应用或服务，未取得实际模型请求。配套的[学习卡实验](../first-edition-review/message-visibility-20261228.md)使用本书原有的独立输入和程序，检查组装出的完整消息，未移植上游场景。

## 浏览器第一站与服务所在机器

[端口映射说明](https://github.com/datawhalechina/self-llm/blob/e0fe14a35123f5cab6d32cb9e716b571bf0994cf/models/General-Setting/02-AutoDL开放端口.md)和[原图](https://github.com/datawhalechina/self-llm/blob/e0fe14a35123f5cab6d32cb9e716b571bf0994cf/models/General-Setting/pic/端口映射.png)用相同的数值表示两端的端口。图中浏览器访问 localhost。转发参数的目标使用回环地址，本地入口没有显式写绑定地址，另有小写 g 选项。[OpenSSH 手册](https://man.openbsd.org/ssh.1#L)将本地监听和从另一台机器发起的连接分开说明。[小写 g](https://man.openbsd.org/ssh.1#g)与[客户端 GatewayPorts](https://man.openbsd.org/ssh_config.5#GatewayPorts)涉及其他主机能否连接本地转发端口。不能只凭访问地址下结论，也未实测截图设备的实际可达性。遮挡区域、账号及当前平台规则均不作推断。

[第 1310 课](../../docs/zh-cn/course/13-inference-deployment/model-service.md)将两端的端口分别设为 18000 和 8000，便于沿箭头区分两次连接。对照时用 OpenSSH_for_Windows_9.5p2、[大写 G](https://man.openbsd.org/ssh.1#G)只输出配置，禁用配置文件，使用保留的无效域名和两处显式回环地址。实际输出中相应两项为 `gatewayports no` 和 `localforward [127.0.0.1]:18000 [127.0.0.1]:8000`。未连接主机、开端口或复制图中启动命令。手册以本次读到的选项说明为准。ssh.1、ssh_config.5 两份响应正文的 SHA-256 依次为 `1b891a7e2dd35a50c33496487ca7985835d41584a2e4144517a4da200f095389`、`6647c24e6ab7a46c0e8779e9aeeb126b04e2bfd99ec1f9d45af67cb4a3fa0acc`。

## 两个页面完成的是两件事

[云平台图示](https://github.com/datawhalechina/hello-gpu/blob/9abf09618682c9c65ad5dfe288ceb9fa06a8e315/docs/cloud/amd-radeon-cloud/images/03-convert.png)有六个大号步骤。[同版文字](https://github.com/datawhalechina/hello-gpu/blob/9abf09618682c9c65ad5dfe288ceb9fa06a8e315/docs/cloud/amd-radeon-cloud/index.md#L111-L138)将过程拆为九步。图中第 3 步包括拿到链接与去另一个平台，文字第 4、5 步分开。图中第 6 步是另一端的提交入口。下方历史栏能支持一笔积分兑换记录，无法据此证明另一端已入账，更无法证明 GPU 实际运行的时长。没有还原缩略图细字，没有登录、兑换或使用云服务。活动条件不作为本书的价格或时长依据。

## 和旧阅读记录逐项相连

[程序](visible-and-sent-20261228.py)从原清单中仅有部分记录的 15 条路径起步，逐一核了 45 个旧行号、固定提交、文件长度、Git 文件标识和原件 SHA-256。把后续材料的文件名、位置和摘要放到[对照表](../manifests/visible-and-sent-20261228.json)。其中第 9 章关系图另有[边的补查](rag-step-joins-20261228.md)。脚本中的状态不升格。

| 文件组 | 路径数 | 后续记录能证明的范围 |
| --- | ---: | --- |
| all-in-rag | 4 | [原图、箭头与分帧](rag-arrows-20261227.md)，仍保留重叠和装饰细字的限制 |
| base-llm | 1 | [600 页阅读范围](language-base-pdf-final-scope.md)和[裁切处复查](base-crop-zero-20261226.md)，不补写黑图或裁切内容 |
| diy-llm | 2 | [依赖和引用](diy-recorded-edges-20261228.md)与[词表输入](diy-byte-coverage-20261228.md)，程序遍历与逐字人工阅读分列 |
| hello-agents | 2 | [表单](gaia-form-20261228.md)和本次对话图，脚本不能恢复画面外文字 |
| hello-gpu | 1 | 本次的操作界面与同版文字 |
| self-llm | 3 | [两幅模型路径图](baichuan-paths-20261228.md)与本次端口图 |
| zero-to-sglang | 2 | [补做的实时播放](sglang-playback-20261226.md)，受抽帧时间和实际显示画面限制 |

在保留固定上游快照的作者库运行 `python -B -X utf8 research/reading/visible-and-sent-20261228.py`。它还会静态核上文的两个请求字段、检索参数、两处记忆写入与三张原图尺寸。这里没有将旧图重新登记为新增通读，没有重读整本 PDF，也没有补齐[课外原件](foundations-external-access.md)。
