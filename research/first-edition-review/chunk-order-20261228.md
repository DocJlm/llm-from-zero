# 两次命中数不同，怎样查到哪一张卡

2026-12-28，私有作者 `7cd9bb100` 对照[两份分块结果和程序](../reading/rag-chunk-order-20261228.md)，`a86841ee7f820f976c51dfed8dc48578202b291c` 改写[第 1505 课](../../docs/zh-cn/course/15-applications/traceable-index.md#chunk-comparison)和[第 1510 课](../../docs/zh-cn/course/15-applications/retrieval-answer-evaluation.md#paired-hits)。前者用来源位置区分重叠的证据和不同实验的记录，后者把命中总数、逐题分布和建库顺序分开。原表依然缺逐题榜单，未判定上游实验差异的真实成因。

## 对照程序和分母

- [检查八个输入](../reading/rag-chunk-order-20261228.py)时，两个 CSV 位于同一固定版本的补充快照。仅用第一处快照会报缺文件，程序现接受同一版本的多处目录，每一项均按版本清单核验。复核 28 格原始数据和展示精度，四种 k 的共同命中范围和分歧范围见[结果](../manifests/rag-chunk-order-20261228.json)。
- 在上述作者提交调用 [Datawhale 路径核查](../reading/datawhale-scope-20261227.py)的 `B.sources`、`B.logs`、`counted`，指定 `B.PIN` 为本次提交，只重算现有记录。1,400 份日志里，这两个文件各命中一次。固定清单 15,434 条路径，全文记录 3,959 条、重复 2,058 条、非教程 1,508 条、另有 1 条辅助来源、仅部分记录 15 条、无直接行 7,893 条。新增两条都是逐行检查的实验表。计数不代表有这么多篇课，也没有改变 PDF 缺图、图像遮挡和外链未取得的范围。
- [固定小向量试验](chunk-order-20261228.py)另起进程，各组跑两遍。用同名默认集合依次写甲乙两批，第二轮有四条记录且旧卡在首位。用不同集合名的第二轮与单独跑乙的结果一致。用实际客户端和检索调用，未调用外部模型。临时解释器、包和下载的三个 wheel 已撤去，未更改现用项目环境。

## 拖动与切换

[网页检查程序](chunk-order-20261228-site.py)以两份修改过的源稿搭建临时 VitePress 站。首次从前 1 条换到前 3 条时，新值 76 被输入框旧上限 69 截住。表格已经显示 76，控件还停在 69。滑块随档位重建后，按[浏览器步骤](chunk-order-20261228-site.js)在 320、390、768、1280 像素四档重跑，分别检查图格数、四项计数、滑块与读数。触摸和键盘共核 48 组，另查上下限按钮、展开题和双向锚点。四档均未出现页面横向溢出或控件内截字。[回执](chunk-order-20261228-site.json)保留文件和截图摘要。临时站及截图已释放。

执行 `node --test tests/paired-page-hits.test.mjs tests/evidence-slots.test.mjs tests/precision-steps.test.mjs tests/rank-gain.test.mjs tests/recall-denominator.test.mjs`。按需检出初次缺少下载件。只临时取回 `docs/public/labs/application-retrieval/application-retrieval.zip` 和 `labs/92-rag-evaluation/results/reference-v1/report.json`，再运行 17 项全过。结束时校验两文件未改动，重新收起。

## Lab92 回放

[复算程序](chunk-order-20261228-replay.py)从指定提交取 85 份必要文件至空目录，输入清单 13 份、来源 68 份，其余为冻结说明、对照、评分程序和测试。第一次用 `results/my-run`，所有顶层字段中只有 `artifacts` 不同，因为产物表存放了路径。随后把空目录里的目标改成 `results/reference-v1`，再次通过八项测试。整份报告 846,418 字节与库中保存的原件逐字节相同，SHA-256 为 `ae311530585f115d21b7e1fb180a6b369574ffebf6b7049f415e2482ea53fb39`。14 个产物的存在、长度和摘要均相符。评分器处理 13 道题、20 份回答、24 组对照和 24 项无效输入检查。只复用既有评阅，未新增人工判分，也没重新生成回答。

## 整书检索

`node --max-old-space-size=4096 research/first-edition-review/paired-index-20261228.mjs` 按目录顺序读入工作树 560 页，逐件与作者提交的 Git 文件标识比对。渲染后有 9,751 个可检索小节，212,656 个词项。拆为 192 块，逐块核内容、文件名和完整性值，再用站点分块加载器检索。[记录](paired-index-20261228.json)包含八个新增查询及各自目标。

560 个标题的首项均回到原页，92 个指定查询和 64 个旧例的目标保留首位。另查 97 个以往小节的第一项，没有变化。758 个常规查询的空结果仍是原三项。八个新增检索覆盖这两课和三篇家族增补，第一项均指向各自小节。几组可能重叠，不能把数目相加当不同查询总数。索引在内存中生成，未部署。网页交互检查只包含两课，尚待新版独立读者站复核。
