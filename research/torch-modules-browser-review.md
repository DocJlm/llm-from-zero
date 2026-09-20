# 第四编404–406：正文、实验与局部网站验收

日期2026-09-19。根代理负责；范围为三篇新正文、lab13及初始化图。407同期已落盘，但不计作本次内容验收。完整首版仍未完成，没有公开发布。

## 独立审读与数值

根代理逐行读完404–406和18道答案，随后核读405新增的sigmoid+BCE整体梯度提醒。非方阵Linear方向、Parameter/普通Tensor/buffer区别、共享参数计数、ReLU二阶矩推导和独立假设、GELU导数、六层正齐次缩放、回归首步/第二步及错误梯度累积均逐项核对。

完整读取lab13主程序、27组检查、README、独立验证器及阅读范围记录。在既有Python3.12.10/Torch2.8.0+cpu/NumPy2.5.3环境实际运行 `torch-modules-validate.py`：10个独立正文Python块、27组行为/数值检查、100条正式更新和21项初始化观测复算通过。没有重写正式report/CSV，没有更改共享依赖。

`plot-initialization-signal.py`先核正式脚本SHA、21个点和三组精确缩放关系，从正式report绘制PNG/SVG。所有点来自实际初始化观测，横轴为层数，纵轴为二阶矩的对数刻度；没有训练目标和训练曲线。图已完整查看，网页caption明确这些条件。README输出示例改为已忽略的 `labs/runs/lab13-first`。

## 构建与实际浏览器

初次生产构建14.94秒，最终14.06秒；catalog均48篇正文+7导航页。这里包含同期407初稿，因此**48不是本轮已完成内容审校的数量**：前44篇加本批3篇，已做逐批局部验收的是47篇。元数据、先修关系和关联路径构建检查通过。20组既有JavaScript检查通过；超过500kB的chunk提示仍存在。

按agent-browser流程先验首页，再从系统课程目录进入404，通过页尾进入405、406。390×844下展开全部练习：404有6个解答，405为6个解答+1个深入框，406有6个解答。首次405 sigmoid和导数同一行393px，406第二步梯度在答案容器中342px/可用304px；已分行。406最后w/b/L也预先分行。最终404/405/406各11/93/29个KaTeX表达式，错误0、超宽展示公式0，页面宽均390。

文章h1加入 `text-wrap: balance`，在本次浏览器确认支持并检查手机标题。它只调整换行，不更改内容或锚点；没有据此宣称所有浏览器一致。

404参数表342px完整显示。405数值表401px、容器342px，实际键盘ArrowRight后scrollLeft=40，可横向阅读，页面本身不横向溢出。新图加载成功，点击打开Viewer，八个控制标签为中文，放大后图宽约386px，Escape关闭。手机深色和1280×850桌面图文均已查看。

Ctrl+K搜索“二阶矩”，第一项为405第4题，实际点击进入对应锚点；解答通过真实summary点击打开，确认open=true。目录、先修与页尾前后跳转实际可用。本批没有重测所有旧交互或系统剪贴板。

## 重建预览的异常与修复

第二次构建时旧preview进程仍存活。首次打开新页面出现无样式、MathML与HTML重复可见，document宽568、h1 textWrap为wrap，不能算通过。关闭旧preview并在新端口4174启动当前dist后，先重新验首页：内容749字、2张样式表、宽390、无错误覆盖层；再复查三章公式和布局，均恢复正确。浏览器console/errors命令最终无输出。保留这段异常记录，不因最终修复而删掉失败过程。

检查后已关闭浏览器，preview进程51153和14870均通过Ctrl+C结束。初次点击未加引号的PowerShell `@e6` 被当作变量，未发生导航；改用引号后正常。一次截图命令返回仍运行session，首次图片读取失败；等session完成后已实际打开并检查图，不把失败调用当作截图审查。

## 已实际查看的截图

- torch-modules-home.png / torch-modules-home-final.png
- torch-modules-404-mobile.png / torch-modules-404-mobile-final.png / torch-modules-404-table.png
- torch-modules-405-mobile-plot.png / torch-modules-405-viewer.png / torch-modules-405-mobile-formula.png
- torch-modules-405-dark-plot.png / torch-modules-405-desktop-plot.png
- torch-modules-406-mobile-top.png / torch-modules-406-balanced-title.png
- torch-modules-406-answer-before.png / torch-modules-406-mobile-answer.png

最后一张406解答截图初次拍到旧预览无样式，重启后以最终同路径截图替换；本记录明确前次失败。数值实验的正式产物未覆盖。

## 下一步

407–409与lab15继续制作。DeepSeek-V3原文和lab14为独立工作，尚未进入本批网站页验收。完整家族、全书和线上发布仍有大量工作，不标总goal完成。
