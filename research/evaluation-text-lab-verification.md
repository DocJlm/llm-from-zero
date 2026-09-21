# Lab83：首次运行与采用边界

2026-09-21。状态：固定教学例的独立静态审查、8项针对性检查与一次完整driver运行已通过。1403正文、网站与整书仍未验收；本记录不把实验通过等同于章节或首版完成。

## 实际执行

运行前，root全文读取五文件及`reading/evaluation-text-lab-independent-review.md`。独立审查只做源码阅读、AST和JSON/身份检查，没有执行评分。随后root依次执行：

1. `.venv/Scripts/python.exe -B -X utf8 labs/83-text-code-scoring/test_scoring.py`
   - 工具输出chunk：`691aea`，退出0。
   - 原输出为8个点，`Ran 8 tests in 0.002s`，`OK`。0.002秒是这次unittest自身报告，不作为程序性能基准。
   - 这是一次测试执行，涉及少量评分与固定函数调用；不能声称“全轮只有driver的20次调用”。
2. `.venv/Scripts/python.exe -B -X utf8 labs/83-text-code-scoring/run_lab.py --out labs/83-text-code-scoring/results/reference-v1/report.json`
   - 工具输出chunk：`c5d1da`，退出0。
   - 原输出：`Saved labs\83-text-code-scoring\results\reference-v1\report.json; 8 authored text records and 4 functions in 2 test suites.`
   - 只进行这一份完整fixture运行。没有失败后重跑、旧实验重跑、候选生成或外部模型请求。

完整driver实际处理8条记录：7条completed（共8对完整参考的词重叠与LCS），1条missing跳过评分；执行4个固定函数在两版测试中的20次调用。单元测试另计。报告未测训练、推理、显存、吞吐或真实模型成绩。

## 保存身份

报告：`labs/83-text-code-scoring/results/reference-v1/report.json`，44,669 B，SHA-256 `6fa43ec42d5f7109cde0f1070d1fa3f3e0f1e73834e5afbd92a1a54d1f3d9958`。

报告记录的计算后时间为`2026-09-21T00:34:03.730829+00:00`，Python版本`3.12.10`。该时间不代表运行开始或耗时。生成文件身份与静态审查一致：

| 文件 | 字节 | SHA-256 |
| --- | ---: | --- |
| fixtures.json | 3867 | 22ed33d632af24efb6c5563acdc9e89fe80374fcff492947857d301f002e69bd |
| scoring.py | 9806 | 4042a48d3acbccbcabacdb7dc549b819d40a35981a6830de6b7c7875d35cf94d |
| run_lab.py | 2357 | f2f48b7792744457d8c8eef158420492ada6a693044aab27f06e5931f112f1bd |

测试文件为5,768 B、SHA `5c23cab7b7512b4989fc12aedf553e9f27925f817e2f343f9986314bbc9c56f1`。没有通过导入旧实验的verify重算模型输出。root后续只解析保存的JSON、抽取字段并核文件身份；这些读取不是重新计分。

## 实际观察

| 记录 | 保存结果 |
| --- | --- |
| T01 / T02 | raw EM=0；指定strip/NFC后EM=1，词重叠和LCS-F1均为1 |
| T03 | 重复按次数匹配，P=2/3、R=1、F1=4/5；LCS长度2、F1=4/5 |
| T04 | 词重叠F1=1；LCS长度2、F1=1/2；保存对齐为预测/参考位置(0,0)的“先”和(1,3)的“训练” |
| T05 | 词重叠与LCS-F1均为2/3；“会”与“不会”的语义矛盾保留在人工说明，程序没有判语义真值 |
| T06 | 两份参考分别有完整记录；四个max指标都选中full-city，不拼接参考 |
| T07 / T08 | 完整空预测依任务约定得0；missing的原文、规范化值与评分为null |

`tests-v1`的四个实现全部通过；`tests-v2`只有comprehension、append_loop全部通过。两个错误实现均只在C04失败：positive_only_bug返回`[2,2]`，sorted_unique_bug返回`[0,2]`，期望为`[2,0,2]`。两者返回类型、新对象、int元素、输入未改四项仍通过，值/顺序/重复项失败。来源是四个手写函数，不是四次模型独立采样，因此未计算或报告模型pass@k。

## 接受什么，保留什么边界

8项测试覆盖选择性规范化、重复与空值、有效LCS对齐、逐参考选择、缺失、词元连接、函数合同及已有输出提前拒绝。它们是针对教学机制的有限检查，没有验证任意文本、恶意Python或所有失败组合。

计分实现使用显式词元数组与β=1单序列LCS；不声称兼容完整ROUGE、SQuAD官方流程。程序只接受四个本地函数，没有未知代码执行入口。计算异常不保存中间评分，写盘失败仍可能留下不完整新文件；独占创建保护旧文件不被覆盖，没有承诺原子恢复。此次两条命令成功，未触发这些失败路径。

首次执行后README仅补保存报告入口与本记录入口；没有改生成源码、fixture或测试，也没有为说明文字更新重复执行。
