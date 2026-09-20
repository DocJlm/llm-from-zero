# 第701–702章与Lab30集成验收

2026-09-20，root完成。只是当前两章验收，不是全书首版完成。

## 内容与实验

两篇草稿、12题详细解答、train.py、check_examples.py、verify_saved_run.py、README、requirements、24条原始文档及数据说明全部审读。来源记录与作者验证脚本也全文读过。未发现需修改训练程序的问题。

`integrate-first-lm-training.py`核对最终作者清单31文件SHA后，将原始草稿复制到`docs/zh-cn/course/07-first-training/`，冻结稿不改。702增加由原始evaluation.csv生成的曲线，606增加到701的related入口。

root重跑26组行为测试通过；实际执行独立函数式前向/目标/基线复算以及磁盘77+123恢复、重复恢复、foreign-cwd CLI、拒覆盖通过。保存结果在`reading/first-lm-training-root-verification.json`。恢复验证没有读取报告true值冒充结论。

正式report SHA `b4888e04eff5e5f4921072e7c356efde16b40124c800dcb311513faa4b460b54`；曲线源CSV SHA `7143bcf7cdae0e11f1ee259f270272a2f1aa7552097a4742c34743f33d0e4105`与冻结包一致。plot脚本检查22行评估（11时点×2划分）和sum/count，图中线仅连接观察点。第一次图xlabel和页脚过近，已调整bottom=.27，最终图实际查看。SVG/PNG及来源记录见`first-lm-plot-provenance.json`。

`verify-first-lm-training-published.py`从已集成两页提取6个Python块，在当前项目根以独立进程执行，全部通过；逐字核对6条实际生成样例。结果`first-lm-training-published-snippets.json`。没有伪造生成或用好句替换失败。

## 网站检查

- 91篇文章＋7导航的catalog ID/related/prerequisite图检查通过；build 20.13秒成功；27项JS测试全通过。已有bundle体积提示仍存在，无新的构建错误。
- 本地4198预览启动后立即打开首页核对入口，再进行新页面检查。未部署。
- 390×844手机：701有17处KaTeX，702有14处；0 KaTeX错误，0超出各自容器的display公式，两页整体宽度均390。宽表使用已有内部滚动。
- 两页各6个答案均逐个真实点击展开；循环完成后确认6个open。共12题，页面计数不冒充数学校验。
- 真实点击701下一节进入702，URL与标题正确；701上一节配置指向606。
- 702实际曲线资源以Pages base路径加载，naturalWidth非0；点击打开Viewer，截图确认放大界面，Escape退出。
- 全文搜索“短片段补齐”返回701对应小节，实际点击后URL带正确anchor、标题top=123.71875、搜索框关闭。首次即时DOM采样早于搜索debounce，随后真实列表与点击已验证，无故障。
- 浅/深色手机、1440×1000桌面曲线均查看截图；console/errors为空。浏览器及4198预览已关闭。

实际看过的6张截图在`research/screenshots/`：`first-lm-701-answers-mobile.png`、`first-lm-702-curve-mobile.png`、`first-lm-702-curve-viewer-mobile.png`、`first-lm-702-curve-dark-mobile.png`、`first-lm-search-mobile.png`、`first-lm-702-curve-desktop.png`。

## 结论边界

24条同主题原创文本、train-only字符词表、UNK映射评估、4篇验证和4篇测试；模型没有问答训练，不能据字符PPL声称学习助手已可用。GPU/MPS/混合精度/多卡未运行。主线后续阶段、现代家族专题和相关资料通读继续，goal仍active，未公开半成品。
