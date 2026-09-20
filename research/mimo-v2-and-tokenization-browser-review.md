# MiMo-V2 与文字表示：分批审校记录

日期：2026-09-19。新增三篇 MiMo-V2-Flash 模型/论文/实验，以及第五编501、502，累计65篇完成逐批局部验收。完整首版、全模型家族、全部资料通读及公开交付仍未完成，没有公开部署。

## 内容与证据

根代理完整审读MiMo-V2三篇正文、18题解答、Lab19三文件、配置证据和协作者研究/交接。原报告根代理本批实际读物理6、7、12、18页文字和页图；31页全文及图像阅读由训练资料组独立完成，systems组又读19页文字/13页图像并审阅全部文档和Lab。不继承他人阅读状态。详细记录为reading/mimo-v2-flash-v2-full-reading.md、mimo-v2-independent-review.md。

独立审校发现两处实际错误：45.4到58.3的差应为12.9个百分点；附录图8红轴是关键词检测到的疑似git-hack尝试次数，绿轴才是resolved比例。已修，并明确图8对象Qwen3-32B。教学算术未伪称训练、模型生成或吞吐测量。

根代理固定下载并核对HF配置commit 1afd314a2406c282e0956375c34a676501c78649，原始SHA为3f04b3a6c7edc7062e2501dd83a7726c73a1a0383494c7dd4a8a9ab6ca046d79。research/verify-mimo-v2.py以50位Decimal独立复算反向KL与中心差分、三组sink、从配置逐层分别累加K/V，核对正式report与主程序冻结SHA；5段正文Python和16组检查通过。另一个审校器60组有限差分/停止梯度/阈值反例通过，误差不超过1.42e-10。没有下载权重或运行完整模型。

新增原创v2-sink.png/svg由research/plot-mimo-v2-sink.py读取正式report生成，核对输入SHA；表示构造分数的权重分配，不表示实测训练效果。初图图例/标题重叠、次图标题裁剪均修正，最终手动边距版本原图与网页实际查看。

501/502两章、12题答案、Lab20主程序/20项检查/README/数据/环境文件、研究笔记及验证器均由根代理全文核读。草稿移入docs/zh-cn/course/05-text-language，修README末段未配对代码标记。重新执行tokenization-foundations-verify.py，7个正文块各自独立进程、README加载示例、20项行为检查通过，独立复算全部两轮计数、五条编码、七个Unicode固定例和六个规范化例。实际输出保存在tokenization-foundations-validation.json；正式report保持不变。正文明确字素簇例子不是完整分割算法，测试不冒称证明所有Unicode规则。

## 公式渲染修复

MiMo公式A_{{\rm ORM},t}在KaTeX的MathML注释中保留双花括号，Vue误当模板表达式，导致第一次63页构建失败。math-output.mjs给渲染结果外层加v-pre，保留MathML、显示数学键盘属性和现有错误检测。新增真实Vue编译回归检查，内联/块级嵌套花括号均不得生成插值，21组JS检查通过。

修复后63篇+7导航构建16.35秒通过；移动第五编并将MiMo三条长公式拆行后65篇+7导航构建16.17秒通过，ID/关联/先修图通过。仍有大于500kB的bundle提示，未据此宣称最终性能验收完成。一次工具结果被上下文截断，未拿缺失输出当成功；随后重新实际运行21项检查与63页构建取得上述结果。

## 浏览器与移动端

预览4182、4183分别验证首页，meaningful内容、导航、样式与截图正常，浏览器console/errors无输出。首页→模型目录→V2模型→原文带读→CPU实验为实际链接操作；501→502为实际下一节；Ctrl+K搜索“编码时要记住合并顺序”唯一结果实际点击进入对应锚点。

五篇在390×844检查页面宽度均390，无KaTeX错误。MiMo模型初有三条超宽公式，拆行后全部0；数学数为模型42、论文24、实验24、501为1、502为0。各篇六个答案均实际打开检查；502跨页时保留部分details状态，第一次逐项切换后只有5个打开，读取状态后补开，最终6个true，不将第一次操作计作全展开。

sink图原图、网页与Viewer均查看；八个中文控制可见，放大后宽386.09375，Escape关闭。模型资源表401/342px，用实际snapshot ref聚焦再ArrowRight，scrollLeft为40，页面未横向溢出。MiMo包含ORM嵌套花括号的最终手机公式实际可见，无Vue插值或错误，MathML注释保留原式；桌面和手机深色截图实际查看。501/502手机正文、502桌面深色、搜索结果和锚点截图实际查看。

操作中的两次selector尝试未定位预期内容：find不支持scrollintoview动作；:nth-match表达式返回Done但后续DOM位置未改变。含orm或resource但无visible后缀的中间截图实际停在sink段落，未据其文件名声称看到目标。重新读snapshot，用e511/e503实际ref操作后，*-visible截图才作为公式/资源表证据。一次find nth参数顺序错误已按工具用法修正，无站点代码改动。

主要截图在research/screenshots/mimo-v2-*、tokenization-*、mimo-tokenization-home.png。最终使用mimo-v2-orm-mobile-visible.png、mimo-v2-orm-desktop-visible.png和mimo-v2-resource-mobile-visible.png。预览31528/65652已停止，浏览器关闭。
