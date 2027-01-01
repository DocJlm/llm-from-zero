# 本地阅读、实验与复查指南

[返回首页](README.md) · [在线教材](https://docjlm.github.io/llm-from-zero/) · [按编号查实验](https://docjlm.github.io/llm-from-zero/zh-cn/labs/) · [发布附件](https://github.com/DocJlm/llm-from-zero/releases/tag/v1.0.0)

想在电脑上跑第一个实验，下载[前四个入门实验](https://docjlm.github.io/llm-from-zero/labs/first-four-labs/first-four-labs.zip)即可。解压后进入 `first-four-labs` 文件夹，在能看到 `labs` 的那一层打开终端。[首页的第一个例子](README.md)给出了可直接运行的两行命令。第一次接触终端，可先读[文件、路径与终端](https://docjlm.github.io/llm-from-zero/zh-cn/course/02-computer-python/files-paths-terminal)。

## 下载的文件解压不了，先查什么

如果下载的是名为 `first-four-labs.zip` 的文件，在它所在的文件夹打开终端。下面这条命令只读文件，打印字节数和一串用来比对内容的字符。

```sh
python -c "from pathlib import Path; import hashlib; b=Path('first-four-labs.zip').read_bytes(); print(len(b), hashlib.sha256(b).hexdigest())"
```

在[随书校验表](https://docjlm.github.io/llm-from-zero/labs/archive-checksums.txt)里找 `labs/first-four-labs/first-four-labs.zip` 这一行，对比开头的 64 个字符。小包很容易与整个仓库的 ZIP 混淆，两个文件都有可能解压成功。先确认下载的名称和版本，再看摘要是否一致。

## 文件在哪里

| 目录 | 内容 |
| --- | --- |
| `docs/zh-cn` | 系统课程、模型专题、论文与博客带读、实验说明 |
| `docs/.vitepress` | VitePress / Vue 网站配置与交互组件 |
| `labs` | 教学代码、配置和已保存的实验产物 |
| [`publishing`](publishing/README.md) | 本地分包复核、手动发布说明和地址检查 |
| [`research/verify-records`](research/verify-records/README.md) | 对照执行摘要核验实验 144、145 的下载包与运行记录，也可按路径和摘要检查单个文件 |
| `research/manifests` | 来源版本与文件清单 |
| `research/reading` | 阅读范围、技术笔记、草稿与验收证据 |
| `research/implementation-log.md` | 制作进度与实际验证范围 |

已取得的上游快照保存在本地 `.references/`，不随书提交。来源地址、固定版本和校验值见研究清单。[逐项阅读查询](research/reading/datawhale-scope-20261227.md)将早先的登记和后来的补查分开显示。依赖、虚拟环境、站点构建缓存和环境变量文件也不提交。

## 只取少量实验源码

想保留 Git 版本信息和本地修改记录，请看[第 208 课](docs/zh-cn/course/02-computer-python/git-and-reading-projects.md)的「只取两个实验，为什么还会有别的文件？」一节。按其中的步骤先取实验 04，再加实验 01。首次增加目录可能还要联网。下方的网站构建和全库测试需要更多文件，请在具备完整输入的工作区执行。

## 本地阅读

如果你已经有本书的源码，只想核对目录和实验包，可以在安装依赖后运行下面的只读检查。它需要本地有全部课程页、课程目录、下载清单和对应的 Git 对象。

```sh
npm run catalog -- --check-sparse
```

输出中的 `current` 是现用 ZIP 总数，`fromGit` 是其中直接从本地 Git 读取的数量，`attachments` 是单独作为附件提供的数量。比如前两项均为 201，就代表 201 份都查到了，不用再把这些 ZIP 写到工作目录。只有已在 Git 索引中标为按需省略的包才能这样读取。普通检出里误删的包仍会报错。

### 怎样核对下载包的来源说明

如果你保留了本地 Git 历史、来源文件和各版 ZIP 对象，可以在项目根目录做一次只读核对。

```sh
python -B -X utf8 scripts/experiment-notices.py --git-archives
```

这一步还会检查历史包、包内说明的位置和现用下载大小表。磁盘上有文件时，它会同时核对 Git 暂存的版本和下载清单。比如你把 ZIP 换成新版并更新了清单，忘了把新 ZIP 加入暂存，检查就会停下来。先看 `git status --short`，查清想保留的是哪一版，再决定怎样处理。

已有完整文件但没有 `.git` 目录时，去掉 `--git-archives`。没有另加写入选项时，检查不会生成新的下载表。工具能核对字节与说明位置，具体使用范围还要看各自的来源文件。

### 启动网站

完整预览要先检出站点文件和下载包。请准备 Node.js 20.19+ 或 22.12 及以上版本，在项目根目录运行以下命令。

```sh
npm ci
npm run dev
```

按终端显示的本地地址打开网站。构建使用 `npm run build`，构建后用 `npm run preview` 本地查看成品。各实验的 Python 环境和命令见相应 `labs` 目录下的说明。

生产构建包含全书全文索引。[构建脚本](package.json)把 Node 的老生代内存上限设为 11 GiB（`--max-old-space-size=11264`）。实际构建峰值还受其他内存分配影响。读者浏览时的内存占用需要单独测量。

## 怎样检查下载的源码

安装好依赖后，在仓库根目录运行 `npm test`。测试不会为 Lab107 自动下载模型资料。视频时间轴示例有十份来源，仓库里有九份原始输入，另一份是 Qwen3-VL 的配置文件。没有本地快照时，离线测试核对它的版本、文件大小和摘要记录。若本地已有这份快照，测试还会读取原件。

要在没有快照的电脑上核验配置原件，请联网运行下面一行。它只取[指定版本的配置](https://huggingface.co/Qwen/Qwen3-VL-2B-Instruct/blob/89644892e4d85e24eaac8bacfd4f463576704203/config.json)，在内存中核对文件和示例使用的七个字段，不下载权重。已有本地原件时，去掉 `--fetch` 可直接严格核验。两种严格核验都要求读到原件。

```sh
node scripts/verify-video-export.mjs --fetch
```

### 已经克隆了仓库，怎样核对保存的实验结果

例如第 94 号实验里，同一次工作进程的输出在三处留有记录。要查这三处能否对上，在仓库根目录运行下列命令。需要 Git 和 Python 3.10 或更新版本。

```sh
python -B -X utf8 scripts/verify-records.py
```

程序显示检查的提交号和文件数。它读取 Git 中已提交的内容，能在本地已有这些对象的情况下离线检查，不需要把文件全部展开。尚未提交的编辑不在这次检查内。只有实验 ZIP 时请按包内说明操作。详见[为什么有两种校验值](research/first-edition-review/active-records-20261227.md)。

### 文件大小相同，摘要为什么变了？

第 67 号实验的计时报告里还记着执行命令。整理个人目录后，计时数字没变，整份文件的 SHA-256 却变了。在仓库根目录执行下面的命令，可以同时看到原件、读者副本的完整摘要及对应的 ZIP 成员。

```sh
python -B -X utf8 scripts/verify-profile-copies.py --path labs/67-training-profiling/results/reference-v1/report.json
```

程序从本地 Git 当前提交核对[清单](research/first-edition-review/reader-path-records-v1.json)中的全部 346 个路径。缺文件、混用两套文件或遇到未知摘要都会报错。去掉 `--path` 和后面的文件名可以只看总结果。核对第 119 号实验的 PPO 存档时，将文件名换成 `research/reading/ppo-course-saved-verification-path-failure.md`。历史记录里的摘要仍指向当时的原件。这项检查不读取未提交的改动，也不重新运行实验。

### 只有一个下载包，能查到声音和图片的来处吗

可以。下载[核对程序](scripts/verify-sample-origins.py)，和实验 ZIP 放进同一个文件夹。打开终端，按手里的文件选一行。Python 3.10 或更新版本即可，无需解压、联网或装模型。

```sh
python -B -X utf8 verify-sample-origins.py speech-generation.zip
python -B -X utf8 verify-sample-origins.py cifar-native-sampling.zip
```

第一行会从历史记录找出同一份 WAV 对应的六次请求。语音实验包不附录音，想在本机合成可按包内 `START.txt` 操作。第二行会解释为什么包里只有 12 张 PNG，却能从数组复算 156 个展示位置。想看每组对应哪些文件，请在命令末尾加 `--json`，再对照[两个例子和来源说明](labs/SAMPLE_ORIGINS.md)。

## 版本、来源与复核范围

[逐编审校](research/first-edition-review/README.md)记录各版检查范围，[实验包来源与许可查找表](docs/public/notices/experiment-packages.txt)列出配套材料。[系统方向媒体复核](research/reading/systems-media-reconciliation-20261214.md)另列同图映射、局部查看和未听核项目。[附件与 Notebook 复核](research/reading/systems-supplements-audit-20261214.md)区分正文阅读、文件结构与只核清单的位置。

[首版的本地验收记录](research/first-edition-review/reader-scores-20261231.md)保留了当时的检查范围。研究与实验目录也包含过程稿，复查时请对照相应记录里的版本。正式首版见 [v1.0.0](https://github.com/DocJlm/llm-from-zero/releases/tag/v1.0.0)，部署过程见 [GitHub Actions](https://github.com/DocJlm/llm-from-zero/actions/runs/53113713300)。
