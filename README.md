# 零基础入门大模型

一套从零编程、零 AI 基础出发的中文教程，逐步讲到模型训练、现代架构、后训练、推理与研究实践。

**当前处于制作阶段。这个私有仓库用于持续备份进度，尚未完成首版验收。** 仓库公开和 GitHub Pages 上线将在整套内容与网站验收完成后进行。

2026 年 12 月 14 日的[本地双站复核](research/first-edition-review/routes.md)覆盖 549 篇内容和 7 个导航页。17 编主线共 180 课，另有 103 篇模型专题、150 篇论文与博客带读、115 个实验页面和 1 篇资源指南。可以从[第一编](docs/zh-cn/course/01-understanding-models/)开始，或沿着 [Qwen3 原文带读](docs/zh-cn/papers/qwen3.md)进入[配套实验](docs/zh-cn/labs/qwen3.md)。

[逐编审校](research/first-edition-review/README.md)记录各版检查范围，[实验包来源与许可查找表](docs/public/notices/experiment-packages.txt)列出配套材料。[系统方向媒体复核](research/reading/systems-media-reconciliation-20261214.md)另列同图映射、局部查看和未听核项目。[附件与 Notebook 复核](research/reading/systems-supplements-audit-20261214.md)区分正文阅读、文件结构和只核清单的位置。全书审校、资料核对和发布检查仍在进行，最近的进度见[交接记录](HANDOFF.md)。研究和实验目录也包含在写草稿。

easy-vibe 是中文讲解方式和网站展现形式的参考。本书的课程内容、选题和实验按大模型知识体系独立组织。来源、改动和许可见 [来源说明](THIRD_PARTY_NOTICES.md) 与 [许可证](LICENSE.md)。

## 文件在哪里

| 目录 | 内容 |
| --- | --- |
| `docs/zh-cn` | 系统课程、模型专题、论文与博客带读、实验说明 |
| `docs/.vitepress` | VitePress / Vue 网站配置与交互组件 |
| `labs` | 教学代码、配置和已保存的实验产物 |
| [`publishing`](publishing/README.md) | 本地分包复核、手动发布说明和地址检查 |
| `research/manifests` | 来源版本与文件清单 |
| `research/reading` | 阅读范围、技术笔记、草稿与验收证据 |
| `research/implementation-log.md` | 制作进度与实际验证范围 |

上游完整快照位于本地 `.references/`，不提交；来源地址、固定版本与校验值保留在研究清单中。依赖、虚拟环境、站点构建缓存和环境变量文件也不提交。

## 本地阅读

需要 Node.js 20.19+，或 22.12 及以上版本。在项目根目录运行：

```sh
npm ci
npm run dev
```

按终端显示的本地地址打开网站。构建使用 `npm run build`，构建后用 `npm run preview` 本地查看成品；各实验的 Python 环境和命令见相应 `labs` 目录下的说明。

生产构建包含全书全文索引。[构建脚本](package.json)把 Node 的老生代内存上限设为 11 GiB（`--max-old-space-size=11264`）。实际构建峰值还受其他内存分配影响。读者浏览时的内存占用需要单独测量。

## 进度备份

每批写作、实验或审校成果完成后创建提交并推送。备份允许保存尚未验收的工作，提交说明与研究记录应明确其状态；不通过自动部署发布半成品站点。
