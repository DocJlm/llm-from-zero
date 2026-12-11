# 作业入口、测试调用和调试器的区别

2026-12-11。逐条读了[课程团队第一期公告](https://github.com/datawhalechina/learn-python-the-smart-way-v2/discussions/10)正文和本次 HTML 中 18 个评论正文，包括第 3 章更正日期、代码风格分享延期、停课与复课通知。用[原提交的课程表](https://github.com/datawhalechina/learn-python-the-smart-way-v2/blob/9c683d7209e03a55fe6fba55a713c4cbfbd855f3/docs/Schedule/schedule.md)、[在线课表](https://datawhalechina.github.io/learn-python-the-smart-way-v2/Schedule/schedule/)和各章课后公告对齐链接。三处的六条 Hydro 地址按章节逐一相同。取证保留[页面、评论文字及作业 ID](../manifests/p2s-announcement-20261211.json)，没有复制上游网页和教学代码到本书。

| 课次 | 从开课提醒和课后通知能确认的内容 |
| --- | --- |
| [启航](https://github.com/datawhalechina/learn-python-the-smart-way-v2/discussions/10#discussioncomment-6624309) | 基本输入输出、错误和数学库。公告给出第一次作业名 `chap1_hw`，当时要求注册、加入课程域再认领。 |
| [类型与运算](https://github.com/datawhalechina/learn-python-the-smart-way-v2/discussions/10#discussioncomment-6666977) | 将布尔逻辑列为单独目标。第二轮作业的截止时间与第一轮相隔一周。 |
| [变量与函数](https://github.com/datawhalechina/learn-python-the-smart-way-v2/discussions/10#discussioncomment-6720208) | 多重赋值、作用域和辅助函数在同一节出现，提醒做题时辨认函数的输入和返回值。 |
| [条件](https://github.com/datawhalechina/learn-python-the-smart-way-v2/discussions/10#discussioncomment-6808561) | 嵌套、分支和模式匹配。课后另指向[题库](https://hydro.ac/d/datawhale_p2s/p)，本轮浏览工具未取得该页内容。 |
| [循环](https://github.com/datawhalechina/learn-python-the-smart-way-v2/discussions/10#discussioncomment-7000897) | 复课后用质数搜索讲减少检查次数。 |
| [字符串](https://github.com/datawhalechina/learn-python-the-smart-way-v2/discussions/10#discussioncomment-7070635) | 将转义、对象表示和文件操作放在一起，适合用同一字符串解释打印和保存的差异。 |

公告中的评选规则按三项必做、两项提升描述。不能据此填写每次的实际题名或认定有三十份题面已经核过。没有登录、加入课程或提交作业。六组题干继续保留[未取得状态](foundations-external-access.md)。[2022 年旧站](python-vijos-20261211.md)的题面也不能代替它们。

## 调试课讲了什么，哪些仍没有取得

[Talk 2 预告](https://github.com/datawhalechina/learn-python-the-smart-way-v2/discussions/10#discussioncomment-7070886)按理解错误、打印、断言、IDE 等安排内容。另读[一份学员笔记](https://www.cnblogs.com/Lyanv/p/17882288.html)的正文文字，六张图片没有核读。它将需求理解偏差和实现错误分开，按运行时状态介绍断点、步入和步出。它给出的[文章](https://blog.csdn.net/limafang/article/details/133146469)及[视频](https://www.bilibili.com/video/BV1jk4y1c78E)均与课表对应。原文章和录播正文这次仍没有取得。笔记与公告没有获得原课件的阅读标记。网页内容另有各自的权利归属。

## 用一个错误答案反查运行路径

[实际检查程序](p2s-announcement-20261211.py)对同一固定仓库中的 [hw1.py](https://github.com/datawhalechina/learn-python-the-smart-way-v2/blob/9c683d7209e03a55fe6fba55a713c4cbfbd855f3/homework/hw1.py)做静态计数。12 个测试函数有 108 条断言，`testAll` 直接调用 8 个，覆盖的函数体中有 55 条断言。这里数的是语法树中的语句，未声称实际执行了 55 次断言，也未运行原入口的检查工具。

只取 `testDistance` 的语法树，以自写的恒零距离函数和近似比较器替换依赖。在普通模式下，第一次距离调用就被拒绝。以 `-O` 启动时，距离函数一次也没被调用，末尾仍然打印通过。依照 [Python 断言的定义](https://docs.python.org/3.13/reference/simple_stmts.html#the-assert-statement)，若待测试调用本身只出现在被省略的语句里，观察输出时尤其容易误判。

取[本书调试课](../../docs/zh-cn/course/02-computer-python/exceptions-and-debugging.md)的两个分页程序原文运行。错误程序在普通模式报出第五题需要新页，优化模式被显式的 `__debug__` 检查拦下。对正确版本另在外部核 0 至 10 题的全部返回值，两种启动方式均符合向上取整。

从同一课抽出 `step_summary.py` 和八行 [pdb 命令](https://docs.python.org/3.13/library/pdb.html)。Python 3.13.7 项目虚拟环境、3.12.16 标准库环境和 3.13.7 关闭 site 时都得到 0、0、0.6。两版本断点设置消息的行号分别为 2 和 1，实际均停在第 2 行的第一次赋值前。系统环境直接启动时，在读取调试命令前出现 `AttributeError`。检查到加载的是 pyreadline3 提供的 `readline.py`，缺少 `backend`。没有改动已安装的软件。教材使用项目虚拟环境的命令已经走通。

同日后续补看了学员笔记中的六张图，核了断言、循环停止参数和历史调试器配置。另用 18 组端点与分支对照和本书第二编 12 项子进程检查，对比相同质数输出的不同退出路径。[逐图范围与复算](p2s-debug-images-20261211.md)。原课文章与六组 Hydro 题仍保留未取得状态。
