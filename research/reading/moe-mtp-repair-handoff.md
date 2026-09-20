# Lab49：alpha 配置修补交接

2026-09-20，执行者 `/root/olmo_lab_review`。本批由 root 明确授权，在独立审校完成后只修补 Lab49；未改旧 freeze、旧报告、两篇作者草稿、正式 docs，也未提交或部署。

## 结论

分组辅助损失现在与整组辅助损失、解析梯度使用同一个配置 alpha。alpha=.03 与 0 的新增回归通过。当前默认验证报告为 `labs/49-moe-mtp/runs/cpu-fixed-v2/report.json`；v1 保持原字节，配套原源码有独立归档验证入口。

**v1 与 v2 除 `sources` 身份字典外，全部顶层字段的值逐项相等。** 这包括原始参数、前向、各损失、梯度、Jacobian 摘要、资源账与运行环境。原配置 alpha=.01，恰与旧函数默认值相同，因此不需要修改正文固定实验数值。这里没有训练模型、GPU 执行、质量或速度提升主张。

## 先归档，再修改

`research/moe-mtp-repair-prepare.py` 在写归档前核对了原 freeze 的全部19个文件。随后以拒覆盖方式逐字节归档7个Python文件、config、README和requirements，共10个文件：

`research/reading/moe-mtp-repair-before/labs/49-moe-mtp/`

原路径、字节数、SHA256及归档路径保存在 `moe-mtp-repair-before/manifest.json`。原 freeze SHA256 为 `d90ae8f2fd8869bb97dc780794130c89db6cbf7e10ff5b403206278a5c6d923a`。旧报告仍保留在其原路径，没有复制替换或重新生成它。

最终只修改4个原Lab文件：

| 文件 | 原 SHA256 | 最终 SHA256 |
|---|---|---|
| `run.py` | `7c2188c99ceb8da12ba98ee3d8073eb141c7c9f5f423e41b6205753ee156b188` | `f63e91079681511a89ed96e22842457d3b2f7d2163cb49deb6c9731447dc4df8` |
| `check_examples.py` | `86c7c58ef16c29c0f45ac019d598ac5da1f424e1df85c58eb8e15f3244f668a6` | `5827116534782b1d038334f5efd5fca8ed99ece195087cfd87a297c45cf9b8ad` |
| `verify_saved.py` | `1a4e15b16cc13c5274c9cc2f3f563868c80062ee9307c1d45b23a240b777e3a5` | `8432d9fa3870cd648ee1eb7e942a7ae7325d6b77873a48b38bbe962474010b94` |
| `README.md` | `45c11ee3f7c347d6f9b27daf25fa4fdb7351cf429fc1d8d49ad82a59d9fbd76a` | `f400d13c5435612f59a9843edbe1b1e4e0d01eefb1d4731881fef42a271c366c` |

验证运行之后，仅再改了README“程序如何分工”条目中遗留的32为34，并补写两组alpha回归。验证JSON保留当时README的旧中间SHA，不回写历史记录；最终SHA以上表与 `moe-mtp-repair-freeze.json` 为准。README不在report的9个来源身份文件之内，因此这一纯说明订正不影响v2报告身份或任何计算。

## 修补内容与配置边界

- `run.py` 两次分组 `moe.auxiliary(...)` 调用显式传入同一alpha。
- `check_examples.py` 新增 `alpha_configuration_checks()`：只运行MoE报告，在内存切换.03与0，核对报告alpha、整组与分组同比缩放、分组直接结果、解析梯度误差，以及四种主损失/路由情况完全不变。原32项保留，主检查程序现包含34项。
- `verify_saved.py` 默认读取v2；用原标准库oracle重建router概率，另外独立算容量前Top1分配比例和平均概率，按config中的alpha核对整组与分组辅助值。原逐参数中心差分仍保留。
- README写清v1/v2、来源核验方式与固定配置契约。`capacity:2`描述命名为 `top1_capacity2` 的固定反例，主报告不会将它当任意容量开关；可直接调用底层 `moe.forward` 改容量。dtype/device/threads也是固定CPU float64单线程约定。seed只用于MTP初值；MoE是手工张量。两组固定前三/后三行，资源常量112/544/504与标签数7/4/1对应当前夹具。改形状/分组要同步设计对照和验证期望，不能只改JSON便将固定资源账当新配置实测。

此次没有把课程机制程序扩成通用训练器。已完整读取原实现并以检索复核config字段的实际读取路径，未发现另一个需要同样传递的alpha分支。

## 实际运行范围与结果

程序 `research/moe-mtp-repair-validate.py`；原始stdout/stderr与结果JSON在 `research/reading/moe-mtp-repair-validation-v1/`。环境沿用Python3.12.10/PyTorch2.8.0+cpu，未安装或更改依赖。

1. 10个归档文件逐字节身份正确；原freeze除4个获准修改文件外，其余15个文件保持原身份，包含两篇草稿与v1报告。
2. alpha=.03与0两组新增回归通过。对应最小缺陷已在独立审校的 `.03` 反例中确认；该修补未通过更改原config掩盖问题。
3. 生成一份完整v2报告；与v1除来源身份外全值相等。发生来源变化的report条目恰为 `run.py`、`check_examples.py`、`verify_saved.py`。
4. 新v2默认标准库验证器通过；归档v1验证器核对原v1也通过。两个版本均逐坐标检查MoE四配置共544个输入/参数坐标、并列MTP544个参数、顺序MTP504个参数；最大误差分别 `3.1296659708246466e-11`、`4.6372074799863605e-11`、`3.928818381737642e-11`。新验证器另通过配置辅助值核验。
5. 用新验证器核旧报告时，来源SHA不符被拒绝，符合预期，未把失败忽略成通过。
6. 从临时工作目录另执行一次完整 `run.py`：输出整份JSON文本与v2相同，临时目录没有新文件。向已有v2目录保存被拒绝，v1/v2文件SHA均不变。

本轮**没有重新执行原32项完整行为检查入口**。真实运行是两项新alpha回归、一次v2保存、一次异cwd完整报告、两套版本匹配的标准库验证器，以及拒覆盖/错来源负例。完整报告会再次计算其前向、梯度和输入Jacobian摘要；不将这些运行改称“34项完整入口已全部重跑”。原32项作者验证与本轮新增范围分别保留记录。

准备补丁的第一次调用因README上下文不匹配被工具拒绝；检查确认没有部分改写后重发成功。这个编辑阶段失败不涉及算法结果，也没有覆写冻结文件。

## 报告身份与复核命令

| 版本 | 路径 | SHA256 |
|---|---|---|
| 原v1 | `labs/49-moe-mtp/runs/cpu-fixed-v1/report.json` | `3251bfa9d77c6479254e8dba26c10ac7c2ce09cca163f01fa8f259377518101d` |
| 当前v2 | `labs/49-moe-mtp/runs/cpu-fixed-v2/report.json` | `3a53a6725c974471b7966e87938143d530bd7ae47195bd80f2fff03690fd553d` |

从项目根目录验证当前版：

```bash
python -B -X utf8 labs/49-moe-mtp/verify_saved.py
```

核对原v1及其原来源：

```bash
python -B -X utf8 research/reading/moe-mtp-repair-before/labs/49-moe-mtp/verify_saved.py labs/49-moe-mtp/runs/cpu-fixed-v1/report.json
```

归档验证器导入同一归档目录的原标准库oracle，读取原config并核对原来源SHA；不需要跳过身份检查或让新代码假称原版本。

## 正文交接与未完成范围

前序独立审校记录 `moe-mtp-independent-review.md` 已交付。其R1由本修补解决；R2链式求导中间变量名、R3 Switch容量的物理 `group_size` 与有效token区别，root已承接在正式页修正，冻结作者草稿保持原字节。固定数值无须更改；正式页若提及默认报告与检查条数，应对应v2和34项“程序包含”，同时保留实际运行范围的诚实口径。

未进行网站构建/浏览器验收、正式语言模型训练、optimizer更新、GPU显存或吞吐实测、真实推测cache验证、多卡实现或受限上游源码阅读。本批不改变已有这类边界。root接手整体整合与备份；本代理交接后暂停文件写入。
