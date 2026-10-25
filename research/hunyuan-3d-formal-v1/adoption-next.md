# 混元三维正式页之后

本批接650d2ba0，上一Goal轮为progress。五篇混元三维候选和Lab154已正式集成，本地验收通过；正式355正文+7导航。整书Goal仍active，仓库保持私有，未上线Pages。

新页：`docs/zh-cn/models/hunyuan-3d.md`、`papers/hunyuan3d1/2/21/25.md`与`labs/star-surface.md`。新增SurfaceEvidenceLab、SharedMaterialLab与441静态资源；练习包2014成员、约65.16MB。全部源/数据/质量边界及错误记录见reading/hunyuan-3d-formal-v1.md和本批acceptance。

真实短训练质量没有被改写：共享/A/B无零面，C验证/测试共同像素率0/4，三维联合率null；三seed缺29/43，均值为空。CPU5000/GPU20000步仍设计。包外新增6encoder/64query、0训练更新，原Lab2118文件不变；此前Gloo初始化失败没有被说成已修复。

直接继续：

1. 按`research/model-source-inbox.json`中混元“三维与世界表示”的既有定位，核对World2原文身份/版本，再取得并真实阅读正文、图表及采用链。当前只有旧身份/摘要定位，不能把已经读完的四份Hunyuan3D报告或World2仓库README当作World2全文。若涉及World1/WorldMirror或其他必要世界表示资料，按相关性主动调查，不以下载替代阅读。
2. 完成世界表示专题/带读及原创有明确观测边界的实验设计后，继续混元翻译/专用、其余模型家族、17方向与Datawhale逐篇任务。不要因一个家族有多篇正文就认为该家族全部完成。
3. 全书最后仍须做内容/阅读台账、实验、链接/公式/检索/交互/移动阅读、来源新近性与公开发布逐项验收。只有这些全部通过并实际公开仓库及Pages后，才能标Goal complete。

本次自身浏览器和4214预览已关闭，包外临时目录仍保留，位置见package-owner.json。没有新代理、上游权重下载、依赖安装、模型API、GPU或云费用；旧1503–1514审阅/B试听事项不扩用。输出与源同步采用持续私有commit/push授权，公开部署授权留到完整首版验收后。
