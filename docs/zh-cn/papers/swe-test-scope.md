---
id: paper-swe-test-scope
title: 带读 SWE-bench Verified 复查，修好了为什么还会扣分
description: 核对 138 道题怎样选出，沿两份真实测试补丁分清函数名、零余数和评分清单，再判断训练暴露和运行环境能解释多少。
kind: paper
part: 软件工程代理与评测
order: 395
originalTitle: Why we no longer evaluate SWE-bench Verified
originalUrl: https://openai.com/index/why-we-no-longer-evaluate-swe-bench-verified/
sourceChecked: 2026-12-11
code: labs/165-repair-submissions/compare_verified.py
prerequisites:
  - id: course-scoring-text-and-code
    title: 答案怎样从文本变成分数
    link: /zh-cn/course/14-evaluation-reliability/scoring-text-and-code
related:
  - course-evaluation-contamination
  - course-comparing-uncertain-scores
  - model-claude-repairs
  - paper-devstral-agents
  - lab-repair-submissions
sources:
  - title: Why we no longer evaluate SWE-bench Verified
    url: https://openai.com/index/why-we-no-longer-evaluate-swe-bench-verified/
    version: 2026-02-23，抽题、两类测试、暴露探查和结论
  - title: SWE-bench Verified 公开题集
    url: https://huggingface.co/datasets/princeton-nlp/SWE-bench_Verified/tree/c104f840cc67f8b6eec6f759ebc8b2693d585d4a
    version: c104f840，Pylint 4551 和 SymPy 18199 的题面、测试补丁和两份评分列表
  - title: Infrastructure noise in agentic coding evals
    url: https://www.anthropic.com/research/infrastructure-noise
    version: 2026-02-05，Terminal-Bench 2.0 与 SWE-bench 资源对照
---

# 带读 SWE-bench Verified 复查，修好了为什么还会扣分

老师出了一道题，让你的程序在图上标出每个变量的类型。你给出了正确的图，评分程序却在画图之前就停了。它在寻找一个叫 `get_annotation` 的函数。你把这段工作交给了另一个函数，题面也没规定要叫什么名字。

如果把这次失败记成“不会读类型”，下次改进时就可能教错地方。这是 [OpenAI 复查文](https://openai.com/index/why-we-no-longer-evaluate-swe-bench-verified/)中第一类问题的简化版。读这篇文章，手边最好有四张纸，分别记下**用户要求、测试改动、评分清单、当次运行记录**。有一张拿不到，就让它空着。

## 先圈出 59.4% 的分母 {#sample}

SWE-bench 的题来自真实软件项目。它把一条已经有人处理过的问题交给模型，提供修复前的代码，要求模型提交修改。人类当时提交的合并请求称为 PR。一个 PR 可能一次处理了好几件事。若出题人只挑其中一条问题描述，却沿用整个 PR 的测试，会发生什么？

原文先介绍两轮人工检查。留意它们在回答不同的问题。

| 检查 | 怎样挑题 | 怎样复核 | 能读出的结果 |
| --- | --- | --- | --- |
| 2024 年挑选 Verified | 从 1,699 道候选题开始 | 每题由三位专家独立检查 | 最终选入 500 题 |
| 2026 年报告的复查 | 取 o3 在 64 次独立运行中没能稳定解决的 138 题 | 每题至少六位工程师独立检查，发现的问题再交另一组复核 | 这批题中，59.4% 存在实质性问题 |

$138/500=27.6\%$ 是查了多大一部分。复查结果中有 35.5% 限制了具体实现，18.8% 额外要求题面未提的功能，另有 5.1% 属于其他问题。三项相加才是 59.4%。这些百分数的分母都是那 **138** 道题。

假设你想知道整班的作业有几成题意不清，却专挑同学们反复做错的题检查。即使把这些题逐字读过，剩余题的情况仍然未知。这里同样不能把 59.4% 乘以 500 去估算全套题的缺陷数。再多请几位审查者有助于核查单题，却不会自动改变抽题方式。

## 第一题，测试把一种写法当成了要求 {#name}

翻到文中 Pylint 的例子，题号是 `pylint-dev__pylint-4551`。Pylint 项目有个工具会把代码里的类和属性画成图。下面的短例子演示题意。

~~~python
class Parcel:
    def __init__(self, label: str = None):
        self.label = label
~~~

`label: str` 提示读者，这个标签准备放字符串。`= None` 表示创建包裹时可以暂不提供标签。只看默认值，工具就会错过类型提示。用户希望图上能显示标签的类型。至于先读出所有提示再画图，还是画到一个属性时再去查，用户没有规定。

看原文中贴出的测试改动。测试文件从指定模块导入 `get_annotation`。如果提交者换了一个内部名字，测试收集阶段就可能报导入错误。原文给出了这样的报错片段。在固定题集里也能核对，题面没有写这个名字，测试补丁却明确导入了它。

**怎样改题？** 若维护者承诺以后让其他程序调用这个函数，就把完整的调用方式、输入和返回值写进题面。若用户只依赖图上显示的内容，可以输入带注解和不带注解的两段代码，检查相应属性的显示结果。哪种方案更合适，取决于要维护的接口。

## 第二题，测试多考了几件事 {#zero}

再读 `sympy__sympy-18199`。题面举的例子要找这样的整数 $x$，它的五次方与 $17\times17$ 除以 17 后余数相同。右边余数是 0，$x=0$ 显然符合。原来的求根函数恰好漏掉了它。

只需从 0 试到 16。再大 17 的数与原数有相同的余数，它们的五次方也一样。Python 的 `pow(x, n, m)` 直接算 $x^n$ 除以 $m$ 的余数。下面三行调用分别对应题面的例子和同一测试补丁中另外两项期望。

~~~python
def roots(a, n, m):
    return [x for x in range(m) if pow(x, n, m) == a % m]

print(roots(17 * 17, 5, 17))  # [0]
print(roots(1, 3, 8))         # [1]
print(roots(4, 4, 9))         # [4, 5]
~~~

最后一行可以心算。$4^2=16$ 除以 9 余 7，$7^2=49$ 除以 9 余 4。又因为 5 和 $-4$ 除以 9 同余，取四次方后也同余。这样，4 和 5 都符合。**只加一句“别漏掉零”能保证这两项也修好吗？** 它们要求的余数分别是 1 和 4，处理零余数的分支根本不会被用到。

原文追到这次 PR 同时处理的三个问题。教材再回到[固定题集](https://huggingface.co/datasets/princeton-nlp/SWE-bench_Verified/tree/c104f840cc67f8b6eec6f759ebc8b2693d585d4a)，用题号找到相应行。顺着下面的字段名读，能发现另一处容易误数的地方。

| 字段 | 它能回答什么 | 这道题实际写了什么 |
| --- | --- | --- |
| `problem_statement` | 交给解题者的要求 | 零余数时漏掉了根 0 |
| `test_patch` | 评测时准备加入或改变什么测试代码 | `test_residue` 新增七条直接检查求根函数的断言，另一个文件还改了 `test_solve_modular` |
| `FAIL_TO_PASS` | 希望从失败转为通过的测试名 | 只列 `test_solve_modular` |
| `PASS_TO_PASS` | 希望继续通过的测试名 | 共 113 个，不含 `test_residue` |

断言就是“我期望这次调用得到某个值”的检查。七条里有两条检查零余数，其余五条检查非零余数。上面余数为 1 和 4 的两个小算式来自另一个文件的 `test_solve_modular`。这说明即使只追评分清单点名的修复测试，也能遇到题面没提的情形。

一条测试函数里可以放好几条断言。一个题号下也可以要求多项测试全部通过。七条新增断言不能当作七道题，也不能光凭清单未列某个名字断定运行时从未执行它。程序当时收集到了哪些测试、在哪里停止，需要当次测试命令与日志才能确定。

将多出来的检查单列，给同一份提交分别填“满足原要求”和“通过扩展检查”。按[失败记录的写法](/zh-cn/labs/failure-evidence#_5-比较五种情形-保留方向)保留没法判断的格子。缺了执行环境时，仅凭题面能发现要求不一致，却还不能写下这次运行的退出状态。

## 在回溯里找到真正计分的那一行 {#scored-line}

现在可以补上开头的第四张纸。以公开的 Sonnet 4 提交为例，打开[这道题的测试输出](https://swe-bench-submissions.s3.amazonaws.com/verified/20250522_tools_claude-4-sonnet/logs/sympy__sympy-18199/test_output.txt)。这里的证据来自这份提交，和复查文作者自己的运行要分开读。

1. 看第 329 行的命令。`test_residue.py` 和 `test_solveset.py` 两个文件都在本次测试范围内。
2. 看第 483 至 486 行。`test_residue` 检查 $x^{31}\equiv29\pmod{74}$ 时抛出异常。74 能被 2 和 37 整除，程序提示尚未实现这种合数模数的处理。读到这里不能断定后面的断言也执行了。
3. 找到第 504 行。`test_solve_modular` 在检查 $x^3\equiv1\pmod 8$ 时断言失败。再看[同一次的评分报告](https://swe-bench-submissions.s3.amazonaws.com/verified/20250522_tools_claude-4-sonnet/logs/sympy__sympy-18199/report.json)，修复清单里唯一没过的名字正是它。

第 507 至 508 行的测试摘要列出了三次失败和一次异常。另两次失败涉及三角函数与双曲函数，和那次求根异常一样，都没有单独列在本题的两张计分清单里。表中要求保留的 113 项全部通过。现在可以具体指出，哪一个题面没提的非零余数检查影响了判定。

换回前面的 Pylint 题，情况刚好倒过来。输出中只有一次收集错误，评分表却写了十项失败。去 [Lab165 给十个名字逐一点名](../labs/repair-submissions#ten-names)，再把“没找到”换成“跳过”，看看两栏各剩多少。

## 模型若恰好知道那个名字呢 {#exposure}

原文后半段换了一个问题。一个模型可能见过公开的修复记录。若它能想起补丁里独特的函数名，便可能绕过刚才的难点。只看最终通过率，很难区分它是从题意推出来的，还是得到过题面以外的线索。

作者让一个模型在最多 15 轮中调整提问方式，另用评判模型检查回答透露的题目细节，对强信号再查提问者本身是否泄露太多。读到 Astropy 的例子时，可以把“能给出合理的修改”和“连同原有注释、文件位置一起复现”分开记录。后者对曾经接触相关材料的提示更强。这个探查过程有多次机会，也依赖评判规则。它无法为某一份公开成绩直接算出应扣几分，更不能由个别案例还原完整训练集。[怎样追查题目接触史](../course/14-evaluation-reliability/test-contamination)

文末作者说明为何停止在前沿模型发布中报告这项成绩，并转向其他评测。过去的提交仍可用来回答较窄的问题，例如[两份 Claude 提交究竟在哪些题上出现分歧](../models/claude-repairs#pair)。若要预测一个刚建成的项目能否受益，还要留出接触史可查的新任务，用预先约定的工具和预算重做对照。

## 还缺一张纸，程序当时跑完了吗 {#resources}

把这篇文章和 Anthropic 的[运行资源对照](https://www.anthropic.com/research/infrastructure-noise)放在一起读。作者在 Terminal-Bench 2.0 上把严格的资源上限放宽到三倍，基础设施错误率从 5.8% 降到 2.1%，成功率变化仍在文中给出的噪声范围内。再从三倍放宽到不设这项上限，基础设施错误又少了 1.6 个百分点，成功率却上升了近 4 个百分点。

试想两种解题办法。一种直接用已有依赖，另一种临时安装一套很大的工具。资源改变以后，第二条路可能终于能走完。于是即使程序没有显式报告基础设施错误，资源也能改变它实际走过的路径。作者还在 SWE-bench 的 227 题上每题采样十次，对照一倍和五倍的内存，报告成功率相差 1.54 个百分点。题集和调整条件都变了，两组差值要分开读。

## 带着题号回去查 {#check}

在 [Lab165 复算包](../labs/repair-submissions#verified)里打开 `research/reading/swe-test-scope-20261211.json`。先找第二题的 `added`，数一数 `zero_remainder` 为真的项。再看 `solveset_mod8` 和 `solveset_mod9`，与上面的输出逐个核对。程序只读取题集字段、独立枚举余数、核对四份公开提交里的题号。它没有运行这两个项目的测试。

<details class="check-question"><summary>模数换成 100，要求七次方余 0，只补回一个 0 足够吗？</summary>

不够。10、20 一直到 90 的七次方也能被 100 整除。反过来，一个数的七次方若含有质因子 2 和 5，这个数本身也必须同时含有 2 和 5。因此从 0 到 99 正好有十个解。可用 `roots(0, 7, 100)` 核对。

</details>

<details class="check-question"><summary>这两题都不在四份 Claude 存档的解决列表里，能把八个结果一律改判为通过吗？</summary>

不能。先看每份提交实际改了什么，再看环境能否启动、失败日志在哪一步、是否满足题面以及是否破坏原有功能。即使证明某个测试多要求了一件事，也还需要逐份验证补丁。若另拟评分规则，应保存原成绩，标出改动理由，并让所有提交在同一规则下重算。

</details>
