# 805/806 与 Lab39 冻结交接

日期：2026-09-20。作者路径本批冻结；由root独立审校、绘图、移入docs与网站验收。本批没有修改既有正文、共享配置、依赖或旧实验包。

## 页面与实验

- `research/reading/pretraining-stability-drafts/training-stability.md` → `docs/zh-cn/course/08-data-pretraining/training-stability.md`。id `course-training-stability`，order805，先修804与409。SHA256 `6acc5d72353ed82cd9996c9470c5563e5371cf632fbaa1739f4d3ce8baaefff8`。
- `research/reading/pretraining-stability-drafts/continued-pretraining.md` → `docs/zh-cn/course/08-data-pretraining/continued-pretraining.md`。id `course-continued-pretraining`，order806，先修805。SHA256 `09e6c5d961e5f0b370a4df0151d8deb3ec686b4f1655c58a7c064d31f841c4e8`。
- `labs/39-pretraining-stability/`：主程序、22组检查、独立保存验证器、README、固定依赖、24篇原创data、预先plan，以及正式 `outputs/cpu-two-backends-20260920/`。
- 正式输出包括14个checkpoint、report.json、training.csv、计划与词表；全部Lab文件约8.2MB，非模型权重下载。逐文件SHA在 `pretraining-stability-delivery-sha.json`；该清单不递归包含它自己，不包含临时__pycache__。

关键身份：

| 文件 | SHA256 |
| --- | --- |
| stability.py | e5fb293d18ce7da531b8d3e8896d25d88a82a79d1434595c050b503b5f6d258f |
| 正式report.json | 0adefdd2650314f5f1b638f13d02ca7d24658b1898027f0733d4b6bd6625df16 |
| data.json | 3fbd59133bfe4bad1d8c589059d43ce7f399fa1fc720e020b175200b122b4e8a |
| plan.json | 094f7dea64647af489f036d329b1cfb612c0810558ec68dd49d77bd2d86b0e69 |

## 可复验命令

在仓库根目录、已有固定环境运行：

```text
.venv/Scripts/python.exe -X utf8 labs/39-pretraining-stability/check_examples.py
.venv/Scripts/python.exe -X utf8 labs/39-pretraining-stability/verify_saved.py
.venv/Scripts/python.exe -X utf8 research/reading/pretraining-stability-verify.py
node research/reading/pretraining-stability-math-check.mjs
```

以上不写正式结果。重新跑完整固定训练默认不保存；指定`--output`需要新目录，绝不覆盖附带formal目录。作者验证已从仓库外临时目录运行检查/完整保存验证与四个正文块，输入路径正常。

## 已完成检查

- 两篇完整正文/12题详解人工阅读与逐项算式核验；4个Python正文块独立进程实际输出吻合。
- 38处数学静态KaTeX通过，元数据/先修/交叉链接目标存在。折叠容器计数只作结构验证，不冒称脚本证明答案正确。
- 22组行为检查：真实文档划分/词表/目标；7+7+7+7+4有效目标平均对照整批；裁剪3-4-5；调度端点；三种人为非有限故障完整回滚；评价/生成无训练状态副作用；真实磁盘恢复和不兼容拒绝。
- 十次正式末步分数从原始文档用不同batch和直接logsumexp重算；560行CSV核对预算/学习率/记录字段。
- 四条分支的第23步实际磁盘恢复再37步，模型、optimizer、采样器、RNG和完整history严格相等。
- 最后一步手写AdamW公式核算：float64最大约2.96e-15，float32最大约1.17e-6。初始3e-7验证容差失败后因不同reduction舍入路径调整至2e-6；未改训练源码/配置/正式输出。同路径恢复始终严格相等。详细说明在sources和README。

作者验证证据：`pretraining-stability-validation.json`、`pretraining-stability-static-validation.json`。无共享build、GPU、API调用或云训练。

## 图与数据字段

本批未插图片占位，root可按冻结真实输出绘图。

- `report.runs[]`用`backend`与`run`区分两个dtype和reference/stress/base/new_only/replay。
- `history[].mean_nll_before_update`是当步抽样32目标、更新前的训练均值；`nll_sum_before_update`是原始和。不同步样本会变，不与固定开发评价混称。
- `history[].gradient_norm_before_clip/after_clip`是全部参数L2梯度范数；`parameter_norm_before`是参数量级；`update_norm`是实际参数差；`relative_update_norm=update_norm/parameter_norm_before`。记录的LR用于当前1起步数。
- `evaluations[]`在固定步数与末步保留old/new train/development全组评价。每组`targets/nll_sum/mean_nll`为全部映射后目标；`unknown_targets/unknown_fraction`公开UNK；`known_targets/known_nll_sum/known_mean_nll`只排除UNK标签，输入可能仍含UNK。
- old/new train目标242/200，development各100；old development唯一UNK“使”，known99；new development known100。
- `candidate_indices`仅候选；`selected`才参与当步损失。new_only每步32新，replay16新+16旧；两个分支候选相同但实际新域曝光1920/960，不要误标等新域曝光。
- 所有NLL单位为nat；下一个字符锚点任务，无聊天正确率、无算术能力测量。生成中的错误文本已原样引用并保留token序列。

## 实际结论与明确边界

高峰值LR0.3的40步压力运行没有自然NaN，旧开发NLL甚至低于参考0.003；不改变计划制造失败。新域继续训练让旧域开发NLL升高，重放在本材料上降低旧域NLL但新域下降幅度较小；是同总预算方案对照，非唯一机制归因。

两个后端各有共同base，跨dtype不承诺同位状态。tiny逐步完整快照可回滚所测试前后故障；不对任意大模型/硬件故障保证零状态改变。没有test集或多seed推断；32→128只列设计条件，没有执行长度扩展。没有SFT/LoRA/RL及教师生成训练数据。

## 来源及未决项

`pretraining-stability-reading.jsonl`7条全部为明确范围的部分阅读/既往复用，不新增整篇全文计数；`pretraining-stability-source-snapshots.json`是下载身份，不能替代已读记录；`pretraining-stability-source-identities.json`核旧接口及raw/install换行差异；`pretraining-stability-sources.md`记录具体段落、作者复核和容差诊断。

新源缓存仅 `.references/pretraining-stability/`，不公开提交。Smol内嵌图本次未检查，也未将其被引论文算已读。本书使用的两张旧模型接口源SHA已锁定，不修改旧包。

作者范围无已知待修程序或正文问题。剩余是root独立审读、真实数据图、最终docs链接、构建与移动端/搜索/公式UI验收。第八编完成状态由root整体判定，本交接不代表整书或公开首版完成。
