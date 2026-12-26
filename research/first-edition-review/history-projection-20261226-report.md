# 从本机候选仓库重新构建教材

2026-12-26。先按[历史对照](history-projection-20261226.md)写出实际的本机仓库，再从该仓库的 `3512d94d0` 取文件。原始版本为私有主分支上的 `3dbac38fa`。本页说的“候选”只表示本次受限的本机副本。后续审校记录所在的提交不在该副本里。

## 720 项都通过了，为什么还是不能构建

按[已有取样方法](source-reader-replay-20261215.md)在原版跑测试，记录到 442 个额外读取位置。取出候选仓库中的网站源文件、脚本、测试、修改过的文件、目录指向的代码入口以及这些读取位置。每一份都与新对象库的标识核对。首次取出 7316 份文件，独立目录里没有上游缓存或原仓库，依赖使用现有安装。720 项 Node 测试、19 项发布测试都通过。但实际整站构建在解析 ByteMergeLab.vue 时缺少 `labs/20-text-tokenization/corpus.json`。

[取样和复核程序](history-projection-20261226-reader.py)沿组件里的相对引用追到文件，另外根据冻结目录展开四组通配符。两组证明代码与日志各有 10 份，两组图片各有 20 份。文件名前缀还出现在根据读者选择拼接路径的表达式里，核对时用同一组件已引入的文件集合检查这些前缀。最后增取 118 份实验输入和 16 份研究输入，合计增取 134 份。新建分包目录再构建，成功。完成后把全部 7450 份输入的 1334604714 字节重新与候选对象逐一核对。

[汇总结果](history-projection-20261226-report.json)的 reader 记录首次隔离测试，site 记录增加构建输入后的结果。首次测试没有自动证明其余构建依赖齐全。本轮以完整构建成功并通过实际分发检查来补证。历史版本没有逐版构建。

## 为什么不能把旧摘要一概替换

只查 docs、scripts 和 tests 中仍出现的上轮原件或省略文件的完整摘要，实际定位到六个文件。逐项核了用途。

| 位置 | 用途和核验 |
| --- | --- |
| Lab144、Lab145 的两份 execution-summary-v1.json | 各有一条指向当时来源记录的摘要。原件和现用维护副本分开查，副本与摘要中列出的每条命令可见字段逐一相符，各十条。另查 121 个已核成员的计数和 11 项输出相同的计数。这里复核已存记录，没有重新训练。 |
| reader-versions.txt | 四个摘要均在“原包”行，供核对过去拿到的下载。 |
| pages-downloads.json、lab-downloads.test.mjs | 前者保留四条旧摘要，后者独立钉住四份原件。旧值与当前副本的值都指回对应历史下载，247 种可查询摘要通过核对。 |
| evidence-asr.json | 两个 original_sha256 指向被省略的语音原件。逐字核对读取的是转写，三条查询保留原命中与无匹配结果，没有词级时间。 |

Lab111 的三个查阅命令各自核过 12 份结果，110 个已存案例中 109 个通过。第 11 个求解器案例原来报错，后续 FP32 记录仍保留它。Lab184 重造两份无语音样本，预留位置数仍为 12 和 13。盲目改写整个研究记录里的 SHA-256 会使人无法判断当时用的输入。其它维护记录的引用要按实际用途继续区分。

## 逐页比较和浏览器核对

基线采用[声学帧修订版](sample-boundary-20261226.md)分包。两个网站各有 556 个中文页面。直接比较 main 元素的完整字节，有 555 页不同。逐个按对应位置配对 Vue 组件的样式作用域标识，要求一一对应。263 种标识中有一种变化，出现在 1110 处。替换这个标识后，只有流匹配课仍不同。两份实际报告各自重算的完整摘要能解释该课六处变化。按此核对后正文没有余下的字节差异。

样式文件中也比对了 9593 个作用域标记。仅将标记统一后，两边的其余样式字节相同。另有两种标记同时出现在编译生成的选择器和原主题的固定写法中，后者没有随构建改变。不能据此推断两套样式在所有浏览器和页面上都相同。[侧栏实查](history-projection-20261226-nav.js)覆盖声学帧实验、流匹配课和 Phi 家族页，分别用 320 和 1440 像素宽的浏览器。六组侧栏元素、所取计算样式和尺寸、可见项计数与 PNG 文件均一致。小屏实际点开了目录。

搜索索引分片由 183 份变为 187 份，两边各 9562 个段落记录。758 项查找的结果集合和前 16 项次序没有变化，92 个目标均未丢失或改名次。另对 33 个既有查询核了命中数和前六项。556 个标题都能首位命中。沿搜索结果进入声学帧实验，在两档宽度与两档字号下核按键、切换、范围、下载，四张截图和基线逐字节相同。构建仍有压缩后脚本分块超过 500 kB 的提示，未做外网延迟测试。

## 版本检查与传输

由于一次完整检出约需 14769580837 字节，当时工作卷可用空间不足以同时容纳全部检出和分包。用 [Git 的独立工作目录](https://git-scm.com/docs/git-worktree)和[稀疏检出](https://git-scm.com/docs/git-sparse-checkout)，在本地候选库旁建立分离 HEAD 的检验目录。它与新候选库共用对象，不与原始仓库共用对象。在候选提交的 125186 条路径中，实际检出 73744 份，含完整的 docs、labs、scripts、tests、publishing、.github、licenses 和全部前述构建输入。51442 份不涉及此次打包的其余文件留在本地候选对象库中。逐项核对检出集合、版本与脚本摘要。

首次准备包时，隔离的 Git 子进程报告 128 项变动，都位于完整路径至少 260 字符的深层目录。逐个按候选提交里的文件标识核实实际字节，128 项都存在并一致。只对交付检查的子进程设 `core.longpaths=true`，再跑同一组路径检查，差异归零。没有改系统设置或放宽源文件检查。

网页侧 169 个实验包与独立附件 29 个均逐个对回基线字节及 SHA-256。20 个历史下载不进入交付目录。其中四个修订包在本机候选仓库仍可见，对应表保留最初的摘要。原始分包共 6258 个文件。去掉两份实验目录的 .gitignore，待还原文件共 6256 个、801862714 字节。

在检验目录里用候选版的发布程序和工作流做本机预演。actionlint 与 19 项发布测试通过。网页包与附件经回环地址返回 30 个响应，合计 1036419585 字节。实际还原后的 6256 个文件、801862714 字节与目录 SHA-256 均与发包前相符。这里的 19 项与前面的隔离测试为同一组测试，不累加成 38 项。与前一轮私有源码的预演相比，交付文件数多了四个，来自上述搜索分片数量变化。没有更改公开状态或在服务器上创建发布内容。

## 维护端复查顺序

以下用本机上下文表示路径。$work 是[原件和副本](history-projection-20261226.md)中已完成 graph 的新候选目录，$old 为同一台机器上 a3ddeb527 的分包工作目录，$cli 为 Playwright CLI 的脚本，$linter 为已核过的 actionlint 1.7.12 可执行文件。需要原实验环境、既有前端依赖、Python 3.13 和 Node 22。按顺序检查退出状态。不要使用关闭 Python 断言的优化选项。

在原项目根目录、对应固定输入上运行。只在原版测试时加载路径记录器，第二次直接运行原测试。指向已有依赖的目录连接只用于解析依赖，不经它安装或移除文件。隔离进程不加载制作端的 PYTHONPATH、NODE_OPTIONS 或额外测试数据目录。下列 record_inputs、isolated_tests、initial_build、build 是将本次直接执行过的命令整理出的复跑入口，未在第二个全新目录重跑这四个入口。

```powershell
$dir = 'research/first-edition-review'
$prefix = "$dir/history-projection-20261226"
python -B -X utf8 "$prefix-ship.py" record_inputs $work
python -B -X utf8 "$prefix-reader.py" select $work
$root = Join-Path $work 'reader'
$modules = (Resolve-Path -LiteralPath node_modules).ProviderPath
New-Item -ItemType Junction -Path "$root/node_modules" -Target $modules | Out-Null
python -B -X utf8 "$prefix-ship.py" isolated_tests $work
python -B -X utf8 "$prefix-reader.py" reader $work
python -B -X utf8 "$prefix-ship.py" initial_build $work
python -B -X utf8 "$prefix-reader.py" render_inputs $work
python -B -X utf8 "$prefix-ship.py" build $work
```

两次打包都在 reader 根目录运行，分别用项目外的 `$work/render`、`$work/render-final` 作为 LLM_BOOK_REVIEW_DIR。首次保留缺少分词输入的 build.log。取出额外文件后再做第二次。两次调用都先用 `node scripts/build-catalog.mjs`，接着运行 `node --max-old-space-size=4864 --max-semi-space-size=8 scripts/stage-pages.mjs first-edition-rehearsal`。使用 GOMEMLIMIT=480MiB、GOMAXPROCS=3、RAYON_NUM_THREADS=3。保留完整 UTF-8 日志。第二次的 result.json 记录实际的两条命令、退出码、Node 版本及用时。实际执行使用 Python 子进程直接捕获标准输出和错误输出。[运行脚本](history-projection-20261226-ship.py)提供对应的取样测试和构建入口。

回到项目根目录，复核原件对应表和摘要。解析旧引用时使用[第一批的 links 与 receipt 命令](history-projection-20261226.md)。在新的临时目录里，原始运行时刻、压缩包容器与日志等校验值不保证与本次完全相同。

```powershell
python -B -X utf8 "$prefix-reader.py" rendered $work $old
python -B -X utf8 "$prefix-reader.py" browse $work $old $cli
python -B -X utf8 "$prefix-report.py" search $work $old
python -B -X utf8 "$prefix-report.py" markup $work $old
python -B -X utf8 "$prefix-report.py" nav $work $old $cli
python -B -X utf8 "$prefix-ship.py" checkout $work
python -B -X utf8 "$prefix-ship.py" transfer $work $linter
python -B -X utf8 "$prefix-report.py" complete $work
```

[汇总脚本](history-projection-20261226-report.py)将本轮输入摘要、独立样本和交付包绑定到相同的本机提交。分支、工作副本、两次构建、截图与完整日志都留在项目以外。复查没有改变原远端的可见性、清理服务器中的旧数据、重放 1752 版全部实验或替代最后的线上测试。
