# 1215 恢复与资源综合：实际阅读台账

2026-09-21。只读研究；没有导入 Torch、运行示例、模型、机制、资源数值汇总、通信、故障注入或训练。源码缓存位于 `.references/training-systems-recovery/`。本文的行号是保留空行的缓存行号。下载全文不等于阅读全文；下表之外的实现不能算作本轮已读。

## 版本与排重

PyTorch 源码统一采用 2.8 对应提交 `ba56102387ef21a3b04b357e5b183d48f0afefc7`。API 网页采用已有 2.8 目录快照，网页身份与 Git 提交分别记录。教程采用官方 tutorials 提交 `b5637fab3b5a7a0d5687ca8c865b9045428e03f0`（既有 1211 台账选定的 2025-07-24 版本）；不是把当前显示 2.14 的浮动教程当作 2.8。逐文件字节/SHA/URL 见 `training-systems-recovery-sources.json`。

本轮先读取 curriculum 的 1215/TS-H；最终补读 `research/curriculum-training-systems.md:179–204`。全文回读 `training-systems-sharding-offload-checkpoint-notes.md`，继承其中 CPUOffloadPolicy、FQN/get/set、tied 参数及取 optimizer 状态可能创建 lazy 状态的限定结论。**回读笔记没有变成本轮重新通读它引用的六个原始源文件。** 既有 sharding reading 只定位 tutorials 固定提交；没有重做 ZeRO、FSDP2、Datawhale、CS336 的全文研究。

## 本轮新读的官方教程、图与 API

| 缓存文件 | 实际范围 | 具体观察 |
| --- | --- | --- |
| `distributed_checkpoint_recipe.rst` | 1–367 全文，含全部示例、说明和结尾链接文字；链接目标未随之通读 | AppState 包装 model/optimizer；load 先建立目标布局；world size 可变不等于数据/RNG 次序自动恢复。保存 `app.model` 与后段推理例 `model` 的层级需自行对齐，不能直接拼接示例 |
| `distributed_async_checkpoint_recipe.rst` | 1–289 全文，含两段完整训练示例；均未执行 | 两段示例均缺循环后的最后 Future 等待；复用 pinned 缓冲区的第二段还遗漏把新 Future 赋回变量，不能照抄作恢复合同 |
| `distributed_checkpoint_generated_files.png` | 原图完整实际查看 | 展示八个 `.distcp` 数据文件；普通 `ls` 不展示隐藏 `.metadata`，不能凭图中分片数量认定提交完成 |
| `distributed.checkpoint-2.8.html` → `dcp-api-article.txt` | 提取正文 1–273；1–238 中采用的 save/async_save/load/AsyncStager/Stateful 条目完整读；239–273 只到 StorageReader 部分接口 | 2.8 返回单一 Future；读取目标需分配并提供布局；兼容性不跨版本承诺。没有读完 912 行 API 正文，更没有读完网页全部导航 |

教程中的图已读取；没有把格式转换模块或页面末尾其它链接当成已读源码。RST 中一些注释保留旧 FSDP 名称，代码已使用 `fully_shard`；教学不能据旧注释混淆 FSDP1/FSDP2。

## 固定源码的实际逐行范围

下列源码均来自上述 PyTorch 固定提交。完整函数指该函数正文已读，不表示其调用的每个辅助实现都已读。

| 文件 | 实际范围 | 完整单元与本轮采用结论 |
| --- | --- | --- |
| `state_dict_saver.py` | 1–43、76–379 | `save`、`async_save`、`_stateful_to_state_dict`、`_save_state_dict` 和枚举；全组计划/写入/finish；stage 在启动后台保存之前；默认 THREAD；deprecated `save_state_dict` 51–71 未读 |
| `state_dict_loader.py` | 53–245 | `load`、`_load_state_dict` 完整；Stateful 前后处理、各 rank 相同 key、目标张量与布局先建立。旧入口及末尾 keys helper 未读 |
| `staging.py` | 1–115 全文件 | AsyncStager 与 BlockingAsyncStager；默认同步 staging、自定义同步责任、缓存复用 |
| `_async_thread_executor.py` | 1–39 全文件 | 后台单线程调用 save，Future 表示结果或异常；没有下载/阅读 PROCESS executor 实现 |
| `storage.py` | 27–163 | StorageWriter 完整类/方法合同；finish 在所有 rank 数据写入成功后由 coordinator 完成元数据。StorageReader 源类未通读 |
| `stateful.py` | 1–39 | Stateful 完整类及两个接口；末尾其它类型定义不作已读主张 |
| `filesystem.py` | 365–467、504–537、569–768、879–898、912–976 | 完整 `_write_files_from_queue`、FileSystem 的建流/拼路径/初始化/rename/mkdir 方法、`_FileSystemWriter` 类、Reader 的 read_metadata/setup/local/global plan 方法、公共 FileSystemWriter。采用 `.metadata.tmp`→`.metadata`、sync_files、overwrite 默认值及 staging 继承。未读 `_write_item`、完整 Reader.read_data、CPU loader 或全部序列化后端 |
| `utils.py` | 34–318 | `_get_failure_dict`、`_all_gather_keys`、`_assert_same_keys`、`_DistWrapper` 完整；错误汇集与全组协调。未追入 distributed collectives 的底层实现 |
| `_state_dict_utils.py` | 74–203、334–524 | 完整 `_iterate_state_dict`、`_copy_state_dict`、`_create_cpu_state_dict`、`_check_state_dict_similarity`；本次补读 CPU staging，注意 scalar DTensor/BytesIO 特例；其余范围只继承 1211 笔记，不冒称本次新读 |
| `default_planner.py` | 270–385、453–504 | 完整 DefaultLoadPlanner、create_default_local_load_plan/global_load_plan；requested key 严格性、全局 shape 检查、按目标布局形成读取请求。未读 DefaultSavePlanner、所有 chunk overlap 与兼容转换函数 |

## 既有结果与维护记录：本轮全文回读，数值证据继承

以下九份 `research/reading/` 记录已全文读。没有本轮反序列化 `.pt`，没有重跑 report verifier 或原实验，没有逐个模型数值重新计算。

| 记录 | 本轮用于 1215 的结论 |
| --- | --- |
| `training-systems-execution-root-results.md` | Lab66 四次更新预算、lazy optimizer 状态、阶段可达集合与设备峰值不同；观察控制不能证明零开销 |
| `training-systems-profiler-root-results.md` | Lab67 首跑完成工作仍保留；原 trace 导出失败、最小补采、原正常计时不重跑；累计 34 更新/408 目标不能写成仅成功补采成本 |
| `training-systems-recompute-root-results.md` | Lab68 单步输出/梯度/状态对应；未覆盖随机 dropout 重放，不把保存张量容量当 GPU 峰值 |
| `training-systems-triton-root-results.md` | Lab69 索引/数值机制，逻辑访问不是 DRAM 流量或 GPU 吞吐 |
| `training-systems-flash-attention-root-results.md` | Lab70 固定坐标/容差范围，保存核验不再运行 F/B；不是多 GPU 恢复证据 |
| `training-systems-collectives-root-results.md` | Lab71 逻辑消息/分数，0 真实通信；不可推出网络速度 |
| `training-systems-ddp-results-root-record.md` | Lab72 Windows 失败部分与 Linux Gloo 成功成本分别保留；梯度/更新比较，不是恢复/性能实验 |
| `training-systems-sharding-results-root-record.md` | Lab73 checkpoint 一次写读/对象 alias；恢复后 0 更新，所以仅往返，不能称恢复后轨迹一致 |
| `training-systems-tensor-parallel-results-root-record.md` | Lab74 五条路径固定 F/B 对照，0 更新/真实通信；不是时间或保存恢复成绩 |

Lab75/76 在本研究中均为**待接收依赖**，没有查入新结果或填入结果值。此前参与研究/实现不等于本轮取得完全独立的全套数值审查。

## 未覆盖与零执行

未读整个 distributed/checkpoint 库、远程/对象存储后端、PROCESS executor、跨版本迁移工具、任意 DTensor/TP/EP 布局重分片、系统崩溃原子性和所有流/线程竞态；不以默认 writer 的局部协议承诺这些能力。没有新的模型、训练、FD、通信、模拟、故障、时间测量、资源表数值求值或 restore 调用。后续设计只有固定输入、公式与检查问题，结果栏留空。
