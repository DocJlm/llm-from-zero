# 1701两处互动与正式接入记录

2026-10-19，父c3376d70。本批继续1701正式化，前轮进展为progress。原八节与六题已在上轮完整作者读回，本轮不重复声称新读论文或重跑旧实验。

## 采用实现与界面

ResearchQuestionLab.vue提供weights和states两种页面内算例。采用现有Vue3.5.29与书站样式，没有新增框架或依赖。frontend-design用于阅读表布局、权重条、状态格和窄屏层级；Playwright CLI用于实际浏览器检查。两个实例各自useId/局部状态，无模型调用、存储或外部服务。

Context7本轮定点读取官方Vue useId与可访问性说明：ID在setup顶层创建，供标题和label使用，避免在computed中生成。只采用这些API段落，不计整站文档、论文或Datawhale通读。链接：https://vuejs.org/api/composition-api-helpers#useid 。

权重表保持八题答案不变：题等权3/8、父材料等权1/3，显示每题与每份父材料的权重。状态表仅改变Q6的B，四种明确作者设定分别为超时、未运行、完成成功、完成未成功。超时答案质量null与端到端0分开；未运行显示未决范围，非置信区间。原始记录可展开，保留来源身份。

新增JavaScript计算使用有限小整数有理数，限定八题三父材料；不自称通用大数或研究数据分析库。50cbd0九项Node检查通过，含四次Python纯函数新状态对照、原输入不被实例修改、权重变化与两端界核对。对照数据在research/research-question-ui-oracles-v1，旧Lab115首次三命令与八测试不重跑。

## 正式文稿和资源

新正式课程为docs/zh-cn/course/17-independent-research/formulating-research-questions.md，实验为docs/zh-cn/labs/research-question.md。主文只添加两个互动、实验related与制作状态更新；7e893a核正式页去状态后与候选相同，移除新增组件/related后与上轮正文逐字相同。25严格公式、六答案、先修与相关ID通过。

正式Lab七节在5481ba完整读回；命令、数字与状态边界对应既有源码。新增ZIP保持labs目录，含四份运行/输入文件、README、原参考report与许可/来源说明。439ca4逐成员核字节，并在仓库外新目录用隔离Python实际跑一次读者命令，结果3/8和1/3；新包冒烟不重复旧检查矩阵，无模型成绩。

首次准备脚本在135253插入旧1618 related时，使用全文件CRLF假设而遇到LF frontmatter，失败前已写候选、正式页和主题注册。原脚本及preparation-first-failure.json保留；v2从该点继续，按目标行自身的换行添加，不重复初始修改。e5ea8a完成资源与互链，catalog248内容+7导航。没有改旧1618正文。

## 验收位置与范围

- research/research-question-formal-static-v1.json：文稿、公式、互链与资源身份。
- research/research-question-build-v1：全站172测试及生产构建的真实stdout/stderr/退出码。
- output/playwright/research1701-formal：生产站两互动、阅读、搜索、导航、下载、窄屏与实际截图证据；以各阶段结果为准，失败原件不覆盖。
- research/research-question-package-v1：仓库外解压命令与报告，不含私人材料。

全书Goal仍active；1702—1710、家族专题、原文正式带读、Datawhale逐篇与整书发布验收保留。B原音频听核问题仍pending，不重复问，TTS再分发审计待。本批无新独立代理、模型权重、GPU、云费用或公开部署。

## 本批实际收尾

bffbd1生产构建成功（222.63秒）与172全站测试通过；构建的大chunk提示原样保留。5efd33实际25公式、两组件ID和六答案，SSR v-0/v-1与HTML一致。cf2367第一次getByLabel exact定位失败，c888be可访问性快照明确combobox名称为平均对象/Q6状态，原label文本则包含option；改检查器为getByRole，846eff八组互动/来源/复位/键盘检查通过，无产品改动。

797a6e六题展开/字号22px/收藏/6000像素阅读位置刷新/阅读列表/回顶/1618往返，55569e标题及正文唯一锚点搜索和目录，a9c537实验/手机目录及长命令键盘横滚，f81398三下载SHA均过。e41759两组件390px无页面溢出、320px结果和按钮对比9.80、表格/JSON/公式键盘滚动；c12271进一步按方向键滚到表格最右端304/304，权重末列可见。16截图全部实际查看，正常。最终诊断0错误0警告，无失败请求或HTTP错误。

d1a6a9关闭浏览器，ee124d主动Ctrl+C停止本批2526预览；1f984f核4190关闭。没有新模型执行、GPU、云费用、代理或公开站。正式接入仅本章范围，Goal active。进入1702，不再把1701或Lab115列成待首次完成。
