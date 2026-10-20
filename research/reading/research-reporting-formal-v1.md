# 1710与Lab124正式接入验收

2026-10-21，父提交8e6ccef3ca7e93fd0a651ad74c032511880f1d8c。上一批制作稿、原文指定范围与有限检查仍作为独立历史记录保留。本批接入正式站，未重做模型实验，也没有新增论文/Datawhale全文阅读信用。

## 实际交付

- `docs/zh-cn/course/17-independent-research/writing-research-reports.md`：八节、六完整答案、6处KaTeX、两个互动。
- `docs/zh-cn/labs/research-reporting.md`：七节，解压/标准库命令/来源位置/反例/报告/三对象说明/交付，6个下载入口。
- `ResearchReportingLab.vue`及`utils/research-reporting.mjs`：13句声明数值与另行展开的作者讲评；48逐题政策记录导出开发/确认/合并×完整题/合并段落/逐题平均9种视图。
- 5个课程回链、两个目录入口、自动目录/先修/related/前后页更新；正式266内容+7导航。目录覆盖不代表整书验收完成。

UI数据67701B来自上一批固定文件，保留源路径/摘要和作者讲评身份。原9份证据、原CLI及原机械结果没有改变。C06/C12相同数值不能让更大中文结论成立；null不是0、bool不是1，模型质量始终未知。

## 读者包

`docs/public/labs/124-research-reporting/research-reporting-v1.zip`：37成员、163843字节，SHA256 `c39b7f86c9570ba36701aa63b4060c6b3385634f9656dbea75a787c441f16932`。原9份510939B来源之外，补了7份83412B原字节伴随文档，使历史报告相对链接可读；身份单列companion-lock，原source-lock仍9份。不把这些指南的代码路径和模型命令当成已经携带原Lab全部依赖。

包包括本课程序/文档/证据/旧机械结果、正式课Lab的Markdown、根许可与来源、上一批阅读记录/primary manifest以及START/SOURCES/PACKAGE-SCOPE。没有上游PDF/HTML、TinyStories正文、权重、依赖、tokenizer、音频、字体或整书维护备份。它是报告复查包，不是可离线启动的整站或前三项完整模型研究包。

`research/research-reporting-package-v1/validation.json`记录仓库外真实解压：37成员原字节/SHA与清单一致，30个相对Markdown目标存在；1次标准库检查产生原13句结果，另1次拒绝已有输出，原输出和全包原件未改；临时目录按已确认边界清理。这里2个CLI、0模型调用。所有6下载经成品站HTTP返回200并逐字节核SHA。

## 必要检查与浏览器

新增6项Node测试，单独通过后，全站233项通过。唯一生产构建成功，303.812608秒；静态页元数据、前置、related、8/7节、6答案、6公式、6下载身份通过。记录分别在`research-reporting-build-v1/`及`research-reporting-formal-static-v1.json`。

使用Playwright CLI0.1.22专用会话`reporting1710formal`，浏览器证据在`output/playwright/reporting1710-formal/`：

| 阶段 | 实际核对 |
| --- | --- |
| initialize | 8节、6答案、2互动，页面与组件截图 |
| claims | 全13句状态/探针数/作者解释；键盘C06→C12；原值指针及来源身份展开 |
| denominators | 9种组合与固定汇总一致，18题与4变化标记保留 |
| mobile | 390浅色、320深色，实际强调色正确；控件至少44px，无整页横向溢出 |
| reading | 六题开关、6处公式无错误、390宽22px、收藏/刷新、书签6000恢复、阅读库往返、Enter回顶 |
| search | 标题、无匹配、正文短句定位§8锚点、目录筛选、上一页与related往返 |
| downloads | 六HTTP资产字节/SHA、实验桌面390页、回课程 |
| local-changes | P01/P04各2/3→1/3，P05/P06各2/3→3/3；末章下一节模型专题往返 |
| settled-shots | 按视口对齐重拍C12和局部得失，等待当前目录激活后重拍公式 |

denominators首脚本已核4个变化标记，但嵌套locator提取文字返回空数组；没有把它记成4行文字证据。随后local-changes从实际标记的li祖先读取四条文本并断言方向/ID，原空数组记录保留，应用代码未改。

部分过长元素截图捕获到固定导航覆盖中间，公式首次截图右侧目录仍处在滚动更新前；后续按视口与激活状态稳定截图，不改页面来迎合截图。实看13张代表最终原图，另看过3张初始图但不把其视口覆盖当最终版式证据；清单见formal-v1/visual-review.json。没有声称所有23张截图或全部状态都逐图审完。

全阶段没有页面错误、失败请求或HTTP错误。末阶段累计7次同一Inter字体预加载未使用警告，构建也有大chunk提示；本批保留为全书性能审查项，不能写成零警告或已解决。当前无运行模型/分词/ASR/训练/GPU、无权重/依赖安装、新代理、云费用或公开部署。

## 交接与仍需完成

专用浏览器已关闭；预览PID30364在核对创建UTC ticks后停止，4198无监听；build进程已正常退出，无待poll。维护记录首LF插入、历史12558B固定SHA、课程计划前置、日志追加均核对。

直接继续第17编其余正文的综合技术审查与跨编接续。上一批只重新阅读9课指定段，本批正式接站也不补成全文技术复审。保留原实验与历史审计，按具体结论核资料和算式，不为扩大验收数字重跑完整模型矩阵。随后继续模型家族、原文带读、Datawhale逐篇真实阅读及全书事实/许可/交互/公开首版验收。B既有整片听核继续沿用；音频再分发/词窗、Inter/大chunk等总审项仍在。

持续提交到原私有仓库。完整首版未完成，Goal保持active。
