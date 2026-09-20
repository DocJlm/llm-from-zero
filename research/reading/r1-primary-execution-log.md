# R1 原文研究执行记录

日期2026-09-20。仅获取、提取、阅读、版本比对、文件校验。没有数值实验、训练、模型推理、GPU使用或Git操作。

1. 先检索已有DeepSeek/R1研究与manifest，确认旧仓库快照只有入口材料，不把它算论文通读。
2. 用官方arXiv当前页/v2页、Nature官方页、GitHub官方仓库核版本；arXiv当前为2026-01-04 v2。网页工具对Nature有读取失败，随后urllib成功获取完整HTML，状态和最终URL保存在acquisition manifest。
3. `r1-primary-acquire.py`成功获取2个PDF和入口HTML；使用依赖运行时的pypdf/pypdfium2为86/22页逐页提取文字与渲染。原PDF/渲染不提交。获取时的`not_yet_read`是历史状态，最终真实阅读范围另存reading-status。
4. `r1-primary-official-links.py`首试因bs4不可用失败；改为标准库HTMLParser后执行成功。只抓固定commit README/LICENSE，提取Nature链接和正文；没有把解析成功当阅读。
5. v2逐页读TXT；p52抽取乱码，另用pypdfium2 scale3.5渲染并实际查看高分辨率PNG。其余图表依索引实看。p1–86全部完成，书目条目本身读过不等于外延论文全文读过。
6. v1 p1–16实际全文读取，另开p5、7、8、9、13、14、15 PNG。p17–22只在定位时看过首两行，不标全文已读。
7. 完整读固定README/LICENSE，Nature HTML技术正文/Methods及availability、扩展图注/身份元数据。与论文各表对照后记录README基线数值差异，不取最优数字拼表。
8. `r1-primary-release-metadata.py`成功获取官方固定Git tree（truncated=false）和Zenodo DOI API元数据，均已读。范围是验证公开材料种类，不运行workflow或源代码。
9. GitHub v1.0.0标签tree请求失败：未认证API额度限制，未得到文件。随后`r1-primary-archive-check.py`按Zenodo元数据给出的ZIP URL请求，HTTP403、exit1，在写ZIP或生成manifest之前退出。无归档内部文件可读，保留此待确认项；未继续扩张下载。
10. 只读root的DeepSeekMath已读技术笔记作为版本边界，记录其依赖哈希；没有声称本代理本轮重读DeepSeekMath原文。未修改原包。

所有报告成绩/成本均为引用结果；本次没有生成模型输出、没有复现论文曲线、没有运行样例代码。下载脚本的网络失败不改写成结果；本包的确定性检查仅检查文件/阅读覆盖/图表索引/版本标识和哈希，不验证模型科学结论。
