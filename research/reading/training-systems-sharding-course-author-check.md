# 1211 原创课程候选：作者自查

日期：2026-09-21。作者代理 `/root/sharding_chapter`。本轮只写候选正文、本自查和同前缀 handoff 三个文件；没有修改 docs、labs、上游快照或他人研究文件，没有 Git 操作。

## 交付身份

- 候选：`research/reading/training-systems-sharding-course-candidate.md`
- 目标：`course-sharded-training-state`，order 1211。
- 拟正式路径：`docs/zh-cn/course/12-training-systems/sharded-training-state.md`。
- 标题：《把训练状态分开存，怎样完成同一次更新》。候选 52140 B，876 行（按换行分割计），SHA256 `196222a899785bdb71b107704dff180ee9143341096a3e2cac380995e945da26`。
- 状态：完整正文候选与静态检查完成；待主代理/独立审查及网站验收，不能据此登记为已验收正式章。

## 实际阅读与继承范围

亲自完整读取 AGENTS.md，以及下列 5 个研究文件。首次合并读取 offload/checkpoint 笔记的工具展示存在截断，随后另读对应尾部与 checkpoint 起始几行；这份笔记的采用内容最终补齐。研究阅读台账描述的是其他研究代理实际完成的原文范围，不把它们转写成本作者亲自通读 ZeRO 论文或整个 FSDP2 实现。

| 文件（均为 training-systems-sharding- 前缀） | 字节 | 阅读时 SHA256 |
| --- | ---: | --- |
| notes.md | 15470 | `5b4e00dde8bb69fa62372808217f4244ccf5e166116562adea0dd1ea29fd4b64` |
| design.md | 11628 | `156502acc83e61b87af75f8246ee304f81aacc760e45be9d1514597de2ef5963` |
| design.json | 4290 | `464f734272f17e2c9ec519762aee550d30c52f3e1909cd2ecdf855c228540ef8` |
| reading.md | 8552 | `5b811d0e83b076c940f8646126e79464846e82550111cd18b237465bf06aaf42` |
| offload-checkpoint-notes.md | 20719 | `2f8740f613ae27606cfa873c92d6f91d39fc70885793d209f66c851fa6166b13` |

为核对直接采用的接口，另亲自读取固定 PyTorch 2.8 commit `ba56102387ef21a3b04b357e5b183d48f0afefc7` 的以下本地原件选段：

- `.references/training-systems-sharding/pytorch-2.8/fully_shard.py`：46–250 行，含 overload 边界与完整主函数/合同。实际观察：每次调用定义参数打包组；bottom-up；默认 None；非零维整除；先收集未管理参数再建立组。
- 同目录 `_fsdp_state.py`：153–203 行，完整 lazy 初始化/root 调整与共享状态初始化，以及下一函数的起始边界。实际观察：首次 root 确认后将默认 root 的 post-forward mesh 置空，不能说所有组默认前向后重分片。
- `.references/training-systems-sharding/offload-checkpoint/torch/distributed/checkpoint/state_dict.py`：92–137、536–602、605–644、1351–1378 行。分别是完整选项定义、完整模型加载方法、完整 optimizer 状态初始化 helper、组合 set 入口尾段；没有声称通读组合接口全方法或整文件。实际观察：full/CPU 与 broadcast 选项的区别；模型路径的 handle_model 门控；零学习率 step 初始化状态；组合入口根据空模型字典推导 optim_only。
- web 打开同一固定 `fully_shard.py` GitHub 页面用于来源定位；网页工具返回的主要是导航与行号，未将这一响应冒称源码通读。实际方法正文阅读来自前述本地快照。

读正式 1210 开头 100 行、1209 开头 65 行、1202 开头 32 行，核 frontmatter、先修标题与衔接；读 DDP 静态检查脚本以复用相同验证口径。未重读这些整章或其全部来源。正文候选写完后亲自按 1–240、240–460、460–681、681–876 行范围复读，修改处另外核对。

本轮没有新读 Datawhale 教程，也不新增相应“已读”记录；内容按本章状态分片问题独立组织。

## 内容与设计核对

1. 以 DDP 的重复 Adam 状态引入 owner，明确分的是状态保存与更新责任；没有将其写成线性层张量并行计算。
2. 五类状态逐项列 FP16 参数/梯度、FP32 master/m/v；从 16Psi 推导三个阶段，有限 P 算例与 4x/8x 极限分开。所有数值是指定载荷假设，非设备峰值或实测。
3. ZeRO v3 的历史定位保留 stage 2 + ZeRO-R 实测边界，未称已训练 1T。FSDP2 固定 2.8，未混写为所有 DeepSpeed/FSDP1 版本行为。
4. FSDP2 bottom-up 参数分组、root 默认保留、child 释放后反向重新 AG、参数释放与梯度 RS 分开；明确参数组可以使用同一个 mesh/rank 集合，不意味着新建 ProcessGroup。
5. 补齐槽与有效坐标、共享名字与同一 Parameter、两路径梯度相加与单次 owner 更新、各 rank 初值一致责任、分片后 optimizer 引用分别说明。
6. 通信为单 rank 发送口径，保留 P-1/P、参数/梯度不同字宽、root 特殊次数；没有将字节倍率等同时间倍率。global token 分母链接 1210，未用固定均值模拟重新证明 token 加权。
7. CPU offload 分开 H2D、rank 间 AG、D2H、CPU step；默认 pinning/异步分支与 finalize 等待有固定出处。未把 ZeRO-R 激活卸载当当前 CPUOffloadPolicy 实测。
8. 状态表示/集合聚齐/单 writer 落盘分别解释；普通权重导出片段显式全 rank gather、rank 0 save。保留模型权重、优化器、训练游标及 trajectory 区别；说明 get optimizer 状态的可能初始化副作用和组合 set 空模型字典边界。
9. 13 坐标设计完整给出行优先 E/W/b 顺序、原始初值和 38 贡献表、8/5 有效坐标、每 rank 8 参数槽、root 12/child 4 槽、3 AG/2 RS、52 数值对、39 保存数值、26 sqrt 预算与一次往返。未运行 fixture，也没有填入更新后的 p/m/v 或误差结果。
10. 192/144 B 基线、352/304 B 峰值均标为手工推导的指定缓冲区载荷账，列出 Python 对象、输入、参照、日志、框架暂存、激活等排除项。要求未来实现从事件活跃 ID 重算，未标成 measured。
11. 八类检查、attempt/completed、失败保留、拒覆盖、verify 不重跑机制均保留。相同两片状态往返不升级成 DCP、多 topology、跨版本或轨迹恢复验证。
12. 六道题逐项详解，覆盖状态公式、尾片/别名、root 通信、共享梯度与 Adam 历史、writer/participant、独立参照。练习 4 使用独立手定数值纸面推导，不执行 13 坐标 fixture。

## 静态检查实际结果

2026-09-21 使用 PowerShell here-string 将 JavaScript/Python 送 stdin，只读取文件与生成内存中的 Markdown HTML，不写额外检查脚本或结果文件，不构建站点。

- gray-matter 解析 frontmatter，id/order 正确；3 个先修 ID、路径、4 个 related ID 均找到。
- 在全站现有页面索引中加入候选后检查先修 DAG：无环，无缺失先修，候选 ID 不与正式页重复。
- KaTeX `strict: 'error'`、`throwOnError: true`：123 个公式通过，23 个显示公式、100 个行内公式。
- MarkdownIt + `@mdit/plugin-katex` + 项目 `checkMathOutput` 实际转换：123 个 `.katex`，与公式提取数一致。
- 1 个 H1，7 对 details 开关（1 深入、6 练习）；6 个准确的 `展开详解` summary。
- 6 条正文站内链接实际目标存在，无控制字符问题。
- 5 个 Python 片段全部 `ast.parse` 通过。仅编译语法树，没有执行片段，未导入 torch；片段本来就不是完整独立训练程序。
- 标准库读取 design.json 后，将正文 11 行初值/贡献数组及对应分母逐项与不可变输入比较：全部相同。此项只是字面输入对照，没有求梯度、Adam 更新、sqrt、AG 或 RS。
- 候选最终字节与 SHA 如首节。检查输出均为 console 结果，本文件如实记录，不声称有另一个独立复现报告。

首轮检查实际发现一条错误站内路径：`/zh-cn/course/07-first-training/checkpoints-resume`。通过按 ID 定位，修为 `/zh-cn/course/04-neural-networks/checkpoints-and-resume` 后完成最终检查。另补上结构代码 `import torch`、mesh 解释、canonical 行顺序。root 阅读建议促成参数组/ProcessGroup 区分；这是协作修订，不冒称独立审查已通过。

## 未完成范围

没有实施本章模拟，0 次 fixture、0 次 sqrt、0 次模型/自动微分、0 次真实通信、0 次训练/offload/DCP、0 次时延/内存测量。5 个 Python 片段仅做 AST 静态验证，不是框架 API 运行通过的证据。

没有创建正式页、构建全站、打开浏览器、测量移动端宽度、点击搜索/收藏/前后篇、截图或部署。显示公式已按阅读关系拆行，但是否有手机溢出仍待实际页面验收。没有全站外链在线遍历；采用的是研究包中的固定一手出处。

候选仍需 root 完整审阅与独立技术核对。正式页若将来加入真实 Lab 结果，应保留本次设计与作者记录身份，另记录结果来源，不把当前设计追认成先前已执行。
