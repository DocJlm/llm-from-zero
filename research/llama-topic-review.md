# Llama八篇的内容与网站集成审校

2026-09-20，root。本次完成2篇模型专题、4篇报告带读、Lab45/46两篇说明的集成，整书仍在制作中。

## 实际阅读与来源

root全文审读八份正文、48题解答，以及Lab45/46各自README、mechanisms、oracles、checks、run；历史稿独立审校见 `reading/llama-history-independent-editor.md`，两Lab与四稿复核见 `reading/llama-labs-root-review.md`。Llama4/Herd最后两稿的来源回核、算术、唯一Python块及图像重排纯函数实际执行见 `reading/llama-final-primary-checks.md`、`llama-final-validation-v3/validation.json`。

root另直接全文读固定Llama4 `moe.py`、`vision/embedding.py`，部分查看 `model.py` 的98—130、206—248、251—276、317—340、408—438行。Herd固定v3物理页6、10、15、16、18、20的提取文字逐页读完。此前Llama1相关原页/卡片/代码范围见 `llama-history-root-reading.jsonl`；本次没有把协作者四份报告244页全文记录改记成root重新通读。

内容审校修正了Llama4两处不存在的源码显示名，实际路径为MoE.forward、Experts.forward和batched_swiglu；分块可见公式限定位置0开始的整段多token前向，不声称固定官方参考已正确实现所有缓存追加情形。Herd的20%分母是所有solutions中初错后修正的比例；30/70样例须注明按token分配；最大模型SFT配置不泛指所有规模。历史稿区分QAT+LoRA与SpinQuant路径、completion字符归一化和参考串Answer:。这些实质修订已纳入作者最终稿并保留原检查历史。

Lab45的21检查、Lab46的25检查及其独立新增参数/随机形状检查已读。算法与固定实验没有改动，未再重复原样执行；没有大模型训练、推理、GPU峰值或吞吐测量。固定原报告数值、CPU小算例、条件资源估算在正文中分别标明。

## 集成与公式

`integrate-llama-topic.py`先逐一核八稿SHA，再一次复制到正式目录。第一次预检发现Herd稿仍在作者修订，退出发生在任何正式页面写入以前；收到最终交接后改用validation-v3，全八稿预检通过才复制。`reading/llama-topic-integration-sources.json`保留原稿及初始正式页身份，最终正式身份见static-final，原作者草稿不改。

正式页补paper原文URL/title、Llama4 family/versions、统一专题分组和模型入口。首轮399处公式真实渲染通过。390px浏览器发现22条过宽公式，主要是多个等式并排；将其分行，长PPO式命名裁剪概率比，KL目标补明简写含义，KV乘法分步展示。Herd的一条中文长标签在第二轮仍宽357px，继续分行。新定义解释产生8条行内公式，最终407处严格KaTeX与实际Markdown渲染计数一致。

最终146篇内容页+7导航build28.90秒通过。构建保留已有bundle体积提示，无前端JS/Vue逻辑更改。先修图、related、元数据、48个答案容器和正文内链通过，见 `reading/llama-topic-static-final.json`。

## 局部网站验收

390×844逐篇浏览八页、实际点击48个练习summary展开。最终DOM使用 `llama-topic-browser-final.json`中其余七页及后续 `llama-topic-browser-herd-final.json`，不把第二轮仍宽的Herd结果写成通过。最终407处数学与静态逐页相符，无原始美元符、公式错误、坏图、页面横向溢出；宽表格在自身342px区域滚动。

实际点击Herd相关链接到家族历史，再点下一节到Llama4；手机搜索“累计平均”，点击“累计平均损失可能掩盖最后一段的困难”到Llama4正确锚点，搜索框关闭。1440×1000打开Llama2并点击切换深色，DOM无宽公式或页面溢出，errors为空；点击站名回首页URL成功。一次PowerShell未给@引用加引号而未执行点击，随后带引号重新点击成功，没有记作网站故障。

8张最终手机首屏、手机搜索结果落点、Llama2深色桌面共10张最终截图均实际查看；另查看过初轮桌面截图。页面首屏、段落和公式可读。4218/4219/4220预览及浏览器已关闭。此处是本批八页的局部验收，不表示整书已经通过发布验收，也未创建公开站点。
