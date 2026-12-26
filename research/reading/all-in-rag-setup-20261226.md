# 目录里有图，课文能找到吗

2026-12-26。给 [Datawhale 的 all-in-rag](https://github.com/datawhalechina/all-in-rag/blob/583a61b09869bc3afc4552289171f6ec188f2c76/README.md) 补第一章和项目说明的图像记录。原表里这批有 60 个文件位置，按 Git 文件内容分成 41 组。我看了每组的一份代表图，又把文件位置和正文的引用逐一对回。这里有两个恰好相等的数，含义不同。

| 要核的问题 | 结果 |
| --- | --- |
| 同一图存了几处 | 41 份不同内容，另 19 处与其中一份相同。复用按固定提交里的文件标识和长度确认，没有把外观相似的 PNG 和 WebP 混为一份。 |
| 原表记录过正文引用吗 | 41 个位置有引用，可对回 49 处原文。另 19 个位置没有直接引用记录，其中有 14 个英文准备课的同图副本、3 张命令行帮助或安装图、根目录的标志和一张群入口图。 |

## 在纸上走一遍路径

[英文准备课第 14 行](https://github.com/datawhalechina/all-in-rag/blob/583a61b09869bc3afc4552289171f6ec188f2c76/docs/en/chapter1/02_preparation.md#L14)从 `docs/en/chapter1/` 出发，先走到上一级，再找 `images/1_2_1.webp`。按这个写法会去 `docs/en/images/`，固定目录里存图的位置却是 `docs/en/chapter1/images/`。同一文件也在中文版第一章里，[中文第 43 行](https://github.com/datawhalechina/all-in-rag/blob/583a61b09869bc3afc4552289171f6ec188f2c76/docs/chapter1/02_preparation.md#L43)从当前目录往下找，能对上。

在英文这份 Markdown 中，14 处写法都有上面的差异。[第 293 行](https://github.com/datawhalechina/all-in-rag/blob/583a61b09869bc3afc4552289171f6ec188f2c76/docs/en/chapter1/02_preparation.md#L293)另指向一个不存在的文件。[第 302 至 330 行](https://github.com/datawhalechina/all-in-rag/blob/583a61b09869bc3afc4552289171f6ec188f2c76/docs/en/chapter1/02_preparation.md#L302-L330)还有 10 个图位只给目录，连安装完成那一步也没有文件名。这里核的是固定仓库内按文档目录解析的结果，未测试上游网站是否另做路径重写。不能只靠替代文字，把十个空位自动配到九幅安装图上。

## 看图时另记下的三点

1. [空闲时间](https://github.com/datawhalechina/all-in-rag/blob/583a61b09869bc3afc4552289171f6ec188f2c76/docs/chapter1/02_preparation.md#L92-L95)那一页圈出的是分钟数和保存按钮。读者可能把小标题理解成查询剩余额度，图上没有显示余额。
2. [选择安装位置](https://github.com/datawhalechina/all-in-rag/blob/583a61b09869bc3afc4552289171f6ec188f2c76/docs/chapter1/02_preparation.md#L359-L365)与[配置搜索路径](https://github.com/datawhalechina/all-in-rag/blob/583a61b09869bc3afc4552289171f6ec188f2c76/docs/chapter1/02_preparation.md#L385-L395)两张图里的安装根目录不同。后文确实写了条件。假设实际安装在 `E:\tools\conda`，那么要找的 Scripts 子目录也从这个位置往下走。只抄后图会换掉根目录。另一张环境变量截图只遮盖了前景的一部分，背景仍可见疑似凭据。没有转录、尝试使用或保存这些值到教材。
3. [项目一](https://github.com/datawhalechina/all-in-rag/blob/583a61b09869bc3afc4552289171f6ec188f2c76/README.md#L172-L180)的日志截图同时包含 GPU 组件加载失败和检索器准备完成两条消息。图上的 323 份文档、1,764 块属于那一次显示。与[另一轮分块检查](all-in-rag-food-20261214.md)比较时，还须对齐加载方式和分块规则。另一张配有图检索说明的首页只显示快捷问题和推荐卡，单看图无法追踪一条检索结果经过哪些实体。

## 复核和范围

[逐图笔记](all-in-rag-setup-20261226.jsonl)沿用系统媒体表的行号。[清单](../manifests/all-in-rag-setup-20261226.json)保存图的代表位置、原文件标识、来源文档、直接引用和英文页逐行结果。3 个 SVG 用 Playwright 在本机空白页中作为图像载入，禁止页面联网，按原尺寸查看两幅流程与选型图，并查看标志。光栅图按原图或等比缩览观察，核主要文字、连线和界面选择。没有逐字核对缩略图背景小字，没有解码群入口，没有申请密钥、创建云环境、安装图中的软件或执行上游指令。

[程序](all-in-rag-setup-20261226.py)读取本地应用数据目录下 `llm-from-zero/.references` 中的固定原件和八份文档。首次在仓库根目录运行 `python -B -X utf8 research/reading/all-in-rag-setup-20261226.py <playwright-cli.js 的路径>` 渲染三图。已有本次渲染目录时省去最后一个参数重核原件与记录。本次先单独执行程序内的渲染函数，再执行检查。来源 README 标 CC BY-NC-SA 4.0，图像与上游缓存均留在仓库外。

这次从[原第 68 表](all-in-rag-food-20261214.md)另起复查。原第 69、70 表已经登记这 60 个位置。这里没有增加教程通读数，也没有把相同对象的旧记录自动升级。

统计范围见[六批复查与原 79 表的逐行对照](systems-media-repeat-20261226.md)。本批清单的 progress 从原第 68 表起算，只用于还原复查过程。
