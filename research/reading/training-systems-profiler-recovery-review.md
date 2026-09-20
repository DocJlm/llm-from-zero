# Lab67 trace 补采：执行前静态复核

2026-09-20。结论：已读范围内无阻塞项，可以按既定上限补采；这不是补采成功或新 trace 已验收的声明。

实际完整读取 `labs/67-training-profiling/recover_trace.py` 1–181 行、`trace_export.py` 1–45 行，并读完 `git diff -- labs/67-training-profiling/run_lab.py` 的四处差异。仅另读必要文件大小/哈希；未运行或导入任何脚本、Torch、Profiler、Timer或模型，未读取 `.pt`，未复审 Lab28。根代理交接的零模型探针结果在本次仅作背景，未重新执行或独立核验探针。

## 身份

下列路径均相对 `labs/67-training-profiling/`：

| 文件 | 字节数 | SHA-256 |
| --- | ---: | --- |
| `recover_trace.py` | 10,775 | `f5182fd0bb6ef68ca327a3c0ff0b5ed6090f6729ca3170289a007a72f437c24b` |
| `trace_export.py` | 1,859 | `0cfaa66bfc6da90c186d626de91d7dfef7d42448a16753fada5eba83c3a5fa14` |
| 当前 `run_lab.py` | 23,586 | `66453af13d55b58ecde821068fb92c18b2525e8707f7dfad958dc88305b20535` |

`workload.py`、config 身份与首跑一致。run_lab 差异仅为导入导出 helper、来源清单加入 helper、替换导出调用并保存导出身份、CLI 导入 Torch 前检查 ASCII 临时目录；没有改更新、计时、数据或优化器计算。

## 核对结果

**历史绑定（recover_trace 21–36、59–70、98–103、153–155 行）。** 原 report 由固定 SHA 锁定。除已知旧 run_lab 项外逐项核来源字节和 SHA；该旧项必须等于首跑 SHA `42e5c530ea6a0adb63f0c986489af2cecfab39826e7298aa8bd9fc824b450862`，并非通配跳过。旧驱动由先前私有提交保留，本轮不重读 Git 历史文件。

原S3、timed-S5按锁定report核身份后用weights_only读取。恢复与快照使用旧lineage并逐值核S3；新工具来源单列，新S5外层附新来源、内部state保留历史lineage。结束再核原report及新工具身份，未回写或取消旧来源检查。

**上限与对照（87–151、166–171 行）。** T4/T8各一次warmup、一次active，每次只调用一个update；共4步48目标，没有普通计时或额外检查前向。各从原S3到S5，窗口关闭后快照并与原timed-S5比较。末尾核各操作attempted=completed=4及48目标，累计30+新增更新、360+新增目标，原计时20条、零模型探针单列。

**导出（trace_export 10–45 行）。** 验ASCII临时路径，关闭Python句柄后调用原生导出；拒绝空文件、不合法JSON或没有完整区间事件。目标用`xb`防覆盖，复制后逐字节核raw，记录大小/SHA，最后清理临时文件。不修改事件内容。

**失败保留（50–57、90–95、119–125、160–177 行）。** 独立目录必须新建。计数/诊断数组预先挂共享report；真实更新后先存S4/S5标签，再p.step。异常重抛，finally存实际计数及已有产物，无重试。导出提前失败时，事件数组与S5可能尚未产生；不保证磁盘故障/强杀保存。

**产物检查（134–157 行）。** 核补采trace与事件的六标签、动作/回调/p.step次数和一个self父子区间。新trace属于补采，不能将原失败报告改成通过。

上述为执行前静态结论：无新增修订要求，不代替运行结果，也不授权追加次数。

## 根代理补采后的只读核对

随后根代理完成唯一补采。本节另读新report的计数、状态比较、诊断字段及每shape一个原始父子区间；解析两份trace核六标签，并核实际文件SHA。未读`.pt`、未导入Torch或新增调用，未通读全部事件。

新report为3,849,950 B，SHA `4b5afd7680331bd71e18df8ede6c2188f6ee97ee817aa6d16264bf63057bd387`。状态complete、error=null；各操作attempted=completed=4、目标48，累计34更新/408目标，原普通计时20条，零模型探针1次。两shape的S3恢复与S5对原timed-S5均记录空差异；这是保存的比较结果，不是本审查重新解码checkpoint所得。

两trace实际可读，六个阶段的X事件各一次；大小/SHA与report导出记录一致：

- T4：936,604 B，`d09dae5c650d1d65a674eea322984821a670dca8d0430886e6742677bab2dba2`。
- T8：936,412 B，`208127df7dc428e565f740ed7221e7749bac22625a37efa107760debc6c86721`。

每shape动作WARMUP→RECORD_AND_SAVE、回调1、成功p.step 2。采样父索引0均为ProfilerStep*、直接子索引1为update，同线程/node、同步且包含；T4相减4626.811−4597.704=29.107us，T8为3894.756−3873.752=21.004us，与保存self相符。这是补采诊断时间，不能替换普通计时。

原report仍为3,855,804 B，SHA `260c1020baa512546ec3d3add2a46b2de07f43d0963abf2c8961fa1868a1841d`；原20条计时及failed状态随原字节完整保留。补采解决了原生trace交付，未将首跑失败改写成成功。本记录至此封版，无后续运行请求。
