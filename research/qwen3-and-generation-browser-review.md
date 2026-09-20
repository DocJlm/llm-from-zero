# 505/506、Qwen3 三页与采样交互验收

日期：2026-09-19。新增五篇后，本地正文75篇，另有7篇导航。全文首版尚未完成；没有建立公开半成品或部署。

## 内容与证据

root完整审读采样、PPL、Qwen3模型/带读/实验五篇及30道练习解答；也读了PPL编码路径折叠说明。完整读取Lab23/24主程序、检查、README、模板脚本和维护验证器。Qwen3 v1原报告35页文字与全部页面此前已由root读完，记录见`reading/qwen3-primary.md`。作者本轮直接复读的页段另外记录，不混为所有协作者均全文阅读。

Qwen模型范围为2025首发命名八款，固定仓库文件为2025-07提交。现代Qwen其他分支调查尚未全部完成。报告的KL方向等未知保持未知；GPU小时只解释共同离线蒸馏起点之后的对照。Lab24原样配置保留独立Apache许可、版权行与逐仓库固定来源，根通知已补充。

本轮另完成GPT2018原论文12页全文与所有页图阅读，见`reading/gpt-2018-primary.md`。gpt-oss报告与实现由研究协作者另写范围记录，本验收不将其算成已完成课程正文。

## 实验与独立复算

- Lab23：23项行为检查通过，4个正文/README原创Python块独立执行通过。正式报告SHA `6203a0b2706b46f37becf980df5bfc8d2851591d5ab3e20f78a9d9c50148ee43`；主程序SHA `5c6979efd4c013b34427b675f075ae14ebd5182436c4f4284ddd9d692456d611`。
- root新增`research/verify-language-generation.py`，用独立转录的有理数条件表与60位Decimal，按报告记录的随机数复算22个实际采样步骤和5种窗口协议；不调用Lab23函数生成期望值。所有步骤概率、选择、前缀、停止原因及NLL/PPL一致。
- 另实际调用本地Transformers4.57.6 / Torch2.8CPU的ForCausalLMLoss，未加载权重。两行标签错位后有效目标5项，原有效数减batch得到4项。实际损失1.322535514831543与Decimal期望1.3225355001128924相符（容差2e-7）。这是固定版本及该掩码条件的反例，不泛指所有框架/损失均错误。
- Lab24：16组检查、5个正文代码块、八型号独立矩阵形状/重复模块计数及候选组合枚举通过。正式报告SHA `a753ac0dd13c3d6c109c02b45aae0aefae170022f2715c07ab9a0f43692c1801`；程序SHA `41bd0fa05805ff178342a4eed9553ad7eef3b9a4e6bdeed9b19e2b363a609b9b`。root重跑原配置probe：8型号、14模板案例、151669词表条目与267额外权重行通过，无模型权重。
- 未进行预训练、Qwen生成、真实语言能力基准、GPU显存或吞吐测量。模板渲染与配置算术不冒充这些结果。

## 网站和交互

新增`SamplingLab.vue`及对应纯函数，使用明确的四候选教学概率。控制温度、top-k、top-p以及用户指定的CDF抽签值，展示处理前后概率；没有调用模型或伪造随机结果。三项新增JS检查包含75种可见参数组合、手算温度/过滤结果、CDF端点和零概率。加既有21项，共24项通过。第一次检查用严格浮点相等导致0.4与0.4000000000000001失败，修为1e-12容差并保留三项非零断言；没有为通过测试修改算法。

移动端发现相关ID只有目录校验、未全部变成文末入口；因此新增`RelatedReading.vue`，由已校验catalog解析frontmatter.related，在doc-footer-before显示“相关讲解与实验”。实际点击手机Qwen论文→Lab24、采样→PPL成功；桌面/手机共用同一入口。不是仅增加不可见链接。

实际浏览器检查：

- 390×844、1440×1000，浅色/深色。五页正文与整页宽390；最终KaTeX错误和超宽展示公式均0。数学节点数：Qwen模型20、论文21、实验30；采样51、PPL45。
- 首次Qwen实验两式宽351/348超过342容器；采样两式422/423。均按加项分行，数学不变。最终新构建下复查两页，无超宽。
- 30个练习答案全部通过实际滚动和点击展开；PPL另一个深入说明也展开，31个容器均由DOM确认open。Qwen模型的图定义折叠不算练习答案。
- Qwen训练分支图桌面完整查看；手机容器340、图423，具有tabindex=0，实际聚焦后ArrowRight使scrollLeft从0到40，图旁有横向滑动提示。
- 采样温度0.5实际显示72.46/18.12/6.52/2.90%，抽签.62选A。恢复原分布，再设k2/p.6显示100/0/0/0。再次恢复，用键盘End把抽签值调到.99，选D，区间[.9,1)。重置按钮、select和range均实际操作。
- Ctrl+K搜“错位后，直接数有效标签”，唯一结果实际点击到PPL对应锚点。控制台与页面错误列表为空。
- 预览4186/4187/4188每次启动立即验证首页；每次构建前停止旧预览。最终构建17.58秒，75正文+7导航，ID/先修/关联检查通过。既有大chunk提示仍在。所有浏览器与预览已关闭。

工具层失败未计成站点成功：PowerShell裸@e7被解释为变量；响应布局改变后旧ref失效；移动端点击隐藏侧栏链接被拒绝；初始写着qwen3-lab-mobile的截图实际仍在论文页，后已在正确Lab页重新截图覆盖。后续改用可见正文/文末实际链接并验证URL与标题。

截图在`research/qa/`，root逐张查看：qwen3-model-mobile、qwen3-paper-mobile、qwen3-lab-mobile、qwen3-related-mobile、qwen3-training-routes-mobile、qwen3-training-routes-desktop-final、qwen3-lab-formulas-mobile-final、sampling-interactive-mobile、sampling-keyboard-mobile-dark、sampling-interactive-desktop-final、perplexity-mobile-dark、perplexity-search-anchor。较早移动图出现横向裁剪正是可键盘滚动容器；最终桌面图包含全部训练分支。

验收只覆盖本轮修改及其页面，不宣称其余尚未制作阶段或全站首版已经完成。
