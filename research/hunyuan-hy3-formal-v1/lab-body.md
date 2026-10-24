# Lab148：规则改了，草稿怎样验证

## 1. 先手算一次撤销 {#download-and-start}

同名规则可以属于不同对象。D0.F原来是x+1，D1.F是2x，后来只把D0.F改成x−2。输入3时，两个答案分别是1和6。再撤销这次更正，D0.F应回到4，D1.F仍为6；不能把撤销解释成把所有记录清空。

<RuleRevisionLab />

[下载完整Lab148实验包](/labs/148-rule-drafts/rule-drafts-v1.zip)，解压到新建目录并进入该目录。包内有原创源码、数据、实际输出、来源说明与逐文件SHA；不含依赖或二进制模型检查点。也可先看[说明](/labs/148-rule-drafts/README.md.txt)、[文件清单](/labs/148-rule-drafts/PACKAGE-MANIFEST.json)和[SHA256](/labs/148-rule-drafts/SHA256SUMS.txt)。

```bash
python build-data.py --out my-data
python check-data.py --data my-data --out my-data-check
python check-protocol.py --data my-data --out my-protocol
```

这三条命令只需要Python标准库。已有目录会拒绝覆盖，重新运行时换一个输出名。模型部分需要已有PyTorch与NumPy；固定复现环境为Python3.13.7、Torch2.9.1+cpu、NumPy2.3.5，默认2线程，不下载预训练模型。

## 2. 世界、问题、模式是三个计数单位

生成器构造512个规则世界，每个有D0/D1与F/G、最多8条SET或REVOKE事件。系数a在−2至2，b在−5至5，输入x在−9至9。撤销只能指向先前有效的SET，不能撤销一次撤销。独立解释器重新解析公开DSL，按当前撤销集合向后找最近规则，不调用生成器求值函数。

每世界六题：当前值、历史值、同名跨命名空间值、生效事件编号、撤销后的值和缺失规则。每题有direct、brief、audit三种输出，合3072题、9216模式目标。按完整语义世界划分320/64/64/64个世界为训练、验证、测试和未见包裹措辞；训练5760样本、验证1152样本。同一世界的题和模式不会跨划分，但局部数字、系数和词语可以重复。未见措辞组也换了世界，不能当作只改变措辞的因果对照。

缺失类别只放元数据。模型题面仍用CURRENT查询，不能看见一个叫MISSING的任务名就猜NA。data-v1曾有这个捷径，data-v2已在训练前修正；当前下载包采用v2。

direct证书为空；brief的`U=e1,e2`列答案实际依赖的有效SET；audit的`S=...;R=...`列四个键的有效SET及截至该位置发生的撤销。它们是公开可复算证书。目标固定为CERT、证书字节、ANSWER、答案字节、EOS；0是PAD，1–256对应UTF-8字节加1，257–265为结构标记。正文里打出的`<EOS>`仍是普通字节。

最长提示218、目标50、完整监督263词元，放得进1024上下文与256输出预算。格式闭合、答案正确、证书正确分别评分；已知0、未知NA与非法题面分别处理。

## 3. 四个主层，另加一个未来预测块 {#model-contract}

主模型隐藏宽64，4个查询头、2个KV头，每头24维。查询投影拼成96维再投回64；首层Dense中间192，其余3层是8选2路由专家加1共享专家，专家中间32，不做容量丢弃。QK逐头RMSNorm后应用RoPE。sigmoid分数加冻结偏置只用于选专家，混合权重从原分数取出、归一化乘2.826，再加共享输出。

MTP取主末端归一化表示h_t和下一词元嵌入，各自归一化后按[嵌入,h_t]拼接，经128→64投影、一个辅助块及末端归一化，用共享输出矩阵预测再下一个词元。主输入与主输出矩阵彼此不绑定。实数参数共395632，其中主312832、MTP新增82800；32个冻结路由偏置元素另列。这是明确写出的原创缩小构造，不是Hy3原生模型复现。

对每个样本，主损失先除自己的有效目标数，MTP再除自己的有效目标数，然后按样本平均：

$$
L=\frac1B\sum_b\left(\bar\ell_b^{main}+\lambda\bar\ell_b^{MTP}\right).
$$

辅助路径不能跨文档、padding或已消费的EOS借下一题的词元；预测目标本身可以是EOS。辅助有效数为0时该项贡献0并报告，主有效数为0则拒绝。过滤掉无效相邻对以后，剩余MTP消费位置可能有缺口，必须保留原位置，不重新编号。

```bash
python check-model.py --data my-data --out my-model-check
python check-targets.py --out my-target-check
python estimate.py --out my-estimates
```

核心核对包含284项模型断言、18项目标断言、14坐标有限差分及完整长样本反向。缓存保存ID、有效位、文档、位置与KV，绑定请求、配置、模型和源码；分支与裁剪返回独立存储。计算合同通过之后，仍要检查完整训练和生成。

## 4. 用六步训练核对恢复 {#training-recovery}

下面每步取2道题、每题三模式共6样本，第3和6步验证前2题共6样本。先连续运行，再从第2步保存处继续：

```bash
python train.py --data my-data --out my-full --updates 6 --batch-questions 2 --validate-every 3 --validation-questions 2
python train.py --data my-data --out my-paused --updates 6 --batch-questions 2 --validate-every 3 --validation-questions 2 --stop-after 2
python train.py --data my-data --out my-resumed --updates 6 --batch-questions 2 --validate-every 3 --validation-questions 2 --resume my-paused/checkpoint.pt
```

每条命令实际退出后再运行依赖它的下一条。检查点不只保存模型，还包含Adam两组参数状态和逐参数步数、全部RNG、数据游标、恒定学习率计划、验证历史和身份。连续6步与2+4的完整payload相同，分段日志拼接同连续日志；文件容器SHA可能不同，比较时分清容器字节与张量/元数据内容。

26个训练坏状态被拒绝，包含重算摘要后的缺失Adam状态、负二阶矩、错误步账/参数顺序/学习率、错误RNG、游标和验证历史。摘要用于发现损坏，不认证文件制作者。CLI是CPU单进程参考入口，`WORLD_SIZE`非1会拒绝；多GPU按第7节设计另行实现与验证。

## 5. 候选尚未验证，也能暂停 {#pending-recovery}

同一个主模型先选锚词元，MTP递推提出一个或两个候选，目标批量核验。greedy首个不匹配处更正；随机模式按p/q接受，拒绝时从归一化正差分布抽替代；全部接受且有预算时再抽一个目标词元。

<DraftVerificationLab />

目标缓存先裁回已接受前缀，再追加替代或额外词元。当前参考实现用真实主表示刷新MTP的已提交缓存，丢弃递推提案分支；这个明确的恢复过程有额外计算，不能据候选数直接推加速。

```bash
python generate.py --data my-data --checkpoint my-full/checkpoint.pt --out my-random --limit 1 --max-new 8 --depth 2 --temperature 0.9
python generate.py --data my-data --checkpoint my-full/checkpoint.pt --out my-pending --limit 1 --max-new 8 --depth 2 --temperature 0.9 --pause-on-pending-after 8
python generate.py --data my-data --checkpoint my-full/checkpoint.pt --out my-continued --limit 1 --max-new 8 --depth 2 --temperature 0.9 --resume my-pending/generation.pt
```

本次检查点在提交8词元时恰好已有1请求完成、下一请求候选待核；这个参数按总已提交词元设门槛，不保证任意模型都停在相同请求边界。待核状态含候选概率、提案缓存/隐藏状态、提案前后RNG与已提交缓存；恢复先重放验证，再继续保存的原状态。

第一批候选尚未提交、提交4词元的ready阶段、上述8词元边界都恢复到相同24词元输出与完整payload。三请求逆序运行仍保持各自完整状态，因为随机流由请求ID与seed独立派生。27个生成坏状态拒绝包括重新计算摘要后篡改KV、概率或隐藏状态。32组精确分数条件树与86项实际接受/残差函数检查单独核分布，不把一次随机轨迹相同当分布证明。

## 6. 输出失败也留在分母里

固定同一个6步检查点，对同一世界的六题各生成三模式，统一256词元上限：

```bash
python generate.py --data my-data --checkpoint my-full/checkpoint.pt --out my-base --limit 6 --max-new 256 --depth 0
python generate.py --data my-data --checkpoint my-full/checkpoint.pt --out my-single --limit 6 --max-new 256 --depth 1
python generate.py --data my-data --checkpoint my-full/checkpoint.pt --out my-double --limit 6 --max-new 256 --depth 2
python evaluate.py --data my-data --samples my-double/samples.json --out my-score --limit 6
```

| 路径 | 请求 | 输出词元 | 提出/接受候选 | 合法格式 | 答案正确 |
|---|---:|---:|---:|---:|---:|
| 逐词元目标 | 18 | 3825 | 0 / 0 | 0 | 0 |
| 单候选 | 18 | 3825 | 1907 / 6 | 0 | 0 |
| 双候选 | 18 | 3825 | 3763 / 6 | 0 | 0 |

三路径ID序列、完成状态、停止原因相同，联合正确0/18，证书正确0/12，direct证书不适用。它证明本次完整生成一致，短训练仍未学会协议。只屏蔽PAD，未加语法约束或答案修补；同一世界18请求也不能估计泛化。查看[实际结果汇总](/labs/148-rule-drafts/execution-summary.json)及[完整逐题评分](/labs/148-rule-drafts/score-greedy-double-v1/scores.json)。

评分独立解析原始ID，不相信输出附带的缓存解析；由公开DSL重算答案再核冻结labels。人工构造的正确、错证书、错答案、缺失和未完成输出只测试评分器，不混入模型结果。真实训练和生成子进程先探测禁读文件，再执行CLI，执行期受保护读取为0；这只是受检Python路径的读审计，不是操作系统沙箱。

完整包已在仓库外运行15命令：14成功、1预期覆盖拒绝；19份数据/输出逐字节一致，5份完整payload一致。计时文件保留参考组件耗时；三条长生成曾并行执行，不能把耗时比称为独占硬件加速比或首词元延迟。

## 7. 完整学习与单至八GPU方案 {#full-design}

下面保留完整实施设计。已执行的是上述有限CPU诊断；三seed1000步、辅助监督/证书控制与多GPU是待执行方案。训练CLI每个验证点报告教师强制损失，生成合法率与答案/证书指标需对保存检查点单独执行生成和评分，不能将两者混成同一种验证。

FULL_DESIGN

## 8. 六个自查问题

<details><summary>1. 撤销e3之后，为什么不能把所有历史都清空？</summary>
撤销只改变指定事件是否有效；旧规则与其他命名空间仍可能需要。例中D0.F回到e1，D1.F保持e2。
</details>

<details><summary>2. 512世界、3072题和9216目标为什么都对？</summary>
每世界六题，每题三种输出模式；划分以完整世界为单位，不能把不同模式随机分到训练与测试。
</details>

<details><summary>3. 两个候选都在目标缓存中，是否都能发出去？</summary>
不能。它们只是被计算过；首次拒绝之后的后缀要移去，再按规则追加替代词元。
</details>

<details><summary>4. 待核检查点只存已提交长度和KV够吗？</summary>
不够。还需要请求与模型身份、候选、概率、草稿分支、阶段与随机状态，才能继续同一条轨迹。
</details>

<details><summary>5. 输出不合法，删掉以后再算准确率可以吗？</summary>
不可以。它仍是被请求的样本；缺失和未完成输出也留在分母，格式、答案和证书分别统计。
</details>

<details><summary>6. 三条输出相同，是否证明MTP更快或模型学会规则？</summary>
没有。本次正确0/18，参考刷新有开销；一致性、质量和速度是三项独立结论。
</details>
