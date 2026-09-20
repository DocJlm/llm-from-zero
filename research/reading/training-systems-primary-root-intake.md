# 训练系统首批原始资料与 Lab66：主代理接收记录

2026-09-20。本批接收的是第12编最先采用的内存与 Roofline 资料，以及 Lab66 的首次执行前设计和实现。来源获取、按范围阅读、静态审查与实际运行是四种状态，分别保留。此记录创建时 Lab66 尚未执行。

## 原始资料的阅读与身份

内存资料由 `olmo_lab_review/llama2_appendix` 阅读并交付。主代理完整读取其 handoff、primary-notes、example-design、lab66-review 和 finalize.py，阅读台账本身仅先读前55行；其完整范围由 finalize.py 中的逐文件记录与交接说明核对，没有把十份来源都登记为主代理全文阅读。主代理另外直接读取固定 PyTorch v2.8.0 来源：`torch/autograd/graph.py:238–319`、`torch/optim/adam.py:138–211`、`torch/optim/optimizer.py:211–217,997–1050`。这些范围分别支持 pack/unpack 对象合同、Adam 状态延迟创建、step 的标量 dtype，以及 None 梯度与零梯度的区别。

主代理使用只读标准库程序逐项计算 `training-systems-memory-freeze.json` 中的字节数和 SHA256，11份成果与18份来源全部一致。没有重新运行会写台账的 finalize.py。来源固定在 PyTorch v2.8.0 的 `ba56102387ef21a3b04b357e5b183d48f0afefc7`；冻结文件 SHA256 为 `33038051b64fde51643a0316ed22f33e656b2323767a81ec04560f5f9496201a`。具体哪些章节全文、哪些行部分读、哪些网页仅用于版本核实，仍以来源代理台账为准。CUDA 内存可视化页的两幅图未查看，不能据文字范围补报看过图。

Roofline 资料由 `olmo_lab_review` 阅读并交付。主代理完整读取 reading、notes、teaching-design、handoff 和冻结辅助脚本，执行该脚本的只读身份检查，6份成果与59份缓存全部一致。主代理直接读了 CACM 2009 原文物理第2、3页（印刷页66、67）的文字及图像；第3页首次文字输出被截断，随后压缩布局空白重读并结合图片补齐。另直接读了 CUDA 带宽与 Nsight Roofline 的两份 adopted.txt 范围文本，未查看两幅 NVIDIA 图片。论文12页全文及图表的阅读是来源代理的实际工作，不冒称主代理又读了一遍。冻结文件 SHA256 为 `18c7c9c42feb39deb258f1281762f2d05ec08a946d276d2d311257428c84bb3f`。

CACM 2009 在线补充材料获取失败。2008 Berkeley 报告的前两页与附录相关范围是另一份资料，不登记成2009补充材料，也不登记成完整读过2008报告。论文表4的 Sun FFT 比值疑点保留；正文不拿该行充当精确自洽的教学算例。

## 本批具体采纳的内容

- `saved_tensors_hooks` 保存的是 pack 返回对象。采用 `detach()` 返回对象和外部弱引用，不让观察表额外持有输入 Tensor 的强引用；同一时刻按 storage 基地址、容量及设备去重。历史保存事件数、当前可访问包装对象、全部活跃分配不是同一数量。
- Adam 状态按拿到非 None 梯度的参数对象延迟创建。默认 dtype 仍为 FP32 时，本实验的 FP64 参数并不让每个 step 标量自动变成 FP64；29个对象的 step 载荷是116字节，须与两份矩分开。
- `zero_grad(set_to_none=True)` 移除梯度引用，不移除优化器矩状态；删除 logits/loss 是另一个动作。由此可以教读者按执行阶段列账，而不是把参数字节数乘常数后称作峰值。
- Roofline 的字节数必须指出跨越哪一级存储边界，FLOPs、带宽和计算上限必须使用匹配条件。曲线给出的限制不是一次真实计时；几个串行阶段分别计算的时间下界也不能被全程平均强度随意替代。

## Lab66 首次执行前审查

主代理之前已完整读取固定 Lab28 解码器271行，并编写 Lab66。独立代理完整审读初版 observe.py/config/README，修订后再读改动范围。唯一发现的问题：当步 loss/logits 已采集，但 row 直到 step 成功后才加入报告，异常时可能丢掉已采集值。执行前已改成创建 row 即加入报告，以 `complete=false` 标记未完成步骤；这个修复没有增加任何模型调用。

接收的最终静态审查为 `training-systems-execution-code-review.md`，主代理本轮全文读取；SHA256 为 `c79a942f558b73509f6444c523776582010556344cca672bb6ec356645d62e9e`。Lab66 当前代码 SHA256 为 `6c9b0c33622c2bb553bbcd698e10fef2878d4be279c5924544567723f85cfec8`，配置为 `05982c764ce18372de8c3d3ea786b689ccfb563e1aaf3c125deed93b13d13098`。设计审查的5项问题均已在首次执行前闭合，最终设计 SHA256 为 `475096cfe0a8af051304229f0bdaba8f739208e280cccfa69ad9ab8977a0ff7d`。

允许的下一步是按这份固定配置执行一次：无 hook 对照与有 hook 观察各两次更新，共4次前向、4次反向、4次 AdamW step、32个目标呈现。没有新的测试集、模型质量目标或 GPU 计时任务。此处所有数值对照仍是待执行项目，不能因为静态审查通过就填成实测通过。
