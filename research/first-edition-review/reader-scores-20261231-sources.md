# 读者站点里的原文、实验与上传文件

2026-12-31。对应同一个[本地分包](reader-scores-20261231-site.py)。浏览器检查与线上状态另行记录。

## 由主线进入专题

[文章入口检查](reader-scores-20261231-coverage.py)从 180 课一起出发，在生成的 HTML 中找到了通往其余 373 篇正文的直接链接。每一篇都至少有一课可以直接到达。这个统计排除七个导航页，也不保证从任意一课都能一步到达任意一篇。

103 篇专题各自至少能到达一课、一篇带读和一项实验。原先按家族和专用方向列出的 29 条代表路线均可在目录关系和实际 HTML 中对上。另有 95 篇直接连向其他专题，32 篇直接连到资源页。核对全部 117 个独立实验页的代码入口时，目标都存在于读者提交的版本树中。204 个实验编号包含随课实验，与实验页数用途不同。

## 验证题数与原文版本

本次网页以作者 `7d237cdde` 对应的读者提交 `5ae2b2eb1` 为准。网站的 560 个入口包括 7 个导航页。核文章间的直接链接时，分开取正文链接、先修和相关阅读，不把页脚翻页按钮当成指定的实验或带读。[核对程序](reader-scores-20261231-coverage.py)沿用[原分组](approved-models-20261227.md)。分组表示查找专题的方式，不是厂商数量。

把带读的原文入口拿去和来源列表逐条比较。判定直接匹配时保留完整网址。只在同一 arXiv 编号并带相同版本号时，将摘要、PDF 和 HTML 作为同一篇文章的不同入口。152 篇中 121 篇直接匹配，20 篇是同版本 PDF，4 篇是同版本 HTML。余下[七组对应证据](reader-scores-20261231-pairings.json)如下。

| 原文入口 | 核到的对应关系 |
| --- | --- |
| [LLM-Blender](https://aclanthology.org/2023.acl-long.792/) 与 [BERT](https://aclanthology.org/N19-1423/) | 两个 ACL 著录页均含所列 PDF 地址。 |
| [MAML](https://proceedings.mlr.press/v70/finn17a.html) | 原页面同时给出正文和增补文件。来源表指正文。取到的链接用 HTTP，课程使用相同域名、路径的 HTTPS。 |
| [Attention Is All You Need](https://proceedings.neurips.cc/paper_files/paper/2017/hash/3f5ee243547dee91fbd053c1c4a845aa-Abstract.html) | 会议页的 Paper 入口与教材链接对应，文件名与摘要页共享论文标识。 |
| [NuminaMath](https://huggingface.co/blog/winning-aimo-progress-prize) | 网页的编辑入口指向同名 Markdown。教材用[固定版本](https://github.com/huggingface/blog/blob/e72169858732cc03ef01c574bb62450c60175f93/winning-aimo-progress-prize.md)。保留版本差异的可能。 |
| [ELIZA](https://doi.org/10.1145/365153.365168) | DOI 直访返回 403。[Crossref 记录](https://api.crossref.org/works/10.1145/365153.365168)中的作者、标题、年代、起始页与[大学留存件](https://courses.cs.umbc.edu/undergraduate/CMSC471/papers/weizenbaum.eliza.1966.pdf)的首页相符。 |
| [Claude 系统卡](https://www.anthropic.com/document/claude-opus-5-6-sonnet-5-6-system-card) | 请求原文入口最终返回来源表中的 [PDF](https://assets.claude.com/7996e9381a207d0a7254bfc3aa6d8a39cb4f5fa9.pdf)，封面列出两款模型名称和日期。 |

ELIZA 的 10 页留存件、Claude 的 276 页系统卡分别与已有快照逐字节核摘要，重新渲染并查看各自第 1 页。没有在这里重新通读两份 PDF，也没有用七个外部入口的抽查代表 2,309 条来源均已重新联网检查。两篇带读的时间、版本和实际采用范围仍看各自记录。

## 工作流读到的文件

核对工作流的三个固定动作和其中引用的第四个动作。从各官方仓库读取标签指向以及固定提交中的 action.yml。

| 声明 | 标签 | 此处检查的接口 |
| --- | --- | --- |
| [检出](https://github.com/actions/checkout/blob/3d3c42e5aac5ba805825da76410c181273ba90b1/action.yml) | v7.0.1 | 读取深度、稀疏路径、是否保留凭据 |
| [网页打包](https://github.com/actions/upload-pages-artifact/blob/184611a949513b20f61dfa428290541c8711cfdf/action.yml) | v5.0.1 | Linux 的 tar 选项、默认排除隐藏文件和产物名 |
| [底层上传](https://github.com/actions/upload-artifact/blob/043fb46d1a93c77aae656e7c1c64a875d1fc6a0a/action.yml) | v7.0.1 | 上一行所传的路径、产物名、保留时间与缺文件处理 |
| [部署](https://github.com/actions/deploy-pages/blob/368f82528645a54fb793d4d04e342629a3f51346/action.yml) | v5.0.1 | 与上传步骤相同的默认产物名和页面地址输出字段 |

[本地检查](reader-scores-20261231-upload.py)用 GNU tar 1.35 在临时小目录验证四个保留项和五个排除项，包括带中文的路径和嵌套的隐藏文件。核对实物时，直接把分包站点目录交给相同的选择规则，逐项读取标准输出中的文件名、长度和 SHA-256。实际发布流程在解包时已去掉两个 .gitignore，此处特意从尚含两项的目录检查，比较过滤后的清单与本地回环还原的清单。没有保存第二份 tar，也没有启动 GitHub Actions。

本次读取的部署清单与归档流各有 6,262 个文件，774,435,394 字节，逐路径、长度、摘要汇总的 SHA-256 为 `4605ec4158790cc5473175824f8017b33a3296e7930189fa5b522b534238ffb0`。比较出两个额外路径，均为分包输入端的 .gitignore。网页包和独立附件的合计传输量为 1,000,358,740 字节。它包含另交读者单独下载的附件，不能直接当成部署目录的大小。

## 已排除的语音

[实际扫描](reader-scores-20261231-audio.py)对照十六份已知文件和解码后的完整 PCM，先用原件及前后各包入字节的例子检验能检出。再从 6,264 个页面目录文件和 29 个独立附件进入内层。按位置计数，有 65,946 个第一层成员、64,104 个第二层成员和 94 个第三层成员，识别 5,079 个 ZIP 容器、1 个 tar 和 27 个其余 gzip 流。已知的原文件散列与完整 PCM 命中均为零。没有检出 FLAC。12 份已经登记的转写素材在网页和实验包各找到一份。

这项检查不听录音，不识别人声，也不能通过字节匹配排除任意变调、重采样或节选。另从读者历史检查 34 个拦截对象和 Lab114 两份原件均不可达。旧版作者库继续保留来源证据，不能把作者库直接改成公开版本。
