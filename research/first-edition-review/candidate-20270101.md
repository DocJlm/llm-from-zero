# 同一份读者稿里，哪些入口和学习功能能核对

2027-01-01。[这次检查](candidate-20270101.py)从读者提交 `5ae2b2eb1316829c634514e70e133e3ecf000746` 读取 205 个文件。包括 180 课正文、9 份网页署名与版本材料和 16 份入口、源码、说明与清单。[结果](candidate-20270101.json)把源码、课程顺序与[整站运行证据](reader-scores-20261231-receipt.json)接在同一版本。浏览器数据沿用该次实测，没有把整理数据计成新的访问。

## 哪些文件从 easy-vibe 来

对照[导入表](../easy-vibe-import.json)和 [easy-vibe 固定提交](https://github.com/datawhalechina/easy-vibe/tree/130e9b75b28b524e8cc74e615fd9733a4e2b330d)。先按文件名、长度与 Git 文件标识核原项目 README、package.json 和九个源文件，再按导入表复算九个 SHA-256。原项目 README 有许可链接，包信息的标识为 CC-BY-NC-SA-4.0。教材根目录的[内容许可](../../LICENSE.md)和[来源与修改说明](../../THIRD_PARTY_NOTICES.md)各与读者网页目录中的对应文本逐字节相同。

| 来源 | 读者版的位置与证据 |
| --- | --- |
| Layout.vue、ReadingProgress.vue、readingBookmark.js | 三份都已改动。主题入口导入布局，布局按当前页是否支持保存来展示进度控件，控件再导入书签工具。 |
| style.css | 导入时改名为 upstream.css，字节与固定原件相同。主题入口还导入教材样式。 |
| ChapterIntroduction.vue、useI18n.js、章节导读语言文件 | 三份字节与固定原件一致。主题入口注册了组件，组件导入后两份文件。180 课 Markdown 中直接写入该组件的次数为零。没有把注册动作计成组件在课文中实际显示。 |
| HomeFeatures.vue、home/HomeSection.css | 两份来源都在导入表中指向 LearningHome.vue。入口按需加载，中文首页调用。首页课程和导航取自本书。 |

九份源文件对应八个目标文件。本表核的是已有文件与说明，未从文件名推出所有第三方材料的分发权。另见[字体与浏览器依赖](site-notices.md)、[实验包版本](archived-notices-20261231.md)和[语音对照](reader-scores-20261231-sources.md)。

## 怎样发现看了两遍同一课，却漏掉另一课

从每份主线文件的页头读课号，核它所在的编，禁止重号。对每个宽度分别合并四组浏览器记录，按课号计次数。即使总数相同，重复访问一课并漏掉另一课，也不可能通过与目录逐课一次的比较。320、1280 像素两档各有完整的 180 课。按编复算后，课数与[17 编目标表](course-goals-20261230.md)吻合，复核表与对应的后续改稿说明仍各自保留。

此外，从整站回执取出三个明确操作了阅读位置的组 `library`、`existing`、`memory`，每组各有两种宽度。六个例子里跳转前后的标题坐标、离开与恢复时的参照位置分别相等，末尾已移除测试书签。它们是功能抽样，没有声称每一课都反复操作了书签。

## 其他首版要求分别查哪里

- [29 组家族与任务](approved-models-20261227.md)给出专题、带读和实验的具体路线。[原文入口](reader-scores-20261231-sources.md)逐项区分相同地址、同版本不同载体与另外核实的链接。五篇重点专题有[本轮复读及复算](../reading/model-preflight-20270101.md)。
- [实验编号对照](lab-directory-20261226.md)说明独立实验页与随课实验的区别。[三个综合项目](reader-projects-20270101.md)按配置和张量形状核了 CPU 到多卡的设计与资源边界，没有做完整训练。
- 上游先按[正文和脚本](../reading/datawhale-texts-20261227.md)、[Notebook 和作业](../reading/datawhale-notebooks-20261227.md)、[生成网页及练习](../reading/datawhale-sites-20261227-review.md)查范围。各表有交集，不相加报通读总数。另查[70 个版本映射](../reading/task-variants-20261231.md)、[第五章工作流补读](../reading/hello-agents-projection-20270101.md)和[保留的图像缺口](../reading/language-base-pdf-final-scope.md)。[七份拿不到的外站作业](../reading/foundations-external-access.md)按已确认范围略过，未计已读。
- [本地浏览器、搜索重建、分包和取回](reader-scores-20261231.md)基于预演标签。正式标签会改变站内部分下载地址。不能把这份回执替换成线上记录。正式验证还需对照该次公开仓库、网页包、独立附件与匿名浏览结果。

在前述临时读者历史恢复到 `score-history.json` 后，以该目录为参数运行 `python -B -X utf8 research/first-edition-review/candidate-20270101.py <临时工作目录>`。源文件核对还需要作者工作区里的固定上游快照。
