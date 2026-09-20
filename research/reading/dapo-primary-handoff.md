# DAPO 一手研究交接

状态：本次授权的研究范围完成，待主代理选择用于1106（GRPO与变体）/带读；验证器与奖励投机部分关联1107。未修改正文、Lab、站点、Git，也未分派子代理。冻结后不再改本批原文件。

## 交付入口

- `research/reading/dapo-primary-notes.md`：完整中文方法、采样域/分母、四项技巧、实验、资源与实现边界笔记。
- `research/reading/dapo-primary-reading-ledger.json`：23物理页逐页阅读观察及TXT/PNG SHA；17个源码/配置/说明文本全文件、4个大文件限定行段、11个同字节补充包映射。17中包括README、shell、yaml，不是17个Python程序；重复映射不另算阅读量。
- `research/reading/dapo-primary-arithmetic-design.md` 与 `*-design-freeze.json`：先冻结输入/期望（SHA `87e35e9c791e6c571a160b7b3b584648d908b6140f5396cd5839482f6e6b39fc`，冻结时检查器尚不存在）。
- `research/dapo-primary-arithmetic.py` / `research/reading/dapo-primary-arithmetic-results.json`：11项原创标准库检查，全部通过；3组涉及有限差分，共11个标量方向。无训练/上游运行/模型质量测量。
- `research/dapo-primary-source-audit.py` / `research/reading/dapo-primary-source-audit.json`：复核原获取清单95项身份，另比较8个关键补充包文件，全部与固定复现版本字节一致；完整脚本差异只有epochs100对1。这个数量是获取身份量，不是已读教程量。
- `research/manifests/dapo-primary-{acquisition,code-acquisition,code-more}.json`：来源URL、版本、原始SHA与获取失败记录，获取时的“未读”状态保留；最终阅读状态以阅读台账为准。
- `research/dapo-primary-freeze-v2.py` / `research/reading/dapo-primary-freeze-v2.json`：最终批产物与上游字节清单、可复核检查入口。v1 freeze和定位修正前两份文字保留，v2验证同时映射核验旧身份。

## 已实际完成的阅读

主读本为[NeurIPS 2025正式版](https://proceedings.neurips.cc/paper_files/paper/2025/file/a4277440d50f1f15d2cb4c14f7e0c0d2-Paper-Conference.pdf)，23页，PDF SHA `70ae06c3a506b069f522f370eb34239727f33fba7f9c711c5a1ce91a81580897`。正文1–9、参考文献10–12、附录13–16、检查表17–23，均实际看全文提取文本及每页PNG；7图、4表、算法1全核原图。文献清单已读不代表其中每篇被引工作全文已读。

arXiv最新是v2（2025-05-20，16页），已获取固定PDF和确认版本，但未另行逐页通读。正式会议版有新增表2/限制/检查表等组织，两个版次不要混页码；机器文本对比不计阅读。

官方项目仓库固定 `33fe3176f0bb212588e84fc8ccf50dd554975144`。训练实现依官方verl文档复现表固定 `4f80e465c2ec79ab9c3c30ec74b9745de61d0490`，不是宣称该commit就是论文50分运行的唯一精确来源。必要范围从recipe进入trainer→reward/advantage→actor→loss reduction；全/部分行段逐条在台账。未安装或执行上游。

## 对写作重要的结论

1. DAPO仍是组内最终奖励优势；token-level loss改归一化，不是逐token过程奖励。论文式内为单问题G条回答总token分母；把多问题、微批、多卡合并后要另外写清分母。
2. 正优势上界从1.2提高到1.28，负优势下界仍0.8；clip是loss平台，不是概率投影。固定配方另外带c=10 dual-clip，超大负优势比率反例24→20已经核算。
3. 默认按acc过滤整个组，最终优势却使用加过长度项的奖励。同acc不同长度仍可能有奖励差异；不能泛称所有被过滤组都是最终奖励零方差组。
4. full recipe 512保留题×16=8192响应，每次生成1536题×16=24576；默认最多10个生成批，未满报错。代码遍历数据流，也受epoch耗尽影响；合格余量裁掉后不进入下轮缓存。动态采样改变有效问题分布；固定三类算例中间难度类由1/3变约56.00%。
5. 全token mean与各回合sum后/B仅相差B/N_token；先每回合除各自长度再/B才改变相对权重。历史固定actor在微批内token mean后按序列数/微批数累积，长度不等时不严格等价于整个minibatch token mean；原创例3与3.5已核。未外推成全体当前verl实现问题。
6. 长度软区16384–20480，罚0到−1；加±1正确性奖励后正确长回答可得0、错误可得−2。Overlong Filtering是另外mask方案，官方README明确多数/最佳实验不使用，当前公开配方未实现它。
7. 表1递进式提升不是独立可加因果贡献；表2.28对.2高13.4个百分点。论文50分、后续官方复现52/50/44分别记录。图1/6横轴是步数，p20明确未给原实验计算资源；不把“一半步数”写成一半算力/费用。
8. 附录改题例原方程min x应11−6√2，却写11−2√6；恰巧两者系数和都是19。可用于说明终答命中不保证推理正确，不据此估计整库错误率。反思片段也不是新能力出现的严格因果证据。

这些限定不阻塞后续写作；本任务没有交付需修的本地训练程序。源码差异以少量解释服务正文，不建议把章节写成上游缺陷列表。

## 核查命令及边界

```powershell
.venv/Scripts/python.exe -B -X utf8 research/dapo-primary-freeze-v2.py verify
```

freeze脚本创建使用`create`，已有freeze拒覆盖；verify只读取，既可从仓库根运行，也可用绝对脚本路径从其他cwd运行。算术输出已经保存，检查器再次运行会拒绝覆盖；无需为检验字节身份重新跑算术。

未做：训练/推理、API、GPU、下载权重、解析parquet内容、W&B原始数据重算、全部verl源码/后端规约、实验多seed和资源实测。通用EOS mask函数已看，所有后端实际调用未逐一核；eval脚本依赖输入行构成，未把打印mean@32当成已核原数据重复数。

真实工具边界：最初项目venv无pypdf，改用已有bundled Python提取与pdftoppm渲染，无安装；抽取有旋转文字警告，靠逐页PNG补核。GitHub API一次403限流，后改为官方文档固定raw commit，不循环重试。初始3个猜测代码路径404，跟随已读recipe定位到src；其中一个无src config路径在后续批中误又试一次，仍404，记录保留。查PyTorch2.6文档的两种URL均未能由web工具取得；没有把它们记成已读来源。venv/bundled缺pyarrow，没安装，原parquet仅字节哈希。算术检查首次运行全通过，未改输入追效果。

上游快照在 `.references/dapo-primary`，按项目约定不提交；研究清单、笔记、原创核算和冻结文件可由主代理按真实状态私有备份。本子任务没有Git操作。

定位修正时序：v1冻结刚完成后收到root组织修正，DAPO四项技巧归1106，1107为验证器/奖励投机。仅笔记开头/末节与本交接入口文字调整；两份旧文件逐字节存入`dapo-primary-before-location-fix/`。算术设计、检查器、结果、来源及阅读台账未变，未重跑算术。v2冻结明确映射核原v1的17产物和103来源。
