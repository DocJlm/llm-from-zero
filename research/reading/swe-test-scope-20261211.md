# 一个测试补丁里写了什么，评测清单又选了什么

接续[四份 Claude 提交的逐题复算](claude-swe-20261211.md)。本次核读 OpenAI 2026 年 2 月 23 日复查文中抽题条件与两种测试问题的示例，Anthropic 的资源配置文章读到 Terminal-Bench 六档实验、SWE-bench 交叉对照和额外误差来源。另从[固定题集](https://huggingface.co/datasets/princeton-nlp/SWE-bench_Verified/tree/c104f840cc67f8b6eec6f759ebc8b2693d585d4a)逐项取出下面两题，读完题面字段和测试补丁，核对两个评分列表。没有执行补丁、调用模型或重新判卷。[复算程序](swe-test-scope-20261211.py) · [逐字段摘要和结果](swe-test-scope-20261211.json)

## 先把两轮抽题分开

2024 年筛选时，1,699 道题分别由三位专家独立审查，得到 500 道 Verified 题。后一次又从中挑出 o3 在 64 次独立运行中未能稳定解决的 138 题，每题至少六位工程师独立审查，被标出的问题另经复核。138/500 是 27.6%。文中 59.4% 的分母为这 138 题，抽取条件包含模型以往的解题表现。不能据此推出全体 500 题也有同样的比例。[抽题条件、复核流程和问题分类](https://openai.com/index/why-we-no-longer-evaluate-swe-bench-verified/)

## 题面要行为，测试又要一个名字

pylint-dev__pylint-4551 希望 UML 生成器识别类型注解，形参默认值为 None 时也能显示所需类型。题面没有写 get_annotation。新增测试从指定模块导入这个名字，再分别检查带注解的赋值、构造函数里的实例属性以及推断失败时的回退。一个按别的方式组织、输出确实满足题意的实现，也可能在导入测试时就发生错误。这是读测试条件得出的可能性。没有给某次具体提交判定失败原因。

## 题面只提漏掉的零根，测试还覆盖哪些余数

sympy__sympy-18199 举的例子是求五次方除以 17 余数为 0 的根。枚举 0 至 16，只有 0 通过。测试补丁在 test_residue 中新增七条直接调用 nthroot_mod 的断言。其中两条右边待匹配的余数是零，另外五条涉及非零余数。用 Python 的三参数 pow 枚举每道算式的完整剩余类，七次得到的根列表与补丁给出的列表相同。模数 100、指数 7 时有十个根，正好是 0 至 90 的十个整十数。

再去看评分字段。这个实例的 FAIL_TO_PASS 只有 test_solve_modular；PASS_TO_PASS 的 113 个名字里没有 test_residue。补丁另一个文件里确实改了 test_solve_modular 的两项预期。直接枚举得到 $x^3\equiv1\pmod 8$ 的根为 1，$x^4\equiv4\pmod 9$ 的根为 4 和 5。两项都已超出题面所说的零余数情形。只看补丁的一半，容易把七条断言当作七个独立的计分项。评分字段能证明哪些名字列在清单中；某次运行实际收集了什么还得查看当次执行日志。[原复查文中的两道例题](https://openai.com/index/why-we-no-longer-evaluate-swe-bench-verified/)

两道题都未出现在所核四份公开提交的解决集合里。这个交集结果不足以区分程序有错、题目没说清、测试过窄、环境未就绪等可能性。

## 资源条件可以进入题目本身

Anthropic 在同一模型、工具框架与题目下调整 Terminal-Bench 2.0 的资源余量。严格限制到三倍时，基础设施错误率从 5.8% 到 2.1%，成功率变化仍处于文章所述的噪声范围。三倍到无上限时，基础设施错误又少 1.6 个百分点，成功率却上升近 4 个百分点。某些需要安装大量依赖的做法有了实际跑完的机会。作者另在 SWE-bench 的 227 题上每题采十次，把可用内存从一倍调到五倍，成功率差 1.54 个百分点。这两个比较的任务集、资源条件和结果须分别记录。[Infrastructure noise in agentic coding evals](https://www.anthropic.com/research/infrastructure-noise)
