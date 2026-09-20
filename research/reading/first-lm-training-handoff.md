# 701–702 / Lab30 冻结交接

2026-09-20。本批作者制作与检查已完成，以下路径冻结交给root。没有修改docs/共享配置/环境或已有Lab28；没有部署。根代理已完整审读两稿和12题，网站/图片仍由root整合。

## 两篇完整正文

- `research/reading/first-lm-training-drafts/from-documents-to-training.md`，ID `course-first-lm-training`，order701，SHA256 `b99f9a61a457f2cab8409825b34a5d8ced8307aa5bdef3de37eb84981f666562`。
- `research/reading/first-lm-training-drafts/reading-training-results.md`，ID `course-reading-lm-training-results`，order702，SHA256 `03dd5195a31e59544a10f084ca5347145273b38b624095478d05c0f374b7efae`。

建议落位 `docs/zh-cn/course/07-first-training/`，验证器默认以此作为草稿移入后的回退目录；root若采用另一目录需相应改验证器的DEST即可。两篇相对互链，跨编链接均已检查实际文件。每篇6个details详解，共6个独立Python块。未放图占位；root已计划把真实NLL图接入702表格附近。

## Lab30与正式输出

`labs/30-first-lm-training/` 包含原创24条语料/说明、固定requirements、`train.py`、`check_examples.py`、`verify_saved_run.py`、完整README以及试跑/正式输出。主程序SHA256：

```text
4dc8bde705c8cc052e82add39a83e74c1a1ebe2b538d9d32e695fe0b89316be4
```

正式目录 `labs/30-first-lm-training/outputs/formal-20260920/`：

| 文件 | SHA256 |
|---|---|
| report.json | b4888e04eff5e5f4921072e7c356efde16b40124c800dcb311513faa4b460b54 |
| evaluation.csv | 7143bcf7cdae0e11f1ee259f270272a2f1aa7552097a4742c34743f33d0e4105 |
| last.pt | fc6eef8c6fcc0db14a873fb8c124bb14b918d8a16d0a40757a54cebb9afd8197 |
| step-77.pt | d62caa338814d25067e43c0e9d7b6752f35676738fc68124ba997abef548bcd3 |

其余history.csv/vocabulary.json/best-for-generation.pt与正式目录所有文件已有本地sha256.json；本批完整交接文件SHA在 `first-lm-training-delivery-sha256.json`，不包括生成的pycache或自身递归哈希。

## 可复验命令

项目根，用现有固定环境：

```powershell
.venv/Scripts/python.exe -X utf8 labs/30-first-lm-training/check_examples.py
.venv/Scripts/python.exe -X utf8 labs/30-first-lm-training/verify_saved_run.py
.venv/Scripts/python.exe -X utf8 research/reading/first-lm-training-verify.py
```

均默认不写文件，第三条临时提取执行正文块并重新跑26行为检查，引用已保存独立复算结果校验SHA。第二条会实际重新读取step-77并做77→200恢复；额外在临时foreign cwd跑77→78命令和拒覆盖。没有覆盖正式输出。

已有真实结果：`first-lm-training-independent-validation.json` 与 `first-lm-training-validation.json`。完整日志和失败修正说明在 `first-lm-training-sources.md`。12个答案有作者逐项核算，不把details容器计数当数学证明。

## 作图字段及解释

`evaluation.csv` 有0/20/40/60/80/100/120/140/160/180/200共11个时点，每时点train/validation各一行。`mean_nll=nll_sum/targets`，用自然对数，包含EOS和UNK，忽略PAD标签；列`perplexity=exp(mean_nll)`。所有评估固定完整片段和各自分母782/194；不是随机小批平均，也不是训练当批更新前loss。数据位置重置为片段内0起；较后片段不保留前段上下文。

`history.csv` 单独存200次更新前的小批loss与有效目标。绘图请用evaluation时点，不将history两百个不同小批当完整训练曲线；不要平均各批PPL。

真实结果：V283，N44608，训练766原字符+16EOS=782目标、32片段；val194目标含20UNK，test198含34UNK。固定200步=25轮=19550次目标呈现。最低已测验证在60步（5.026523420956737，PPL152.40225213875942）；200步train0.1899365078365401/val5.651027960705132。非UNK的174验证目标均值也从4.779208613146257升到5.383723203864427，回升不只由UNK贡献。原始指标仍是完整194目标。

验证选中的best60仅做最终test：NLL5.356824342174939，PPL212.05047631876752。unigram同口径val5.365912560400503/test5.536467543174385；uniform ln283。六条实际生成无挑选，702全量引用并由脚本逐字核对。最后greedy复述训练段后出错，不能冒称聊天能力。

## 恢复与边界

连续200与torch.save/load后的77+123，在模型、AdamW状态、sampler、全局RNG、逐步日志、评估、best、初始样例共9组精确相等。独立验证器另从磁盘读取step77复验整个完整checkpoint，与正式last完全一致，且同一decoded对象反复恢复不污染。遗漏optimizer/cursor的一步反例产生非零参数差异。

模型无Dropout；全局RNG缺失不能硬说此例立刻变轨，private sampler RNG跨轮确实有意义。eval/生成后完整训练状态不变。生成独立seed991，PAD/BOS禁选，UNK可见，EOS停止；历史超32时裁剪并重置位置，没有KV cache或长上下文承诺。

20步pilot保留旧程序SHA；当时只修正了partial-report提前计算test unigram后删除这一控制流问题，正式版从计算前跳过test。没有调语料/seed/质量，README解释pilot不可用当前严格SHA恢复。不要覆盖该历史来伪装从未修过程序。

## 未决项

作者范围无未完成正文或实验。root待独立源程序审读/复验、移动两稿、加入真实图、构建/搜索/数学/手机验收。尚未执行GPU/MPS/多卡、混合精度/异步prefetch、外部语料或问答任务；没有全书完成或发布声明。来源新核3项（2个完整API主体、1个版本安装小节），复用来源实际范围详见sources与reading.jsonl，不把缓存/协作笔记算新全文阅读。
