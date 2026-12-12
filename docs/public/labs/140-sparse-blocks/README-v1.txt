# Lab140：历史选成几块，答案会丢在哪里

## 1. 先做一次档案查询

档案先记录“键3的值是12”，中间改成27，末尾又堆了许多别的键。问题要求最后有效值及其记录编号。只看最后几个token容易漏掉修订；选中了含键名的块，也可能把下一块中的值漏掉。

本实验把问题拆成两层。程序对照用公开的键匹配和时间顺序规则选块，观察预算与边界如何影响证据。微型decoder则检查索引器的梯度、因果遮罩和恢复状态。前者的答题分数不是语言模型分数，后者的三步诊断也不是训练完成后的能力评测。

## 2. 数据里有什么

512个原创世界各有24–96条按时间排列的键值修订，键有16种、值有64种。每条记录保存ID、修订号和前一个版本ID；答案是目标键的最后可见修订值及证据索引。按世界哈希划分320训练、96开发、96测试，两个视图跟随同一个世界。

compact视图直接编码，offset视图在开头多放3个FILL token，保持记录顺序和答案，只移动块边界。它们共享任务模板，不是两份独立世界，也不称为格式分布外泛化。固定128项教学词表，每记录两个token，最长完整输入加目标203token；这不是MiniMax tokenizer。

数据文件中worlds保存记录，answers单独保存金标准；训练请求输出4个目标token：值、EVIDENCE标记、证据序号、EOS。测试答案用于固定控制的计分，不用于索引器训练或挑选参数。

## 3. 不装第三方包也能运行

在本文件所在目录打开终端，使用Python 3.10或以上。输出目录已存在时程序拒绝覆盖；重做请换目录名。

```bash
python -B build-data.py --output my-data
python -B check-data.py --data my-data --output my-data-check
python -B run-reference.py --output my-reference
python -B run-retrieval.py --data my-data --output my-controls
python -B resource-budget.py --output my-budget
```

前两步生成并检查世界、修订链、答案证据、划分与校验值。第三步做严格CSR往返、因果选块和LSE合并。第四步运行全部预登记几何组合，输出逐请求controls.jsonl和分组summary.json。最后一步只有公式估算，没有硬件实测。

参考结果保存在data-v1、data-check-v2、reference-v2、control-v1、budget-v1。便携包带有当前脚本及这些参考结果，可逐项比较新输出。

## 4. 先选块，再反向找query

每个GQA组独立打分，但同组query头复用选择。先遮未来token，再取每块max，最后选TopK；当前块占一个名额。k=1时只剩当前块，不能再偷偷追加一个远程块。

reference.py把query→block选择转换为block→query的CSR。row_keys明确记录所属batch与块号，按块号优先、batch其次排列；各行存该batch局部query编号并严格升序。不同batch都可以有query0，不能把它们当成同一条query。

JSON快照既检查SHA，也检查内部类型、索引范围、重复、因果性和预算。改完坏数据再重新算SHA，仍应被结构验证拒绝；哈希只能证明字节身份，不能证明内容正确。

局部注意力输出按LSE加权合并。两个单token块logit为0、ln9，value为0、10时，局部均值得5，正确结果是9。参考脚本对不等长批次、不同offset、块大小和预算做27组场景、1152次数值对照。

## 5. 为什么同样的k=2会有79与96

下表来自固定测试集96个世界、块大小4。dynamic_program给已知匹配键及其值更高分，并按记录新旧排序；它是写明规则的程序，没有学习权重。

| 视图 | 预算k | 方法 | 答案和证据全对 |
| --- | ---: | --- | ---: |
| compact | 2 | 完整记录 | 96/96 |
| compact | 2 | 最近块 | 0/96 |
| compact | 2 | 键匹配程序 | 79/96 |
| offset | 2 | 键匹配程序 | 96/96 |
| compact | 4 | 最近块 | 25/96 |
| compact | 4 | 键匹配程序 | 96/96 |

compact中一部分键和值恰好跨块，当前块占一名额后，仅一个远程块不够同时包含两者。移动3个前缀token就改变了边界，但没有改变问题知识。这个结果说明要检查“证据是否完整”，不能只统计“相关块是否命中”。所有3块大小×3预算×3方法×1024请求共27648项控制都保留；没有从测试集只挑成功案例报告。

## 6. 可选的PyTorch小模型检查

索引模型会用参数摘要核对恢复结果。这一步还需要 NumPy。请在独立环境安装包内的 CPU 依赖。安装时需要联网。先检查三个整数能否打印为 `[0 1 2]`，再做模型检查。

```bash
python -m pip install -r requirements-cpu.txt
python -c "import torch, numpy; print(torch.arange(3).numpy())"
python -B check-model.py --data my-data --output my-model-check
```

模型97280参数，2层、隐维64、4Q/2KV、head16、FFN128、词表128。每层索引有2个query头、1个共享key头。它用完整矩阵加mask实现数学参考，**不具备GPU稀疏kernel的计算节省**。

检查验证：LM不会穿过离散选择更新索引器；教师与索引输入detach后，KL只更新四个索引投影；故意移除输入detach会让骨干收到KL梯度。整batch与microbatch用各自全局LM/KL分母归一化，梯度应一致；全选时与dense logits一致，未来token改动不影响前缀，padding不改变目标。

诊断连续更新3步，第1步为完整注意力warmup，之后稀疏；在第1/2步各保存内存快照，恢复RNG、优化器、学习率调度、数据身份和阶段后重放。每次完整诊断实际20模型前向、14反向、6更新调用（含重放），最长连续3步；没有生成答案或完成200步训练。结果在model-check-v3/results.json，权重快照不随包分发。

## 7. 扩展实验时记录什么

[training-design.md](training-design.md)完整列出世界划分、四种模型对照、KL消融、200步/3seed方案、CPU与1/2/4/8GPU、计时、质量和恢复要求。大规模训练属于设计；无需付费API或默认租云GPU。

资源表区分注意力FLOPs、KV缓存和参考矩阵内存。选择2048个历史token不等于删除其他KV；材料化矩阵的教学实现也不能拿来证明稀疏加速。作者的109B/1M注意力速度与本实验的97280参数诊断分别归档。

读取新结果时同时核对数据SHA、输入支持集、dtype、硬件、冷启动、测量区间和完整任务分母。记录失败，不把失败请求移出分母，不把公式估算画成实测曲线。

## 8. 六个自查问题

<details><summary>为什么两个视图必须按世界一起划分？</summary>它们共享同一组事实和答案，只移动前缀。拆到训练与测试会把同一世界泄漏到留出集。</details>

<details><summary>当前块加k个远程块，还是一共k块？</summary>一共k块。当前块占一个名额；k=1就没有远程名额。</details>

<details><summary>重新计算坏CSR的SHA，是否就能恢复？</summary>不能。还要满足行身份、指针、局部query范围、顺序、因果性和预算等结构合同。</details>

<details><summary>程序控制96/96能证明MSA模型会全对吗？</summary>不能。程序直接使用写明的键匹配和时间规则，没有学出索引器，也没有语言模型生成。</details>

<details><summary>KL教师应该先平均logit吗？</summary>不应该。先在选中支持上对各query头独立softmax，再平均概率；索引输入与教师都需要按设计detach。</details>

<details><summary>保存模型权重，为什么还不算完整恢复？</summary>优化器、调度、RNG、数据游标与warmup阶段也会影响后续更新；本实验检查恢复后的结果与连续执行一致。</details>
