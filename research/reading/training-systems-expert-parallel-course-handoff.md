# 1214 专家并行课程候选交接

日期：2026-09-21。作者 `/root/sharding_chapter`。本次只写候选、自查、本交接三个指定文件；正式 docs、Lab76、冻结研究、1213 三文件、上游快照与 Git 均未修改。三个候选文件自本次交接起冻结，等待 root 接收及独立审查。

## 文件与身份

| 文件（均位于 `research/reading/`） | 字节 | SHA256 |
| --- | ---: | --- |
| `training-systems-expert-parallel-course-candidate.md` | 40928 | `a10a25e8af611495093fa30451a6b2c4537909cdf3204a6eb8b8aa6652fa3030` |
| `training-systems-expert-parallel-course-author-check.md` | 10828 | `f7cfd021724a8a719ca62b3624446cd4dc562d5c0fcf2f5d544ec9acf9bd53dc` |

本交接自身身份由交接后的实际文件哈希另外报告，不在文件内循环登记。

候选：《专家分开存，token 怎样送去又收回》，ID `course-expert-parallel-training`，order 1214，拟正式路径 `docs/zh-cn/course/12-training-systems/expert-parallel-training.md`。全文 670 行、13 节，六道有逐项解答的练习及一处深入阅读。正文没有用户设备信息，没有将 Lab76 设计写成已运行结果。

## 已完成内容

- 从固定 token 选择结果讲起，逐步区分 token、route、expert、owner；四个 token 的八条路线保持身份。列向量约定 `W[out,in]`、行批 `X @ W.T` 与 16 个独立专家参数明确。
- 解释源端按目的 owner 打包、A2A 的发送行和接收列、接收端按专家整理、两个逆排列，以及最终八路回四 token 的 SUM。owner0 给出位置排列及逆排列，避免依赖某个排列恰好自逆。
- 门权在专家输出上应用一次；一般 `E(w x)` 不等于 `w E(x)`。固定门权下逐项推导 dX、dW，解释为何重复 token 的反向贡献相加，以及权重位置改变会改变什么。深入部分区分方阵排列 Q 与矩形复制 R 的伴随。
- 区分空专家、空 owner、零 split、零梯度、None 和缺失参数；介绍源侧容量、丢弃路径、padding、非有限值，说明固定例子没有覆盖这些额外分支。
- 给出 dense TP/CP/DP 与 expert TP/EP/DP 两套完整八 rank 组表，解释 EP folding 的复用关系与默认 rank 顺序，区分专家计算分配和专家副本同步。
- 按固定例子推导四个向量方向远端发送共 320 B，加首次门权 40 B，共 360 B；不重复加入接收，不含 metadata、协议、router、专家 DP 或峰值缓冲，不推耗时。
- Lab76 完整设计包含独立字面 P、完整参照与八路候选、33 对比较、有限检查、预算、失败记录与只读 verify 边界；含完整输入字典，没有生成或填入 Y、L、dX、dW。
- 十类排错与六题答案覆盖张量轴、两层排列、门权与梯度、空专家、通信口径和 rank 组身份。已有 907/1211/1212/1213 正式路径用于衔接。

## 资料与实际检查

六份冻结研究（notes、reading、design.md/json、handoff、独立设计审查）来自本代理同一连续任务的完整阅读。作者自查逐一记录其字节和 SHA。本轮没有把继承的官网/论文阅读登记为本人新全文通读，也没有新增 Datawhale 通读记录。

固定 Core `core_v0.15.0` 提交 `0d7e02bd26d3eb347ad8d1bef625002babfa6df7`。亲自选读的准确行段、每段用途和未读边界在作者自查中列出，尤其包括 dispatcher 333–820、permute/unpermute、容量分支、两种专家路径、MLP 门权、A2A 反向 split 与 rank generator 采用段。没有扩展到 TE/NCCL/DeepEP/HybridEP 后端审计。

最终候选全文复读及静态检查：

- gray-matter frontmatter 通过；3 个先修、4 个 related ID，正式文档加候选共 194 个 ID 节点，先修无缺失、无环、候选无重复 ID。
- 严格 KaTeX 87 公式通过（22 display、65 inline）；实际 MarkdownIt、项目数学插件及 `checkMathOutput` 渲染也得到 87 个 `.katex`。
- 7 条正文站内链接均有正式目标；1 个 H1，7 对 details，6 个精确的“展开详解”summary，无异常控制字符。
- 两个 Python 代码块只做 `ast.parse`；输入字典只用 `ast.literal_eval` 与冻结 JSON 的 8 个顶层字段核同。结构性回填函数未调用。
- 复读中已明确“P 的 expert3 列为零，但 W3 本身不为零”，补上 owner 的计算职责，并为默认 rank 顺序增加准确源码签名锚点。以上修改均在最终检查前。

## 未完成和交接边界

本次实际 **0 fixture、0 派发或回填机制执行、0 矩阵运算、0 Y/L/导数数值计算、0 Torch 导入、0 forward/backward/autograd/optimizer、0 真实通信/进程/GPU/benchmark、0 故障注入**。2F/2B/1autograd/0update 是未来 Lab76 的固定预算，不是本次运行记录。360 B、排列与负载为固定输入的纸面关系，不是实测网络或性能。

没有实现、读取或执行 Lab76；没有新 fixture，没有验证真实空 owner、零 split、容量路径、router 梯度、任意非线性专家或混合并行组合。独立审核、root 接收、正式接入及 Lab76 实施/结果仍由 root 后续处理。

没有全站构建、浏览器、移动端、搜索、书签、导航、部署或 Git 操作；数学渲染通过不等于网页视觉验收。源码引用固定版本且采用段准确，但未逐一在线访问所有外链。若后续审稿修改候选，需更新身份并复核受影响公式、链接与内容。
