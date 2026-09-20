# 1211 课程候选交接

2026-09-21，`/root/sharding_chapter` → `/root`。

本轮已完成完整原创主线候选《把训练状态分开存，怎样完成同一次更新》，目标 id `course-sharded-training-state`、order 1211、正式路径拟为 `docs/zh-cn/course/12-training-systems/sharded-training-state.md`。只写被分配的以下三个研究文件，未改 docs/labs/其它研究、未 Git 提交、未部署。

| 文件 | 字节 | SHA256 |
| --- | ---: | --- |
| `training-systems-sharding-course-candidate.md` | 52140 | `196222a899785bdb71b107704dff180ee9143341096a3e2cac380995e945da26` |
| `training-systems-sharding-course-author-check.md` | 8886 | `c1322890ac3e9573048ee8c1e7472cc36a0809cc113951aa4b9ec2945bc93ae2` |

两个文件都在 `research/reading/`，本交接为第三个文件。候选正文 876 行；作者自查列明每份继承研究文件的字节身份、本人真正读过的固定源码范围、全部检查与未测边界。

## 正文完成范围

10 节正文从重复 Adam 状态进入 owner 与三个阶段，逐项推导 FP16/FP32 假设下的字节账；接到固定 FSDP2 2.8 的 bottom-up 参数分组、root 默认保留、child 释放再聚集、padding、共享 Parameter、初值与 optimizer 引用、单 rank 发送字节和时间区别、CPU offload、全量导出与分片 checkpoint。

固定 13 坐标设计给出全部初值/贡献数组、两 owner 布局、时序、Adam 公式、独立参照、载荷假设、52 数值对与 8 类检查。26 sqrt、3 AG、2 RS、一次状态往返均只为未来预算，没有执行、更新结果或训练日志。192/144 与 352/304 B 明确是纸面载荷假设，不是测得内存。

6 道练习各有 `展开详解`；另有 1 个深入 details 解释 get optimizer state 的初始化副作用。正文保留 stage 2 + ZeRO-R 的论文历史边界，不虚称已训练 1T；保存数值往返不等于恢复后训练轨迹。

已落实 root 的参数组建议：明确 `fully_shard` 分的是共同通信的参数组，各组可共用同一 mesh/ranks，不表示新建不同成员的 ProcessGroup。静态检查发现并修复了保存续训的站内链接路径。

## 实际检查

- frontmatter：3 先修、4 related 均解析；候选加入现有索引后的先修 DAG 无环，无缺失或重复候选 ID。
- 123 公式全部严格 KaTeX 通过，23 显示、100 行内；项目 Markdown 数学插件实际生成 123 个公式节点。
- 1 H1、7 对 details、6 个练习 summary；6 条正文站内链接存在。
- 5 Python 片段 AST 通过，0 片段执行。
- 正文 11 行初值/贡献数组及分母与 design.json 字面一致；没有执行任何数值更新或机制。
- 全文作者逐段复读，源材料阅读继承与亲自范围分别登记。

## 仍由后续承担

完整独立审查、正式页整合、Lab 是否实施、全站 build、390/1440 等浏览器验收、移动公式/表格、搜索/收藏/前后篇/复制与视觉截图均未做。没有声称真实 FSDP2、offload、DCP 或 GPU 数据；没有写任何设备配置进读者正文。

候选可进入下一步技术审查，尚不能按已验收正文登记。请按用户持续备份要求由 root 将已落盘的候选与真实状态一起私有 push；本代理没有 Git 权限范围内的动作。
