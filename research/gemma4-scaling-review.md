# Gemma 4 与架构预算、规模规律：集成审校

2026-09-20，root。本组五篇完成局部内容与网站验收，整书仍未完成，未公开。

## 阅读和独立核查

root完整读完Gemma4三篇、18道答案、Lab40的README/实现/oracles/checks/run，以及primary、交接与冻结清单。29来源与80冻结路径核验；本组作者冻结清单SHA为5f9145e58add198debcee05a561c4544ee5716a6e134a7c235750337b134c869。沿用已有root全文阅读17页v2报告、固定JAX/HF/Unified实现的具体台账，不把本次核SHA重复计成通读。

Lab40的28项行为检查实际通过，独立CLI生成root-review.json与observed完整JSON相等。视觉保留排列与均值反例，音频区分采样率/帧/末尾有效样本，KV区分归一化、缩放、局部RoPE及真实底层存储。1280→800 bytes是紧凑内容变化，同时保留重建K可达1440 bytes，均不是进程峰值。12B视觉前部35.176704M与完整49.922304M分开，公开报告未解释的计数边界保留未知。

root完整读完901/902及12答案、Lab41主程序/检查/独立验证器/config/README和三份原文阅读笔记。26作者冻结文件及三PDF SHA核验；冻结清单SHA为71abeeb4cdd998e9be9db734c79eaa95194e44dca4d1c732fb3c057119fd2f75。三篇原PDF的116页通读由协作者完成，本轮root审读笔记与证据，不冒记再次阅读全文。

Lab41的22项行为检查、6个独立正文Python块、逐矩阵参数计数、601点CSV及独立黄金分割最优解实际复验通过；异cwd、默认不写盘、新目录保存与拒覆盖覆盖于验证器。report SHA为8e7a72e2d81e287bc058d84a3ce6c789209d951271fb5b3665a0f54ade63fa36。6ND与实现前向/反向乘数分开，100步是预算算术而非训练日志。Kaplan/Chinchilla/Data-Constrained的参数定义、计算量口径、损失拟合与重复数据条件分别解释。

规模曲线由预先设定的教学损失函数、固定C=6e16及601点CSV计算，图中明确不是训练结果。第一版指数缺字保留，当前fixed-compute-v2.svg/PNG经实际查看；SVG SHA 3097c9348f8ddb708a1822dde5509939d8f2621704913e79d6c40fbace08ff0d，PNG SHA 6069cf7cbf56e6279244bd51a3234e5bada23b89be65bd2ab63fbd0118824f22，输入与生成程序见architecture-scaling-plot-provenance-v2.json。

## 网站检查

五稿复制至正式docs后，只在集成稿做手机排版修订，不更改冻结作者稿。三条Gemma长公式和两条课程长公式拆行。静态与浏览器数量比较另发现三个紧邻单位M的美元符号数学未解析，将单位纳入公式，并拆开较长的重复数据算术。旧失败报告保留，最终五页共388处渲染数学，与静态计数相符。

127篇+7导航最终build通过，25.65秒。没有JS/Vue修改，未重复无关组件测试；仍有既有大chunk提示，不误记为构建失败或已优化。

390×844逐页检查：无KaTeX错误、无超宽显示公式、无未解析美元符号、无坏图、页面宽390；30个summary真实DOM点击展开。401px内容表位于342px滚动区，没有撑宽页面。最终记录gemma4-scaling-browser-final.json，五张final-mobile截图实际查看。

实际点击902图像打开查看器并用Escape关闭，截图review-scaling-image-mobile.png已看；点击902上一节到901。搜索Gemma 4可见三页并实际点击模型结果，继续点相关带读及Lab40，路由正确。1440×1000桌面点击深色开关，检查Lab40存储表/公式/侧栏/页内目录，无溢出，gemma4-scaling-browser-desktop.json及review-gemma4-final-desktop-dark.png已查看。这是新增五页的局部检查，没有声称全站最终验收完成。

本轮Windows上两次从Python子进程首次启动浏览器因继承输出管道挂起，均中断，没有把它们记作通过；先用直接CLI启动浏览器后再运行编排脚本正常。4211预览及llm0-qa浏览器已关闭。

903/904已冻结待root全文/代码审读，905/906设计已读；Llama论文、OLMo资料调查和Datawhale媒体阅读继续。goal保持active，不创建公开半成品。
