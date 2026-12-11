# Lab197　把一份回答拆成几条断言

设想四位读者各收到一张行程卡。每张卡上有四件可以核实的事。先在纸上给四条错消息画叉，试试能把它们放在几张卡上。打开解压后有 `labs` 文件夹的目录。只需 Python 3.9 或更新版本的标准库，练习离线运行，不下载权重。

~~~bash
python -B -X utf8 labs/197-factuality-units/count.py
python -B -X utf8 labs/197-factuality-units/count.py --rows "1/4,1/4,1/4,0/4"
python -B -X utf8 labs/197-factuality-units/count.py --rows "1/1,0/9,-,?"
python -B -X utf8 labs/197-factuality-units/count.py --widths 6 6
python -B -X utf8 labs/197-factuality-units/count.py --judges
~~~

## 手头能查几份

每个逗号分开两份回答。`1/4` 表示这份有 4 条，判错 1 条。用英文符号。`-` 表示没有可核断言，`?` 表示还没判完。若首项就是短横，写成 `--rows="-,?"`。两类都保留在应有份数 `expected` 中，分开记为 `no_claims` 和 `ungraded`。本练习只对判完且含断言的回答计算错误比例。`coverage` 报这些回答占应有份数的比例。这个约定仅适用于本实验。

看 `counts` 的两个数。`affected` 数有错的回答和判完且含断言的回答，`pooled` 数错误断言和全部已纳入断言。`mean_of_rates` 对每份纳入的回答先求错误比例再做简单平均。数值用分数保留，百分数只显示三位小数。分母为零时为 `null`。第一、二次运行，受影响的回答从 1 份变成 3 份，错误断言从 4 条变成 3 条。第三次运行，只有一半回答纳入计算，合并的错误占比是 1/10，逐份平均是 1/2。

## 能否反推每份写了几条

`--widths` 后跟两个 1 到 20 的整数。每组各造 1000 份，组内每份断言一样多。A、B 各自以 54、63 份有错和每千条断言有 19、12 条错为精确目标。`errors_per_answer` 给每份错误条数及对应份数。试试 `3 6` 和 `20 6`，方向相反仍满足目标。`6 5` 会被拒绝，B 只有 60 条错，无法影响 63 份。`width_pairs` 是对全部 400 对候选做的可行性计数，不能当作概率。

`--judges` 用另一组虚构的 A 到 H 八份回答。两人各挑 3 份和 2 份，`by_overlap` 按名单交集大小数有序的名单对。`examples` 各给一种选法。它和前面的四张卡、两组各千份的例子相互独立。

## 证据和许可

四个目标百分数取自 OpenAI [GPT-6.2 in ChatGPT 系统卡图 3](https://deploymentsafety.openai.com/gpt-6-2-chatgpt/gpt-6-2-chatgpt.pdf#page=17)事实密集组的 GPT-6 Sol（10 月 7 日）和 GPT-6.2（11 月 23 日）。两份名单的问题来自 [GPT-6.2 系统卡图 25 及前文](https://deploymentsafety.openai.com/gpt-6-2-astra-sol/gpt-6-2-astra-sol.pdf#page=72)。两处均按 2026 年 12 月 11 日所见版本。手工转录的是展示值。回答、分配算法、缺失处理、代码和练习为本书原创。没有原评测的逐题输入、打分器或模型输出，无法据此恢复原测量。原图与原件未打包。参见包内 `LICENSE.md` 和 `THIRD_PARTY_NOTICES.md`。
