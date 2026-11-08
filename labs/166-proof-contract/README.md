# Lab166　票夹多了两张，检查器怎样认出你证明的是原题

售票员从有 n 张票的票夹出发，再放两张。原题给定函数 refill 和声明 addedTwo，要求交一份对所有自然数 n 都成立的证明。在 examples/Requirement.lean 中，函数定义已经写好，证明位置留着 sorry。打开 Correct.lean 与 ChangedGoal.lean，两者都写了 rfl。前者沿着票数定义得出等式，后者只证明 n 等于自己。单看最后一个词能分清它们吗？

## 先读运行记录

~~~sh
python -B inspect_run.py reference
~~~

这条命令只需 Python 3.10 或以上。它核对题目源文件摘要、每份候选的编译状态、核验器退出状态及对应日志。reference/result.json 给出成对结果，reference/logs 里 compile- 开头的文件来自编译，带序号的文件记录每组比较。完整重放还需要 Lean 和检查器。

## 从源文件到一次判定

准备 Lean **4.29.1**，用 lean --version 核对。按 [SOURCES.md](SOURCES.md) 的原始文件链接将固定版本 Main.lean 保存在单独目录，保持原始字节。在本目录执行下面两行，将检查器路径换成实际位置；如果 lean 没有加入 PATH，给 --lean 传完整的可执行文件路径。

~~~sh
python -B run.py --lean lean --verifier ../tools/Main.lean --out my-run
python -B inspect_run.py my-run
~~~

运行器把每个示例复制为 Exercise.lean，用同一模块名、各自独立的目录编译成 .olean。接下来让检查器分别读回原题与候选的编译产物，重放声明、比较类型并核对公理。输出目录需使用新名字。每种判定都可以打开日志复查。

参考运行中，十份源文件有九份编译成功，包括带 sorry 的原题。十组交卷比较得到三次接受、六次核验拒绝、一次编译错误。这里的两次“十”有不同分母：同一反例文件参加了两组比较，原题文件也会作为核验依据使用。可选的 --timeout-seconds 限制每次本地调用的墙钟时间；系统超时会中止这次运行，不能记成证明错误。

| 候选 | 先看哪一处 |
| --- | --- |
| Correct、Helper | 两者声明相同，第一份直接按定义证明，第二份先写辅助引理再引用。 |
| Requirement、Assumed | 前者交回原题，证明仍含 sorry。后者用新公理 trustMe 断言结论。只搜索源码里的 sorry 会漏掉第二种情形。 |
| ChangedGoal、Renamed、ChangedBody | 分别改变了命题、声明名和已经给定的函数体。第三份能证明 2+n 与 n+2 在自然数上相等，但本题还固定了原函数的写法。 |
| Invalid | 它把 True 的证明填进等式目标，首先要经过 Lean 的类型检查。 |

再打开 FalseRequirement.lean。它声称对所有 n，放进两张票后会有 n+1 张。Counterexample.lean 取 n=0 得到矛盾 2=1，证明整个全称命题不成立。实验对同一份候选做两次核验，一次要求完成原声明，一次显式允许反驳。这个开关应由题目约定决定。

## 自己试一次

复制实验目录，把 Helper.lean 中最后引用的引理名改错，执行 lean examples/Helper.lean，看错误指出了哪个未知名字。改回后再试。原运行器对十组固定输入有预期判定；改变题目或评分规则时，应在副本里记录新预期。只读历史 reference 进行检查也会指出源文件已经变化。

再依次打开 Helper 和 Assumed 的核验日志，找出检查器列出的公理依赖。两者都多写了一条声明，只有一条提供了自己的证明。这里需要追到依赖的声明，光看最后一行的名字不够。

[模型与多卡扩展设计](DESIGN.md) · [版本与来源](SOURCES.md)
