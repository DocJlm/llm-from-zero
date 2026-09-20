# 1010 交接：适配以后，原来的能力还在吗

2026-09-20，作者 `/root/olmo_lab_review/llama2_appendix` → `/root`。完整候选与必要证据整理完成。没有新Lab、训练、共享docs改动或Git操作。

- 候选：`research/reading/retention-drafts/checking-retained-abilities.md`，id `course-checking-retained-abilities`、order1010，前置1003/1008，6题详解、2个标准库小片段。
- 最终候选SHA：`78338a5d7864fbee610e6c98faf7bd6fbc4e9fc1f594c216a2b8226f64f0e8ef`。
- 作者检查：`retention-review-author-check.md`；真实来源范围：`retention-review-evidence.json`。
- 算术/片段：`research/retention-review-check.py`，最终结果`reading/retention-review-check-v2.json`，33项通过。
- 公式/链接：`research/retention-review-static.mjs`，最终结果`reading/retention-review-static-v2.json`，21数学与2前置路径通过。
- 独立统计审校：`reading/retention-review-statistical-check.md`、`research/retention-review-statistical-check-v2.py/json`。其原v1脚本/结果保留历史，复跑只用v2且须新输出。
- 作者总freeze：`research/reading/retention-review-freeze.json`，由`research/retention-review-freeze.py`创建/校验；全部变更列表在products，来源在source_identities。

内容用Lab54真实结果区分原底座/扩表起点/SFT、正文与EOT、固定参考前文和自由对话；配对合成表解释净变化与丢题数，拒答表明确可答子集与分母；混合梯度展示旧loss仍可一阶变坏，token预算不能偷换；InstructGPT表14、OLMo2表15/16与GSM*、历史Qwen3 QA/IF表支撑具体取舍；最后检查分组污染、验证选配方、固定测试、置信条件和评测成本。

实际原始阅读7页TXT+3整页图、博客personalization74行；原论文与协作全文阅读不重复计数。Lab54只核报告引用字段与存档计数，不重跑或声称新独立模型验收。合成fixture先固定，未按结果调数。

v1完整原字节和旧检查保留，正文小修理由见作者记录。仍待root正式接入、网页/移动端及最终发布验收；本文不计作整书完成。
