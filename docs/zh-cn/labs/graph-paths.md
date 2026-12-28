---
id: lab-graph-paths
title: 两门课都叫入门课，怎么找对教室
description: 沿八条校园记录做多跳检索，比较按名称和按编号接线，检查多走一步怎样把有用的证据挤出第一名。
kind: lab
part: 检索与应用
order: 407
hardware: 浏览器可直接操作，离线复算用 Python 3.10 或更新版本的标准库，测试用 sqlite3
code: labs/202-graph-paths
sourceChecked: 2026-12-27
prerequisites:
  - id: course-fusion-and-reranking
    title: 找到候选以后，再检查谁真的相关
    link: /zh-cn/course/15-applications/fusion-and-reranking
related: [course-traceable-index, course-retrieval-grounded-answers, course-retrieval-answer-evaluation, lab-notice-reranking, model-bge, paper-bge-m3]
sources:
  - title: Datawhale，图检索示例的关系记录
    url: https://github.com/datawhalechina/all-in-rag/blob/583a61b09869bc3afc4552289171f6ec188f2c76/data/C9/cypher/relationships.csv
    version: 固定提交 583a61b，按整表复算关系编号与起点加关系编号的不同取值数。
  - title: Datawhale，图检索示例的关系图
    url: https://github.com/datawhalechina/all-in-rag/blob/583a61b09869bc3afc4552289171f6ec188f2c76/docs/chapter9/images/9_1_1.svg
    version: 固定提交 583a61b，按节点中心、箭头方向和圆周核对图中连接。计数只含关系名完整显示的 SIMILAR。
  - title: Datawhale，按分类建立相似关系
    url: https://github.com/datawhalechina/all-in-rag/blob/583a61b09869bc3afc4552289171f6ec188f2c76/data/C9/cypher/neo4j_import.cypher#L239-L252
    version: 固定提交 583a61b，核对候选方向与 LIMIT 所在位置。社团练习的三种顺序由本书指定。
  - title: Neo4j，LIMIT
    url: https://neo4j.com/docs/cypher-manual/current/clauses/limit/
    version: Cypher Manual，LIMIT 与行序保证。
  - title: Datawhale，all-in-rag 相邻步骤的匹配条件
    url: https://github.com/datawhalechina/all-in-rag/blob/583a61b09869bc3afc4552289171f6ec188f2c76/data/C9/cypher/neo4j_import.cypher#L286-L294
    version: 固定提交 583a61b，核对 286–294 行与两份图数据。借相机的流程和互动由本书另写。
  - title: SQLite，SELECT
    url: https://www.sqlite.org/lang_select.html
    version: 连接与 ON 条件、ORDER BY 的多列排序。离线程序以 SQL 作第二种核对。
  - title: Datawhale，all-in-rag 图检索示例
    url: https://github.com/datawhalechina/all-in-rag/blob/583a61b09869bc3afc4552289171f6ec188f2c76/code/C9/rag_modules/graph_rag_retrieval.py#L263-L351
    version: 固定提交 583a61b，多跳分支里关系匹配加分和候选限额。校园数据、评分式与程序为本书另写。
---

<script setup>
import GraphPaths from '../../.vitepress/theme/components/GraphPaths.vue'
import RouteSteps from '../../.vitepress/theme/components/RouteSteps.vue'
import EdgeBudget from '../../.vitepress/theme/components/EdgeBudget.vue'
</script>

# 两门课都叫入门课，怎么找对教室

离上课只剩五分钟。你刚加入摄影社，群里有人说去松木教室，有人让你去青瓦教室。两个人都贴出了真的课程通知，标题也都写着“入门课”。该往哪儿走？

先把两张通知的标题遮住，找一下课程编号。

## 先沿记录号走两步 {#join-course}

| 记录 | 从哪里出发 | 关系 | 到哪里去 |
| --- | --- | --- | --- |
| 01 | 摄影社 | 开设 | 入门课 P7 |
| 02 | 合唱团 | 开设 | 入门课 V4 |
| 03 | 入门课 P7 | 上课地点 | 松木教室 |
| 04 | 入门课 V4 | 上课地点 | 青瓦教室 |
| 05 | 入门课 P7 | 报名处 | 报名台 |
| 06 | 报名台 | 设在 | 东厅 |
| 07 | 资料柜 | 设在 | 东厅 |
| 08 | 失物处 | 设在 | 东厅 |

从摄影社出发，沿 01 走到 P7。再找一条从 P7 出发、写着上课地点的记录，只有 03。现在可以回答“去松木教室”，也可以把 **01 和 03 一起给同学看**。只发 03，同学还不知道 P7 属于哪个社团。

在这种表示里，社团、课程、地点都是**节点**。一条记录就是一条有方向的**边**。走过一条边叫一跳。把两条或更多关系接起来找材料，就用到了**多跳检索**。找到材料后，还可以把路径和问题交给模型组织回答。本实验把最后一步写成明确的复核规则，方便定位哪一步丢了证据。

## 哪两条记录被接错了 {#broken-link}

先保留“按名称接”。找出中途换了课程编号的那一条。再选“按编号接”，看看哪间教室消失。这里把能走到的教室和大厅都列为候选，只把最高分的路径送去复核，同分第一全部送去。

<GraphPaths />

按名称时，01 的终点和 04 的起点都显示“入门课”。一旦对照编号，就会发现前者是 P7，后者是 V4。这解释了为什么**引用的两份材料都真实，接出来的结论却可能错**。按编号接只能约束中间节点相同，不能替你检查关系是否回答了问题。

<details>
<summary>保留按名称接和两步，撤下 03。只剩一间教室，能直接报给同学吗？</summary>

剩下 01 → 04。即使没有别的候选，P7 和 V4 也没有变成同一门课。复核后只能说资料不足。再改用编号，此时连候选也没有。两次的最终回答相同，第一次需要修正接线，第二次需要补回缺失的上课通知。

</details>

再改一个条件。假设合唱团也搬到松木教室，记录 04 的地点随之改变。现在把两条路线里的编号全遮住，它们都读作“摄影社 → 入门课 → 松木教室”。把相同文字合并为一行后，地点看起来没有争议。可只要有人索要证明，仍得在 01 → 03 和 01 → 04 中选出编号接得上的那一条。**先核对证据，再合并展示**，才能保留这项区别。这个假设只用于纸上练习，控件和下载包仍用原来的两间教室。

## 多走一步，为什么反而答不出 {#one-hop-more}

按“还原”，改用编号，再把上限从两步改到三步。路径 01 → 05 → 06 也通了。它确实能带你到东厅，但在那里找到的是报名台。

为什么它能排第一？假设写检索程序的人认为“经常被提到的地点值得优先看”，又想给直接提到上课地点的记录一点优待，于是定了一个简单的分数。

- 松木教室只有 03 指向它，得 1 分。最后一步写着上课地点，再加 1 分，共 2 分。
- 东厅有 06、07、08 三条记录指向它，得 3 分。最后一步写的是“设在”，没有加分。

07 和 08 都没出现在从摄影社走来的路径上，仍然影响了结果。松木教室已经进入候选，却没能进送审名单。复核的人手里只有报名台的依据，只能答资料不足。再勾选“末步只留上课地点”。先筛掉关系不符的那条路，再排序，松木教室就回来了。

把这三次结果对照[候选、重排和交付](/zh-cn/course/15-applications/fusion-and-reranking)。加一分仍允许其它关系胜出。若问题明确要上课地点，就可以把它列为入选条件。换成“第一次去参加活动，在哪里办手续”，原先被挡下的报名路径反倒值得读。

<details>
<summary>去掉资料柜和失物处两条记录，能改变摄影社的回答吗？</summary>

按编号、最多三步、不限制末步，保留 03。去掉 07、08 后，仍能从摄影社走到原来两个地点。东厅只剩 06 指向它，从 3 分降到 1 分。松木教室仍得 2 分，成为首位。这次候选路径没变，改变的是计算名次时用到的其它记录。

</details>

## 每一步都有出处，为什么整条路线走不通 {#same-procedure}

上完课，摄影社允许大家借相机。通知 P7 写了两种办法。走自助柜，要先预约，收到柜码才能开柜。走服务台，要先出示证件，签字后由值班员把相机交给你。

有人把两栏拆成六张卡，留下通知编号和步号。检索程序拼出“预约 → 签字 → 开柜取机”。三张卡都来自 P7，步号也是 1、2、3。可走到柜子前，你手里哪来的柜码？

先看图里选中的三张卡。把第二步改成“收取柜码”，再点“还原”，把连线条件改成“还要同一流程”。两种改法都能发现问题，哪一种能让程序以后也拒绝这种拼接？

<RouteSteps />

第一种只改了这一次选中的卡。只看步号时，每一步都能从两张卡里挑一张，一共 2 × 2 × 2 = 8 条路线。第二种改了连接条件。第一步选了哪一列，后两步就只能沿那一列走，留下 2 条。被拦下的 6 条里，每张卡都是真的。

<details>
<summary>如果两栏都写到第五步，会多出多少条混合路线？</summary>

每多一层，可选路线数都翻倍。只看步号会有 32 条，保留流程编号仍有 2 条，于是有 30 条会中途换列，比三步时多 24 条。

建索引时给每张卡保留通知编号、流程编号、步号和原文位置。接下一步时，先让前两项相同，再找步号恰好多一的卡。若通知明确允许去服务台补领柜码，就把这条有出处的例外单独接上。原文没写时，不能因为两张卡步号相邻就允许换列。

</details>

<details>
<summary>记录写着同一个编号，就能把第二条删掉吗？</summary>

假设两个社团各自从 01 开始给通知编号。摄影社的 01 和合唱团的 01 说的是两件事。把它们放在一张表里，得先问清楚这个编号是在哪个范围内发的。

试着在[这张关系表](https://github.com/datawhalechina/all-in-rag/blob/583a61b09869bc3afc4552289171f6ec188f2c76/data/C9/cypher/relationships.csv)里找 `R_000001`。这个关系编号出现了 33 次。全表 6,055 行，`relationshipId` 这一列只有 257 个不同取值。若每个值只保留第一行，会丢掉 5,798 条。把起点 `startNodeId` 和关系编号合在一起看，这一版才有 6,055 个不同组合。换表或更新数据以后还要重新检查。

</details>

## 能从 A 查到 C，为什么从 C 查不回 A？ {#edge-budget}

社团目录新增了一个功能。打开摄影社 A 的页面，可以看到同属艺术类的合唱团 B 和画社 C。画社的同学点开自己那一页，却连一个推荐都看不到。管理员检查了分类，三家都填对了。问题会出在哪儿？

目录给每个推荐方向存一条记录。A → C 表示从摄影社的页面能找到画社。从画社的页面找摄影社，还得存 C → A。现在有三家社团，每家可以推荐另外两家，一共六条。假设索引最多只收四条，查询时只沿已经存下的箭头往前走一步。

先看序号 5 和 6 从哪里出发。保持上限为 4，改选「轮流分配」，再选「成对保留」。这三种排法都用了四条，能查到推荐的社团数、能够往返的社团对数各是多少？

<EdgeBudget />

按起点排，A 和 B 各用两条，轮到 C 时没名额了。A → C 和 B → C 都留下了，**有两个社团指向 C，和从 C 出发能找到谁，是两个问题**。此时把每页显示上限从一个推荐改为十个，画社仍然查不到结果。先去查建索引时留下的记录，再去调[查询时的候选数](/zh-cn/course/15-applications/fusion-and-reranking)。

<details>
<summary>把上限减到三条，能让每家都有推荐，还能沿原路返回吗？</summary>

轮流分配会留下 A → B、B → C、C → A。每家都有一个去处。从 B 可以经 C 绕回 A，但少了 B → A 这条直接回程。成对保留时，三条的预算只够存一对，第三家没有推荐。最少要两对，也就是四条，才能同时照顾三家并让每条都能直接折返。

如果只存一条记录、查的时候允许从两头出发，会怎样？这适合两端地位相同的关系。换成前面的“开设”，可以反向查一门课由谁开设，却不能说这门课开设了一个社团。

</details>

### 六条里挑四条，漏掉一家有几种挑法？ {#four-of-six}

先猜，再运行下面几行。把 `AB` 看成从 A 到 B。`combinations` 每次取不同的四条，换个先后次序仍算同一种。花括号收集每条的第一个字母，相同字母只留一次。

~~~python
from itertools import combinations

arrows = ["AB", "AC", "BA", "BC", "CA", "CB"]
missing = []
for kept in combinations(arrows, 4):
    starts = {edge[0] for edge in kept}
    if len(starts) < 3:
        missing.append(kept)
print(len(missing))
print(missing[0])
~~~

一共 15 种，程序找出 3 种有社团查不到推荐。第一种是 `('AB', 'AC', 'BA', 'BC')`。漏掉哪一家，就必须同时舍去它发出的两条。只有两个舍去的位置，别的四条全要留下。三家各对应一种。只有在 15 种选择等可能时，才可以把 3/15 解释成漏掉一家的概率。

再看[一段实际的建图脚本](https://github.com/datawhalechina/all-in-rag/blob/583a61b09869bc3afc4552289171f6ec188f2c76/data/C9/cypher/neo4j_import.cypher#L239-L252)。这一段比较两个节点的分类和标签，排除相同编号，把送往写入步骤的候选行限制在 1,000 行。这个数管的是这批候选的总量，没给每个起点单独留位置。脚本在这里没写排序条件。[Neo4j 对 LIMIT 的说明](https://neo4j.com/docs/cypher-manual/current/clauses/limit/)也没有承诺会选中哪几行。即便明确规定按起点和终点编号排序，排在末尾的起点仍可能拿不到名额。

[配套关系图](https://github.com/datawhalechina/all-in-rag/blob/583a61b09869bc3afc4552289171f6ec188f2c76/docs/chapter9/images/9_1_1.svg)里也能看到方向不对称的例子。只数关系名完整写成 `SIMILAR` 的 998 条箭头，其中 492 对能互相走回去，另有 14 条只有一个方向。算一遍，$492 \times 2 + 14 = 998$。还有两条只显示 `SIMI…`，没有计入。图里没画回程，不足以证明数据库中一定缺了这条记录。要查清原因，还得分别看建图时送去写入的行和导出这张图时选中的行。

回到这道题，如果只能看一个验收数字，光报“写入四条”能发现问题吗？试着把每个起点留下的条数也列出来。按起点排得到 2、2、0，轮流分配得到 2、1、1。再检查每条的反向记录，才知道哪些推荐能够往返。

## 用 Python 和 SQL 各接一次 {#path-check}

下载 [Lab202 实验包](/labs/graph-paths/graph-paths.zip)，解压后进入能看到 `labs` 文件夹的目录。第一条看同名误接，第二条增加步数，第三条加上关系限制。第四条试着撤下 03。最后两条分别检查留存结果和独立测试。

~~~sh
python -B -X utf8 labs/202-graph-paths/graph_paths.py
python -B -X utf8 labs/202-graph-paths/graph_paths.py --join id --hops 3
python -B -X utf8 labs/202-graph-paths/graph_paths.py --join id --hops 3 --require
python -B -X utf8 labs/202-graph-paths/graph_paths.py --require --missing
python -B -X utf8 labs/202-graph-paths/graph_paths.py --check
python -B -X utf8 -m unittest discover -s labs/202-graph-paths
~~~

先打开 `cards.json`。记录 01 最后一项是 P7，记录 04 第二项是 V4。到 `graph_paths.py` 里看 `follow`，每次拿当前节点和下一条记录的起点比较。查名称时先把编号换成显示名，查编号时直接比较。走到地点就停。只有第一名及其并列项进入最后的判断。

再看 `test_graph_paths.py` 的 `via_sql`。在 [SQLite 的连接条件](https://www.sqlite.org/lang_select.html)里，把上条的终点与下条的起点分别记作 n 和 m。比较 `n.name=m.name` 会留下两种课程，比较 `n.id=m.id` 才能排除串课。两个程序独立构造路径，核对 16 种设置下的记录号、分数和送审结果。

<details>
<summary>两份程序得出一样的教室，还需要看哪几项？</summary>

检查 01 后面接的编号、末步的关系、排名和实际送审的记录。用名字接错又在最后把它筛掉，可能与一开始就接对得出同一个答案。接到真实资料库，还要给每条边保留对应的原文、版本和适用时间。可以接着看[怎样把回答中的一句话对回原件](/zh-cn/course/15-applications/retrieval-grounded-answers)。

</details>

要同[一份真实的图检索实现](https://github.com/datawhalechina/all-in-rag/blob/583a61b09869bc3afc4552289171f6ec188f2c76/code/C9/rag_modules/graph_rag_retrieval.py#L294-L319)对读，找出指定关系在哪一行参与打分、最多取多少条路径。那段实现还考虑路径长度和沿途节点的连接数。本例只数终点入边，便于当场手算。比较效果时要固定题目和送审限额，分别检查[材料有没有找到、有没有送到、能不能支持回答](/zh-cn/course/15-applications/retrieval-answer-evaluation)。
