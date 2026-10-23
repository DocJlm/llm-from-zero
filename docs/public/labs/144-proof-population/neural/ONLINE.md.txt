# 候选里有证据，系统最后会选中吗

本页把实际神经模型接到候选搜索。先完成[神经训练入口](README.md)中的G/V/F准备；CPU规则版与本页分别记录，不能混为同一模型成绩。命令在`labs/144-proof-population`执行，输出目录须尚不存在。

## 1. 先把一次候选留下来

G输出的token即使无法解析，也原样进入请求记录。候选保存原题、父代、生成请求、每次裁判输出、被选批评、结构摘要与最终选择。只有完成规定的全部验证调用，才成为完整候选；预算中途停止时，已发生的调用仍保留和计数。

每个阶段都区分三件事：输出能否按约定读取、裁判怎么判断、精确内核是否接收。格式检查不会替代数学验证。格式失败的候选不会因为裁判碰巧说“无错”就获得有效满分，模型原判断仍单独保存。

## 2. PATCH只能改获准的位置

原证书的一步系数写错时，局部修补应只给出`field=coefficients`、该步骤位置和新系数列表。当前操作一次只改一个字段；它不能顺便修改题目、其他步骤、风格或整个证书。

允许字段由被选批评决定：错误系数对应coefficients，错引用对应inputs，错误规则对应rule，缺结论对应conclusions。批评无法解析或父证书不成形时，没有获准位置。被拒绝的修改会留下原输出与拒绝原因，原父代不变；不会把没修改的父代冒充成功修补。

PATCH允许的是一种操作，不是正确性结论。即使字段与位置合法，新系数仍可能错误，后续须经过神经裁判和独立内核评估。超过正常嵌套深度的JSON也按格式失败记录，不让它使流程崩溃。

## 3. 局部修补与比较模型怎样得到

PATCH使用同一279168参数架构，从F初始化；RANK从V初始化。它们是本实验的任务适配，不是对原报告私有模型分工的声明。

```bash
python -B neural/prepare-online-roles.py --data data-v2 --candidate-corpus corpora/v-144 --out corpora/online-144
python -B neural/train-online-roles.py --data data-v2 --corpus corpora/online-144 --stage PATCH --source runs/f-144/checkpoint.pt --updates 1000 --seed 144 --out runs/patch-144
python -B neural/train-online-roles.py --data data-v2 --corpus corpora/online-144 --stage RANK --source runs/v-144/checkpoint.pt --updates 1000 --seed 144 --out runs/rank-144
```

离线准备器读取V阶段的实际G样本与有来源标记的受控候选。PATCH教师只取一个经精确内核接收的修补字段；不能单字段修复的例子列出原因。RANK将同题候选两两比较，按内核结论分数标为0左、1右、2平局，并保留正反顺序。所有候选继承原题split，test和unseen不得进入训练。

本批短数据来自2道train题与1道dev题，得到15个PATCH例与330个有序RANK例；它们不是新增独立题目。短更新只检查入口与梯度，不表示模型已学会修补或比较。

## 4. 真正比较两份候选

排序器面对左右候选，分别计算标签0、1、2连同结束标记的序列概率。三个标签都是一个数字加结束标记，避免短标签自然占便宜。选择最大概率标签；平局标签再按保存的种子解平局。

每场三票时，显示顺序左右交替，再把模型选择映射回原候选ID。这样可以观察位置偏好，不能宣称消除了它。每个标签的对数概率、归一化概率、展示顺序与实际票都保留。

小模型只有256上下文，因此排序提示词分别保留题目和左右证书的头尾，给两边分配空间，不能让长右侧把左侧全部挤掉。中间内容会省略，完整输入仍留在记录中。这不是通读两份完整长证明，不适合据此作自然语言证明能力声明。

## 5. 跑两轮搜索，分别算预算与正确性

```bash
python -B neural/search-online.py --data data-v2 --config neural/configs/online-small.json --split test --limit 2 --g runs/g-144/checkpoint.pt --v runs/v-144/checkpoint.pt --f runs/f-144/checkpoint.pt --patch runs/patch-144/checkpoint.pt --rank runs/rank-144/checkpoint.pt --out searches/online-small
python -B neural/evaluate-online.py --data data-v2 --run searches/online-small --out scores/online-small
```

小配置N4/M1/R2，每候选验证两次，最多两轮PATCH+REWRITE，单次自由输出上限16token，专用于接口诊断。它不会给完整长证明提供足够生成空间，不能拿该诊断判断模型的解题能力。兄弟摘要在轮首冻结，只提取结构和裁判结果，不读取精确真值，也不调用模型。摘要明示其规则来源。当前F/PATCH离线样本的siblings为空；在线非空摘要属于需要另外对照的输入变化，不能由本次接口检查推断收益。

表述和步骤改名不会制造新的证明身份；不同结构仍不等于统计独立。保留论文/博客两种候选选择配置，满分者不再选作父代。

预算使用固定分词器的逻辑提示词token加采样或评分输出token。提示词计数在滚动上下文截断前；模型实际处理的上下文token另记。排序六个评分token不是六个新生成token，也不是费用。每次调用前检查已用预算，最后一条完整调用可能超额，超出部分仍计入。排序额度不足时记录最高有效分退路及原因，不能悄悄换成精确答案。

独立评估才导入精确内核，分别报告池中有没有有效证书、最后是否选中、选漏数量、裁判接收与假接收的分母，以及有效父代被修成错误的比例。分母为0时给null，不编造0%的表现。

## 6. 轮次恢复与无模型回放

同一搜索命令加`--stop-after-round 1`，换新目录保存；恢复时保留参数、换输出目录并加`--resume <暂停目录>/checkpoint.json`。仅支持完整轮次边界，不声称任意模型调用中途恢复。

每个请求的采样种子由全局seed和请求ID导出，括号和解平局也绑定各自ID。恢复先核来源、数据、配置、模型检查点和运行版本，再按已有请求重建历史；成功调用不会重复采样或重复计数。

```bash
python -B neural/search-online.py --data data-v2 --config neural/configs/online-small.json --split test --limit 2 --replay searches/online-small/checkpoint.json --out searches/online-replay
```

回放不需要权重，也不执行神经模型。它重算token账本、候选处理、父代、摘要、票与最终选择，检查其是否与保存输出一致。它不能证明模型当时真的生成了这些字节，也不能替代重新推理；实际运行记录、文件SHA和回放证据分别保存。

## 7. 完整配置与CPU到8GPU设计

`online-report-shape.json`给N32/M4/R10/Kverify4/每场3票的完整形状，生成/修补上限4096token、验证512。无早停、父代足够且最终四选一时，每题112候选、448次验证、9次排序，共569次模型角色请求。结构摘要不调用模型，因此不能照搬包含112次模型摘要的681次估算。每次排序还对三个标签评分，实际前向工作以日志为准。

CPU默认路径先做各角色3次更新和小搜索。完整G/V/F/G-RL的单GPU与2/4/8卡训练入口沿用[训练设计](../training-design.md)。PATCH/RANK适配入口目前为CPU；扩展设计使用同样模型、全局batch16和token归一化，2/4/8卡各8/4/2窗口，保存每rank RNG，并修正DDP平均的world_size因子。不能把各卡均值直接再平均；此扩展不是已实现的GPU适配CLI。

搜索并行设计优先按题分到GPU，每题保留完整档案；题内请求若异步，先冻结摘要，再按固定候选ID归档。每卡加载所需角色权重，记录真实加载内存和批大小，不能仅用五份参数量推断峰值显存。全局token预算需统一分配与回收，不能让每卡各自独享总预算。当前在线入口为CPU，多GPU实现与状态验证仍待扩展，不把设计写成实测。

## 8. 六个自查问题

<details><summary>PATCH字段合法，证书就正确了吗？</summary>
不是。字段检查只限制修改范围，数学正确性仍由独立内核检查。
</details>

<details><summary>15个修补例和330个比较例，是345道独立题吗？</summary>
不是。它们来自同三道题及候选组合，划分和统计须保留题目分组。
</details>

<details><summary>左右交换后投三票，就能说排序无偏吗？</summary>
不能。须查看实际概率、票与位置影响；交换只是一个可观察的对照。
</details>

<details><summary>为什么排序记六个输出token，却没有新证明？</summary>
它对三个“标签加结束标记”评分，共六个评分token，与自由采样不同。
</details>

<details><summary>回放成功能证明权重运行过吗？</summary>
不能。回放只证明给定输出与后续处理一致，实际模型执行另有日志和状态证据。
</details>

<details><summary>短搜索全部失败，是否该补入参考答案？</summary>
不能。应保留失败、输出上限与训练步数，说明这是接口诊断；参考答案只用于独立评估和明确标记的离线监督。
</details>
