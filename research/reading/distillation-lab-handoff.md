# 1008 与 Lab56 交接

2026-09-20，作者 `/root/olmo_lab_review/llama2_appendix` → `/root`。已完成 root 批准的正文、实验、作者检查；未改共享 docs/原研究包，未 Git。候选处于待独立审校状态，不声称已网站验收。

## 交付

- 完整课程候选：`research/reading/distillation-drafts/learning-from-a-teacher.md`。id `course-learning-from-a-teacher`，order1008，第十编；接已存在的1007与1002。2个完整标准库Python片段，6题完整答案，1个深入框。
- 实验：`labs/56-distillation/`，9个文件（含一次正式JSON）。34参数5→4→2预测器、固定两事件两步、人工教师表、两提示；CPU float64。每分支各一步，共6次独立SGD；不训练真实语言模型。
- 作者复核：`distillation-lab-author-review.md`；实际运行与过程：`distillation-lab-execution.md`。其余JSON和复核脚本均用 `distillation-lab-` 前缀。
- 已核v1原稿同字节存为 `research/reading/distillation-lab-chapter-v1.md`，SHA `aeb2a799…` 与旧检查一致；由两处逆替换重建并核对，最终候选仍在既定draft路径。
- 最终作者包：`research/reading/distillation-lab-freeze.json`，对应 `research/distillation-lab-freeze.py`。SHA从运行冻结器输出获得，不在此文件自嵌造成循环身份。

## 结果与身份

候选 SHA256：`29df874b2b09a4c2df96ceeabcb4bd7d14d948043db70e02d578c2fbe7b37bc1`。root 的两处术语文字建议已采纳，最终正文检查为 `distillation-lab-chapter-check-v2.json` / `distillation-lab-chapter-static-v2.json`；旧检查保留其原正文 SHA，不覆盖历史记录。

首个正式报告：`labs/56-distillation/outputs/cpu-formal-v1/report.json`，SHA256 `c924b1f3bc8d6a4bcf52d84a14319c78744f5d40b6f10300f621559f8dfc6cf9`。45主检查、448差分坐标、最大误差4.130261688217729e−10通过。23行为/schema检查及完整重新计算的保存报告逐字段比较通过。29章内算术/代码/拒覆盖检查通过；69数学KaTeX渲染通过。

设计 fixture v2 保持 SHA `19f926edf08d1e3e83c58ad4511c351764819db0c293ed08d04cb276a3d15dc8`，与运行文件逐字节相同；设计 freeze `d3ebe47528b8ec148647194e7928d3ecf486a121c2df5da501aa6af6bdc0a4ba`。seed5601/34初值/teacher/tapes/预算不调整。没有失败训练被隐藏或替换。

保存结果验证命令：

```text
.venv/Scripts/python.exe -B -X utf8 labs/56-distillation/verify_saved.py
.venv/Scripts/python.exe -B -X utf8 research/distillation-lab-freeze.py --verify
```

前者是从头重建同一组独立一步，含448差分；后者只核文件身份和必要计数。没有通用训练恢复接口。旧输出不覆盖，另跑须用新目录。

## 独立审校最应留意的条件

1. 硬mode和固定资料KL同时换监督与前缀，不是软/硬单因素。固定CE/KL和同T有无T²才是对应单因素诊断。
2. 两提示两步平均分母4，学生分支按根概率加权6种前缀；采样6轨迹12位置除12。FD半梯度固定基点测度、完整分支每次重算，不能互换。
3. 教师在不同前缀熵不等；完整CE−KL多出的访问概率梯度被另核，不能只因teacher不更新就删。原研究对称熵特例的局限已讲清。
4. 现代章节不把GKD、默认局部采样token反馈、完整序列KL梯度混为一谈；2025历史图与June2026入口不混成绩。
5. 原成本9.036倍分子只计离线学生、分母仍计OPD教师+学生；29.518倍分子再含离线教师。共同400K起点另列，2M表现外推；不转成价格或速度承诺。
6. 34参数、全部30输入导数与作者概率贴合不是语言能力；不存在EOS/PAD/变长/shift的简化范围已前置说明，真实接口链接已有1002/1007。

仍待root：独立读正文/实验，正式并站、手机公式宽度及网页验收、Git备份。作者本轮未替代这些检查。root所做新增验证与正式改稿应另留路径，不改本冻结包。
