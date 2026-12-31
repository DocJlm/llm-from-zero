# 第 1112 课的准确率能对应几道题

2026-12-31。作者 `195eeacd4` 的[题数反查](../../docs/zh-cn/course/11-reinforcement/evaluating-reasoning-training.md#score-counts)从[两个版本的第 190 格](../reading/task-variants-20261231.md)出发。网页中的三行对照和故意少交一题都用本书的固定回答替身。读者可以[直接试算](../../docs/.vitepress/theme/components/ScoreCounts.vue)，不需要登录、下载模型或运行上游程序。

若报告保留百分数小数点后两位，先把 63.38% 记作整数 6,338。用 n 表示题数，k 表示答对数，x 表示目标整数。正数按半入法取整时，区间为 `(2x−1)n ≤ 20000k < (2x+1)n`。两端相差 2n。在这次限定的 1 到 1,319 题内，它不够容下两个相邻正确数。页面只试目标两侧的整数。[独立测试](../../tests/score-counts.test.mjs)对每个分母枚举从 0 到 n 的所有 k，逐项检验上述不等式，再与[来自另一种计算的九组数](../manifests/task-variants-20261231.json)对照。另查了 21/32 正好落在半点时应显示 65.63%。不据此恢复上游实验日志。

## 局部构建与全量搜索

- [两课构建](score-counts-20261231-site.py)配合[浏览器操作](score-counts-20261231-site.js)测 320、390、768 和 1280 宽，分别试浅色 17 像素和深色 22 像素。[八组结果](score-counts-20261231-site.json)中每组核三种预选题数、六种无效输入、只能解释一列的 71 题、九个共同分母及对应整数、重置和两个折叠答案。切换并还原原有算式练习，跳转到第 1106 课对应小节。两种窄屏用触控，另两种用键盘。最小控件高度 44 像素，横向溢出为零。
- 第一次在 320 宽、22 像素字号看到单独占一行的按钮，展开时组件高 1,031 像素。改为窄屏三列后重测，组件高 904 像素。两次检查都撤去临时站点与截图。页面记录保留末次的尺寸和图像摘要。
- 目录核验直接读取 Git 中 201 个现用包，合计 882,863,663 字节。四个 Node 测试文件共 12 项通过。[整书内存检索](score-counts-20261231-search.json)从 `3ae965f6d` 到 `195eeacd4` 比较 560 个页面，9,909 节增至 9,910 节。758 条查询里七条的命中数变化，首项都没变。另查 242 个既有目标，排名未变，237 个第一。[五条新查询](score-counts-20261231-queries.json)各自只命中新增小节。整站生产构建另验。

```powershell
node scripts/build-catalog.mjs --check-sparse
node --test tests/score-counts.test.mjs tests/equation-pairs.test.mjs tests/evaluation-steps.test.mjs tests/evaluation-units.test.mjs
python -B -X utf8 research/first-edition-review/score-counts-20261231-site.py $cli
node --max-old-space-size=3584 --expose-gc research/first-edition-review/lessons-search.mjs score-counts-20261231-queries
```

`$cli` 指向 Playwright CLI 的 JavaScript 入口。查旧版检索时要有作者历史和本次版本的页面。单独检查题数练习可只执行 `node --test tests/score-counts.test.mjs`。
