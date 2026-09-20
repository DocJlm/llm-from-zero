# Lab67 首跑结果与最小恢复范围

2026-09-20。只读 `results/reference-v1` 的两份 JSON 和 `research/reading/training-systems-profiler-execution-console.txt`：完整读 run-start/console；结构化读取 report 的状态、来源、计数、20条计时、摘要、状态比较、事件数量/标签及各一个父子区间。未逐行审阅全部事件/聚合数组，未读取或解码 `.pt`，未导入 Torch 或执行模型、Profiler、Timer。

结果目录位于 `labs/67-training-profiling/`。读取身份：

| 文件 | 字节数 | SHA-256 |
| --- | ---: | --- |
| `results/reference-v1/report.json` | 3,855,804 | `260c1020baa512546ec3d3add2a46b2de07f43d0963abf2c8961fa1868a1841d` |
| `results/reference-v1/run-start.json` | 4,283 | `911aedf6879aa794441abbd34e89c70e070ea444e7313905af769390205d0798` |
| `research/reading/training-systems-profiler-execution-console.txt`（仓库根下） | 2,384 | `e51930ea60dc166ef5a8088c587d06b9f898abbde95399b1f598dcb444c7c5db` |

## 已完成工作

report 记录 update/forward/loss/backward/optimizer 均 attempted=completed=30，目标呈现360。每 shape 为3次显式预热、10次普通计时、1次 profiler 预热和1次 active。两普通分支到 S13，两诊断分支到 S5；20条正常计时不因导出失败而变成“未执行”。环境为 Python 3.12.10、PyTorch 2.8.0+cpu，intra-op 1、inter-op 20。

保存的普通计时摘要如下；单位换算、两个中位数与线性插值 IQR 已纸面核对，没有重新计时。

| shape | 中位数/ms | 范围/ms | IQR/ms | 合并有效目标/s | 逐步吞吐中位数/目标每秒 |
| --- | ---: | --- | ---: | ---: | ---: |
| T4 | 1.47815 | 1.2719–2.1398 | 0.2995 | 5138.65 | 5413.48 |
| T8 | 1.42630 | 1.3340–1.7807 | 0.159525 | 10794.62 | 11223.95 |

T4共80目标/15.5683ms，T8共160目标/14.8222ms。不能据此推出变长普遍更快、统计显著或GPU性能。

两 shape 的5项状态比较均保存为空差异：S3往返、S3恢复、两份S5往返及S5分支比较；初值也无差异。本轮只核报告中这些记录，未独立解码 checkpoint 重算比较。七个 `.pt` 的身份保存在报告，不能把“列有身份”写成本轮已另核全部文件字节。

T4/T8分别保留1777/1771条原始事件、358/408条聚合行；六个自定义阶段标签在原始事件中各一次。动作均为 WARMUP→RECORD_AND_SAVE，各1次回调、2次成功p.step。选中父区间均为索引0的 ProfilerStep*，直接子为索引1的update；同线程/同node、同步、包含关系成立。相减分别为5845.461−5792.250=53.211us、3639.953−3623.149=16.804us，与保存self一致。它们是诊断区间，不能代替普通更新计时。

## 失败界限

控制台显示 Kineto 对两条含中文的绝对路径报 Failed to open / Failed to write；导出接口没有抛出 Python 异常，回调继续采集事件。两个 trace 文件实际不存在，所以 report 的 `trace_file` 字段只记录了预定路径，不证明导出成功。

最终检查仅保存 `identity_and_inputs`、`budget_and_completion` 两项通过；第3类在读取T4 trace时抛 FileNotFoundError，后续最终检查未走完。原 report 的 `status=failed, complete=false` 正确，不能将已有S5/self结果或上述只读核对回填成“原8类全部通过”。控制台另有“采集前分配的未知大小内存块”警告，进一步限制完整内存归属/峰值推断。

路径编码原因仍待窄探针确认，不能推广为所有平台的同类故障。

## 最小恢复建议（尚未执行）

1. 先做根代理提出的0模型单区间导出探针。验证完整临时路径为ASCII；导出返回后必须核文件存在、非空、JSON可读且含预期区间，再由Python复制到目标路径，并核两份字节身份。探针只验证导出通路，不算训练速度或模型实验。
2. 如果只使用已有标量事件讲解，可保留首跑失败结论而不增加模型调用；不能把据其绘制的派生时间线冒称原生Chrome trace。原进程结束后，仅凭保存的FunctionEvent字段不能恢复已经丢失的原生Kineto trace。
3. 若需补齐原设计的原生trace，最多从原T4/T8各自S3各执行warmup+active，共4次更新、48目标。普通20条计时绝不重跑。新trace、新事件与新S5放独立目录，明确属于补采；对照原timed-S5，不覆盖原report或将补采trace归给首跑。
4. 恢复先按原report核S3字节、配置及旧来源集合；旧S3绑定首次run_lab身份，新修复工具身份单独登记。不能回写历史sources或取消来源检查。累计账目为原30/360，加实际补采工作，最多34更新/408目标；0模型探针另记，失败也保留，不能自动重复。

结论：首次训练与普通计时已完成，原生trace保存失败；根代理提出的先探针、必要时仅补4诊断更新，是足够且有界的恢复方案。本记录没有实施修复或新增任何模型调用。
