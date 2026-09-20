# 1006 偏好与奖励模型：作者冻结交接

## 交付

完整候选：`research/reading/preference-drafts/preferences-and-reward-models.md`。

- id `course-preferences-reward-models`，order `1006`，第十编；先修 1001 与 1002 指向已存在的正式路径。
- 从空列表学习助手的 A/B/C 比较起步，解释偏好、事实与标注条件；同题多候选、prompt/来源组及标注者两种拆分轴。
- 从奖励差推导 logistic 概率、log odds、二元/软标签 CE 和完整参数/输入梯度；说明标量排序假设与循环偏好冲突。
- 对照回答级标量头与 token 级 SFT 标签，给出自己的最后有效位置 pooling 合同；论文未公开的 EOS/padding/末位置边界不补猜测。
- 解释分组平均/扁平平均、同候选复用前向、奖励平移与缩放、中心化、ties/无法判断/冲突、长度捷径、reward hacking、heldout/calibration 与实际最高分选择用途。
- 六道完整练习及详解，两段可独立执行的标准库代码；未保留新 Lab 编号，未链接尚未存在的 DPO 或后文。

当前正文 SHA256：`a8d64b2c588d14a3bc99aa56c2f4264ceeac04045111b50cd71d39ffd3477d58`。

## 固定合同和原创数值

运行前先保存 `reward-intro-fixture.json` 与 `reward-intro-design.md` 并向 root 发送 SHA。固定为 2 prompts、5 候选、4 pairs、3 个线性参数、10 个输入特征坐标。w=[.2,.1]，b=.3，一步 SGD=.1；无随机过程，所以没有虚构 seed。更新只修改 w/b，人工特征固定。

- fixture SHA256 `322b3ae1fb9a4ebee61991d020317079142306cf9de2ae469815d2ef13a268b4`。
- design SHA256 `eb0a06a40e31efdeb60cdc991f69b9b8ca19963010da5f44d480803e34af1936`。
- 完整实验 `research/reward-intro-experiment.py`，输出 `research/reading/reward-intro-results.json`。
- 20 项实际检查通过；13 个权重/偏置/特征坐标的独立中央差分最大绝对误差 `9.005485246404987e-11`，合同阈值 `1e-8`。
- 检查包括独立 logsumexp 前向、分组/扁平权重、共享候选梯度累计、平移/中心化/尺度、label 反转/交换候选、软平局、±1000 稳定运算、校准算术及空组/跨题 pair/标签范围拒绝。
- 主目标 `0.5276028092050139 → 0.47873052729334375`；更新后 w=`[0.24724569738557997,0.15351620318852957]`。
- 预先构造的长度诊断中，正确短答的获选概率 `0.425557483188341 → 0.35890451561123804`；诊断 loss `0.8543552444685272 → 1.0246988990987593`。这不是真实语言泛化测试，没有根据结果调整 fixture。

## 正文检查

`research/reward-intro-author-check.py` 及 `reward-intro-author-checks.json`：18 项检查通过，两段正文 Python 原样实际执行；结果与固定实验一致；练习 2—6 的算术分别重算，题 1 与所有定性答案人工阅读。未因为正文检查重复跑一次不变的原实验套件。

`research/reward-intro-math.mjs` 及 `reward-intro-math.json`：15 个块级、53 个行内公式通过 KaTeX strict；六个答案结构完整。额外检查并解释共享参数下两个绝对 reward 不一定一升一降，避免把输出坐标的梯度符号误写成网络更新后的保证。

运行命令：

```text
.venv/Scripts/python.exe -B -X utf8 research/reward-intro-experiment.py
.venv/Scripts/python.exe -B -X utf8 research/reward-intro-author-check.py
node research/reward-intro-math.mjs
.venv/Scripts/python.exe -B -X utf8 research/reward-intro-freeze.py --verify
```

前三者对已有不同结果拒绝覆盖；若接管后改正文，保留当前冻结包，新建后续审校版本，不把旧 SHA 的检查冒充新稿通过。

## 来源与未完成项

详见 `reward-intro-source-reading.md`。本轮实际：固定 InstructGPT v1 的 11 页 TXT（7、8、9、12、26、33、36、37、40、41、42），其中 p8/p41/p42 完整 PNG；固定官方 README 15 行和 model card 79 行全文。使用协作全文笔记，但不把那 68 页归为自己通读。冻结会记录 17 项原始文件身份、1 项协作笔记依赖。

尤其保留以下边界：batch 64 是 prompts，最多 2304 对是上限，ties 被移除；正文分母是原创完整定义，不冒充闭源内部 reduction。最后有效位置、EOS 与 padding 是教学实现合同，固定公开材料未补齐。训练阶段与最终评估的标注要求有差别，额外招募与五折标注者迁移分开。

根代理待办：独立内容审校、正式 docs 接入、网站与导航验收、按用户要求提交并 push 私有备份。本次不改共享 docs/labs、其他作者稿、旧来源或旧 freeze，不执行 Git。不存在作者已知未修的阻断公式/数值错误；仍需根代理独立审校，不能以本记录代替整站验收。
