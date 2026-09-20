# 第 12 章评测图：规则与示例定点核查

2026-09-20。只核影响本书评测概念的定义，不运行上游服务、评分脚本或真实数据集。

1. [BFCL 官方数据说明](https://github.com/ShishirPatil/gorilla/blob/main/berkeley-function-call-leaderboard/bfcl_eval/data/README.md) 实际核读网页提取 269–282、286–299、306–339 行。Multiple 是从多个候选函数中选一个调用，原表“需要调用多个不同函数”的例子不准确；完整 BFCL 还存在执行、状态、多轮等评估，不能统称四类 AST。文件数/样本数随版本变化，所看 README 本身 JavaScript 行也有 50 与 70 两种数字，故不给本书替换数字，必须按固定数据文件计数。此页面未另锁提交，不计整仓库/博客通读。
2. [GAIA 官方 scorer.py 固定版本](https://huggingface.co/spaces/gaia-benchmark/leaderboard/blob/9f133d71362e77b3539f1514f31b9c101a545fec/scorer.py) 的 104 行代码、注释、导入全部实际读完。快照和 SHA 在 systems-evaluation-evidence/gaia-scorer.py.txt、gaia-scorer-source.json；未 import/exec。普通字符串去空白/标点并转小写，未删冠词；列表按顺序逐项比较。原表 12.4 的第 2/3/9 行不应据此判对。
3. systems-evaluation-image-counterexamples.json 是自己写的标准库字符串/标量计算：只处理原图十对玩具答案，按所读规则得第 1/5/6/8 行匹配。不是官方整榜运行，也没有模型输出测量。正文 1080–1168 完整补读，其中 1142 等把数学等式写成非法 Python 赋值，不能复制运行；分难度下降不能直接作因果解释，低一级准确率为零时还需定义除零策略。
4. 正文 1859–1917 完整补读：图 12.6 二选一漏掉正文的 Tie，且 Wins/Total 定义不支持“质量相当就应 50%”的一般结论（十次平局时 raw win rate=0）。四维均分通过也不保证正确性：正确性 1、其余各 5，均分 4 仍超过 3.5。二者的独立标量反例同上。裁判规则、显示顺序、置信区间和人工一致性要另外设计。

AIME 作者保存输出已由 systems-aime-saved-output-audit.md/json 核过，本批只读新截图中的可见题目、评分和人工批准状态，不重计题库审查。发布页横向截掉的 GAIA prompt 后半段仍未读到，图 12-4 留 partial；没有沿网站表单登录或提交。
