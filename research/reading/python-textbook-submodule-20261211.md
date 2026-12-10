# Python 课表里的 textbook 指向哪本书

固定第二版仓库的根树中，`textbook` 是模式 160000 的 Git 子模块，指向第一版同名仓库的历史提交 `f2eab623`。本项目单独锁定的第一版则是 `1fffb6f4`，两份树的文件路径没有交集。历史树有 19 个 blob，独立第一版清单有 14 个。此次取回 19 个历史文件并逐个校验 Git blob；其中 10 个文件在第二版父仓库另有相同字节。历史树没有独立许可文件，图和 Notebook 留在忽略目录。[子模块清单与父版同字节文件](../manifests/python-textbook-submodule-20261211.json) · [父仓库固定版本](https://github.com/datawhalechina/learn-python-the-smart-way-v2/tree/9c683d7209e03a55fe6fba55a713c4cbfbd855f3)

另查全部 29 个 Datawhale 固定提交的递归树，每份响应均完整。15,434 个普通文件的路径和 blob 与既有清单相符，唯一的 Git 子模块入口就是这一处。树的核对解决的是清单会不会漏掉整本嵌套教程；正文阅读按下面的实际范围登记。[逐仓版本和树响应](../manifests/datawhale-gitlinks-20261211.json) · [清单核验程序](datawhale-gitlinks-20261211.py)

## 第零章的 22 个 Markdown 单元

按序读完安装清单、Windows 安装选项、PowerShell、两种换源、环境创建与删除、Jupyter、硬件与框架检查、云端入口。两张原版安装窗分别勾选当前用户安装，以及创建快捷方式、注册默认 Python、结束时清理缓存；加入 PATH 一项未勾选。另看了 PowerShell 确认窗与驱动信息条。后两处在本 Notebook 中保留了父仓库的相对图片路径，子模块有相应图像且 Git blob 相同。驱动条写 536.23 和 CUDA 12.2；后面的示例指定安装 PyTorch CUDA 11.8，又用框架调用检查可用性。图、环境包和实际运行各有自己的证据。此次只读这些历史步骤，没有修改系统设置或安装其中的环境。[安装章原件](https://github.com/datawhalechina/learn-python-the-smart-way/blob/f2eab623fab2ac0b5e20753e9474a8222aa1edff/notebook/chapter_0-Installation.ipynb)

## 第一章的 52 个单元

完整读了 24 格 Markdown 和 28 格 Python 源码，以及随格保存的输出。讲义先用 C、B 示例引入第一行 Python，再依次讲注释、输出分隔符和结尾、字符串重复、格式化输出、三类错误、输入转换以及导入模块。查看了入门页中的训练师教学图和人物配图。原件第 11 格最后的三引号内容在 Python 语法树中是字符串表达式；脚本执行时它不会打印，而 `#` 注释不会生成这个表达式节点。第 48 格的 `math.gcd` 也只是求值，写成脚本时需显式打印才会输出。[启航章原件](https://github.com/datawhalechina/learn-python-the-smart-way/blob/f2eab623fab2ac0b5e20753e9474a8222aa1edff/notebook/chapter_1-Getting_Started.ipynb)

25 个普通代码格按原序在本地 Python 运行，对输入格提供固定字符串。第 33、34、39、45 格分别触发语法错误、除零、字符串除以整数的类型错误和尚未导入模块的名称错误。第 35 格顺利打印错误等式，展示逻辑错误与异常的差别。使用两个空格分隔的输入仍能得到两个值，源代码的无参数 `split()` 会合并连续空白。另提取并调用两格交互中的函数体，验证加法和角度转弧度后求正弦；没有把这两次调用计作图形控件走读。[逐格映射、实际运行与例外](python-textbook-submodule-20261211.json) · [复核程序](python-textbook-submodule-20261211.py)

第 31 格在 Notebook 内嵌洛谷 P1000。本轮直接阅读了公开题面、无输入约定和字符画输出，保留首行前导空格并逐行写出。22 行内容逐字节核对，只在最后另写一个换行；没有提交到评测系统。结尾的浮点视频只登记为外部补充，未计入观看。这个站外题与课表中的六组 Hydro 作业是不同入口。[洛谷 P1000 原题](https://www.luogu.com.cn/problem/P1000)

子模块入口页的目录只列上述两章，进阶栏标为筹划中。两章和第二版的同名幻灯 Notebook 比较，安装章 22 格中没有整格源文本完全相同，启航章 52 格中有 32 格在父版出现完全相同的类型与文本。相同格逐项列出父版位置。新增记录覆盖子模块的两份正文；原有固定仓库的 544 个 Notebook 路径及其处置计数保持各自口径。
