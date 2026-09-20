# 503/504 与 Constitutional AI 三页验收

日期：2026-09-19。范围为本次五篇新增正文与小实验；完整首版、当前 Claude 全家族调查仍未完成，未公开发布。

## 内容及原文

root 完整审读 Embedding、下一token目标、Claude模型/论文/实验五页及30道练习解答，也完整读取两套实验主程序、检查、README和验证器。503/504承接Lab20原创BPE编号，内容独立于easy-vibe。

CAI作者已读固定v1全部34页文字与图表。root独立复读原PDF第6—14页全部文字和同页渲染图，完整读取作者笔记；不将作者范围冒记成root全篇阅读。发现并修正图5评估器：三列分别是按无害性、帮助性、混合比较训练的52B PM，不能称同一PM的三个输出。正文、笔记和台账已同步；图7同一无害性PM说法保留。专题明确2022历史研究、2023原则说明与2026更新入口的区别。

## 实验复验

```text
.venv/Scripts/python.exe -B -X utf8 research/reading/language-objectives-verify.py
python -B -X utf8 research/verify-constitutional-feedback.py
```

Lab21：9个独立正文Python块、22组检查通过；NumPy独立重做分词、13个有效目标、mask、共享梯度和一次SGD的全部参数/logits/loss。正式报告SHA为`95ee4c36693a9201c34dcdcebdb2970209a75dc1fcd22e774b85e5f41530bce3`，程序SHA为`44de3557d5f2de7875da89be079c69956dd0702bba0cf2a7c6bb7d76591ec9ce`。损失5.604626351770514→5.60132337479518，仍高于均匀预测，不作能力结论。

Lab22：15组行为检查通过。root另以60位Decimal的独立二项概率/BCE重算6组正式更新、40组构造输入与两个参数梯度；中心差分最大误差7.661904444233869e-11。程序SHA为`8866dec7356897de2850393dc46121320f2a1a6282faa7bdcfc90cf06af9b176`，报告SHA为`1227dcff87d06bebc23b2c1ccb676a884894f1641e59a3aa65480f1adbe70b85`。只更新两个分数，没有语言模型、真实裁判输出或策略RL实测。

原创偏好损失图由`research/plot-constitutional-feedback.py`按正文公式生成，三个目标各401点。CSV与生成器SHA见`reading/claude-constitutional-loss-figure.json`；最小点符合log-odds手算。图中明确标注构造数学曲线，不是Claude训练数据。

## 网站与失败修正

- 初次70正文+7导航构建16.96秒。504手机三条显示公式宽394/405/365px，容器342px；条件概率/负对数等式分行，梯度拆为有效位置公式与忽略位置说明，数学不变。
- 最终构建17.18秒，catalog ID、先修与关联检查通过。既有大于500kB chunk提示仍在。共享JS未改变，未重复上一批已通过的21组JS测试。
- 390px下五页正文宽均390，KaTeX错误与最终超宽显示公式均0。503有75处数学，最终504有56处；Claude模型/论文/实验为21/7/56处。
- 实际点击首页→模型目录→Claude专题→论文→实验，503下一节→504。中文搜索“文档拼接后多出来的一道假题”，点击唯一结果到正确锚点。
- 30个答案最终均实际展开并读取DOM确认。工具对部分屏外目标返回Done但未触发，未算成功；显式scrollintoview后再点击，503最终6项全开，504缺的一项也已补点确认6项。没有把工具定位问题误判成应用故障。
- 新图实际打开Viewer、点中文放大按钮，图像宽351→386.09375px，再Escape关闭。手机正文和1440×1000桌面深色实际查看；控制台与错误列表为空。
- 预览用4184/4185新端口，重建前停止旧进程，每次启动后立即验证首页。浏览器和两次预览均已关闭。

截图在`research/qa/`。已实际查看：claude-model-mobile、claude-paper-mobile、claude-lab-mobile、claude-curve-mobile、claude-curve-desktop-visible-final、embedding-mobile、embedding-answers-mobile-dark-final、next-token-formula-mobile-final、next-token-desktop-dark-final、language-objectives-search-anchor（均PNG）。中间claude-curve-desktop-dark实际显示答案，不作曲线证据；初次截图目录不存在后已补建重拍；旧next-token-mobile在公式修改前，不作最终公式证据。

累计70篇正文分批局部验收，不等于完整首版。其余课程、家族演进、原文和Datawhale资料仍在继续，未公开。
