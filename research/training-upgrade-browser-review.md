# 703/704与Lab32局部验收

2026-09-20，root。新增课程两篇；不是第八编或完整首版验收。

## 原稿、实验与独立核对

root全文读完两稿及12题解答、594行训练程序、检查/独立验证程序、README、配置、24条派生原创语料、预登记与交接。作者28文件冻结清单SHA `5c39c9dff2969524b6f0d7e93acb49525e45254c6e500cfd98aaa600680617f4` 逐项复验通过。程序SHA `58e22a4a699bdf60017322d576499c679c8c408d8b7a82b003744e334d52d43e` 未改。

21个unittest重新执行全过。root实际执行独立verify_saved：从保存的float32权重构建float64函数式decoder，独立重建单目标窗口/位置与logsumexp，六项均值的最大差7.96533e-8。真实磁盘第77步恢复123步，完整模型/优化器/RNG/游标/history与正式200步相等；同对象重复恢复和外部cwd CLI也通过；已有目录拒覆盖。详见training-upgrade-root-independent-validation.json。四个集成正文Python块实际执行通过，见training-upgrade-published-snippets.json。CUDA/bf16路径未执行；正文条件命令不是实际GPU测量。

正式comparison SHA `038a4ddc2bd2755926bca1a83c5df64463c833367121a234ed785b7a4f07ef9a`。保留同44,608参数/初始化、同目标顺序/更新数，但输入工作量不同。短8/长32开发NLL5.241078/5.293438；已见开发数据不冒称未见test。独立known/UNK分项说明总分变化，不能删UNK宣布获胜。200步3192目标而不是3200；单seed不推广。

## 集成修改和浏览器

两稿复制至docs，调整少量“合同”等生硬措辞，702相关入口连到703；作者冻结稿不改。首次96篇build21.08秒成功，手机发现704两条显存公式过长，分成aligned两行后再次96篇＋7导航build20.93秒成功。已有bundle提示保留。本次未改JS，沿用上一批27项已通过结果，没有重复宣称本批重跑。

- 两次preview4200/4201均启动后检查首页，未发布。
- 手机390×844：703的5处、704的11处KaTeX，共16；最终0错误、0display公式溢出，整体宽390。
- 两篇各6题真实点击展开；排版修复后704再展开6题核宽度。12个不同答案均检查。
- 703 related真实跳到704、704上一节真实回703；首次selector误加.html没有找到，读实际href改用clean URL后成功，没有改站点路由。
- 搜索“裁剪一次”有对应题目，真实点击结果后锚点正确，top134.015625，搜索关闭。
- 浅/深色手机、1440×1000桌面7张截图实际查看。控制结果表在手机局部横滚，不造成整页横溢；该通用表格机制沿用已有验证。
- errors与console为空；两次preview及浏览器均关闭。

截图research/screenshots/training-upgrade-{control-answers-mobile,results-mobile,gpu-memory-mobile,gpu-memory-dark-mobile,gpu-desktop,search-mobile,gpu-answers-mobile}.png。

## 范围

这轮验证CPU教学程序的数值、比较约定与续训；没有GPU性能、bf16训练、大规模泛化结论。累计96篇仍不是完整首版，不公开。
