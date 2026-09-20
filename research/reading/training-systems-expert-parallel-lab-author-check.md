# Lab76 专家派发：作者静态检查

2026-09-21。状态：静态实现完成，尚无数值运行。该记录不声称 33 对数值已通过，也不声称已经验证真实通信后端。

## 实际读取与写入范围

完整读取同前缀的 design.md（97 行）、design.json（90 行）、notes.md（112 行）、reading.md（52 行）、design-independent-review.md（155 行）及 root-intake.md（18 行）。本次读的是已有项目研究笔记与设计；没有重新读上游 PDF 或 Megatron 固定源码，原始资料的真实读取范围仍归原研究 reading 台账，不增加本人原论文通读计数。

仅读后实现指定的 `labs/76-expert-dispatch/` 七文件，另写本记录与 lab-handoff。没有修改设计、上游、其他实验、正文或 Git，没有创建子代理。`config.json` 原字节复制已冻结设计，历史 `design_only_not_executed` 状态不篡改；README 区分原输入状态与当前实现阶段。

当前五个 Python 文件共 725 行，均做了完整作者静态检查；README/config 也完整核对。来源身份与读取清单见 handoff。root 已另通知完整只读接收这七文件，未执行；该事实不替代未来数值运行。

## 候选实际数据路径

候选使用给定 routes 构造 route ID，保留原 token、slot、source、expert、destination、门权和 X。它不使用独立 P，不能照抄参照输出。每 source 的实际行列表按 destination/expert/token/slot 打包；接收端按 source 块拼接，再应用本地专家排列。返回时实际读取第二层 inverse，从原 source 的 receive split 切块送回，拼接后应用第一层 inverse，最后按原 token SUM。

两种逆映射都按 `new[i]=old[p[i]]`、`inverse[p[i]]=i` 构造；不因第一层刚好自逆而复用同一索引算法。第二层 owner0 的排列和 inverse 由代码分别计算，检查器用固定字面关系核对。通过记录整个行而不只记录位置，可以检查“形状对但取错 token/expert”的错误。

前向用 W 的 out/in 轴计算 z，随后对 z 乘门权一次；返回侧只相加，不再乘权。反向沿同样的 route ID 与缓冲布局派发未加权 G，使用保存的 X/门权形成 `weighted_g=w*g`，分别用于 `dW_contribution=weighted_g*x^T` 与 `dx_route=W^T*weighted_g`。前者在专家处 SUM，后者逆向返回后按 token SUM，不额外除以任何数量。

候选逐条保存缓存、z、weighted_z、G、weighted_g、dW_contribution 和 dx_route。四个专家都初始化完整 dW；没有派工的专家3保留零 accumulator，没有调用空专家计算。两个 owner 实际都有工作，本例也没有测试零 EP split。

轨迹记录包含输入和缓存字段，方便检查布局身份，不代表把整份 Python 字典序列化到网络。另列的 logical transfer 明确 vector_role、向量、一次门权 payload、sender/receiver/local-or-remote，360 B 只按这些声明字段记账。

## 独立参照与数学合同

`reference.py` 没有导入候选或其 helpers；独立 `P_LITERAL` 是完整 4×4 字面矩阵，静态核与冻结 JSON 中的独立 P 相同。参照不通过 routes 重建 P、不按 owner 排序。代码显式用 CPU float64、`einsum('ti,eoi->teo')` 得到全部 16 个 token-expert 行，再乘 P、按 expert 求和、与给定 G 作内积。损失无 mean 分母。

未选中的专家3也参与完整输出图，再乘 P 的零列；一次 `torch.autograd.grad` 对完整 X/W 求导，dW3 是实际 tensor 的切片。代码保存其 tensor 类型声明、shape 和全梯度数组，不把 None 转成零。梯度来源不是第三方实现或自写模拟 autograd。

本批仅审链式法则方向、函数调用与保存边界，未代入输入计算 Y、L、dX 或 dW。矩阵和门权本例可以精确二进制表示，但不因这一点预填比较误差为 0。

## 检查器、只读核验与预算

检查器只导入标准库 math，不导入候选或参照。它用另外写出的 ORIGINAL/PACKED/RECEIVED/ORDERED 字面 ID 与顺逆索引检查实际保存缓冲；核输入身份、两方向全部 8 个 route、原始与返回记录复制关系、split 转置、空专家与所有形状。它没有矩阵乘法、派发函数或反向函数，也不重新计算候选 Y/dX/dW。

33 对比较完整覆盖 Y8、L1、dX8、dW16；每对先核有限性，再保存 candidate、reference、差值、允许误差和通过位。七组检查按固定 JSON 命名，与共享 checks 列表绑定；失败时此前细节和数值对仍在 report 中。

正式调用合同仍是 1 fixture、参照1F1B、候选1F1B、一次 autograd、一次解析 B、0 update/RNG/router/TopK/FD/特殊函数/真实通信/benchmark。一次解析 B 与候选 B 是同一次函数调用的两个计数视角，不能相加成额外两次 B。参照前向计算16行、候选前向8行，不作速度比较。四向逻辑消息各8条，远端每向5条，向量320 B与首次门权40 B合360 B；代码从实际消息记录累加，不把设计总值冒充执行结果。

`verify` 使用标准库 protocol 和受信任的现行 checks，先核生成源/合同和保存文件 SHA，再对保存数组做形状、身份、复制关系、计数与已存数值差的检查。它不导入 Torch/candidate/reference，不重放派发或矩阵/反向，也不从结果目录动态 import。该入口会重算保存的标量误差及字节账关系，属于只读结果审查，不计新的 F/B；不能误说它完全不做任何算术或仅检查摘要。

## 进度、身份和失败边界

driver 首部使用普通条件 `if not __debug__`，在建目录/导 Torch 前拒绝 `-O`；没有 assert 节点。新输出目录排他创建，先创建共享 report/progress，再进入参照与候选。各路径 F/B attempted 先记、completed 在函数返回后记；autograd 与解析反向也有各自 attempted/completed。候选每条派发记录、已搬入目标的行、专家输出和贡献逐步挂入共享对象；参照每个已取得的 tensor-list 分别保存，避免后一个转换失败丢掉前项。

成功包 input、report、progress、manifest 共四文件，最终 report/progress 相同字节。身份绑定5个Python/config共6源与设计MD/JSON/notes三合同，README 不绑定。保存清单也在异常处理范围内，不因为数值完成就宣告整个包成功。

普通异常写入失败阶段、计数与 traceback，并尽力保存最后进度。非有限数组使 JSON 拒绝序列化时，不替换成0；failure 的纯身份/计数信息仍能单独保存，完整坏数组可能只留在内存，最后成功的有效 progress 保留。硬终止、磁盘故障或失败处理也不能写盘不保证完整恢复；这里没有注入故障或声称实际验证失败路径。

## 实际完成的检查与未完成项

- 五个 Python 文件用标准库 `ast.parse` 全部解析通过；没有 import、exec 或调用它们。
- AST 定点确认：唯一 `torch.autograd.grad` 调用点；Torch 只在参照函数内部 import；主入口顶层仅标准库和 protocol；protocol 的核验只读取可信 checks；全实现0个assert节点。
- `ast.literal_eval` 只读取独立 P 与检查器字面常量，和固定 JSON 比较均相同；没有生成派发表、执行排序或矩阵。
- config 逐字节与冻结 JSON 相同。三个固定合同 SHA 与 protocol 中的常量相同；全部七文件身份另列交接。
- 当前目录没有 results 或 __pycache__，没有 CLI help/run/verify、Torch import、派发、Y/L/梯度、通信或模型执行。实际新增机制调用为0。

尚待 root 源码接收后的备份、首次固定2F2B执行、33对实际比较、结果独立审读与异地cwd只读核验。静态通过不能写成数值通过。本批已停止写入，后续若出现真实问题，先留失败记录再按具体授权修复，不加第二fixture或改变输入追求结果。
