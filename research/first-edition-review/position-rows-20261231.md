# 表里有几行，这批查了几行，哪一行真的变了

2026-12-31。教程与交互固定在作者 `8f67a59d2`。从[十一组重复映射](../reading/notebook-pairs-20261231.md)里选出一次容易误读的对照。通过加载器拿到相同形状的结果，无法确定这一步计了哪些目标，也看不出位置表的总行数。

- [第 504 课](../../docs/zh-cn/course/05-text-language/next-token-objective.md#window-holes)把位置编号缩到 0 至 9，逐条看第二个窗口漏掉的是位置 5 还是 9。再拿走末项，区分因右邻缺失而丢一条样本，以及因装不满一批而没有输出。
- [第 606 课](../../docs/zh-cn/course/06-transformer/decoder-block.md#unused-position-rows)从 Lab28 原有的两行输入出发，可以切换位置表大小、输入长度、观察行和权重衰减。它重放[一组固定的 CPU 数据](../../docs/.vitepress/theme/data/position-rows.json)，浏览器不训练模型。

## 控制表长以外的变化

[单步程序](position-rows-20261231.py)保留 [Lab28](../../labs/28-transformer-block/decoder.py) 的初始化和模型实现。使用 Python 3.13.7、PyTorch 2.9.1+cpu，单线程，双精度，种子 20260920。Lab28 原先指定的环境仍见其目录。此处没有在两个 PyTorch 版本上分别跑同一实验。

少初始化几行会影响后续随机数的使用。因此先建大表，把编号 6 行的首个分量写成 8，再把前四行以及所有同名的其他参数复制到小模型。两个模型分别有 1,936、1,904 个参数。对两条样本都取长度 1 至 4 的前缀，逐项比过两版分数、损失、共同的梯度和两种条件下的表更新。相应张量逐元素相等。再加第五个输入，长表返回 `[2,5,7]`，短表在检查上下文长度时拒绝。

每种长度下只对位置表的副本做一次 AdamW 更新，使用实际任务梯度。两种衰减系数分别为 0 和 0.25，学习率 0.125，均从空状态出发。还把整个参数的梯度保留为 `None` 单独跑一步，该参数保持不动，优化器未为它建立矩状态。

| 输入长度 | 行号 | 第一个数 | 该数的损失梯度 | 不衰减时更新后 | 衰减时更新后 |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 3 | 3 | −0.082926 | 0 | −0.082926 | −0.080335 |
| 4 | 3 | −0.082926 | −0.059182 | 0.042074 | 0.044665 |
| 4 | 6 | 8 | 0 | 8 | 7.75 |

表中最多保留六位小数。程序用未舍入值比较。这个对照仅适用于本例的稠密梯度与新建优化器。已有动量时，当前梯度为零也不能保证梯度分支不动。参数分组另对照 [nanoGPT](https://github.com/karpathy/nanoGPT/blob/3adf61e154c3fe3fca428ad6bc3818b27a3b8291/model.py#L238-L258)。PyTorch 对照 [AdamW 初始化](https://github.com/pytorch/pytorch/blob/v2.9.1/torch/optim/adamw.py#L34-L55)、[筛选梯度](https://github.com/pytorch/pytorch/blob/v2.9.1/torch/optim/adam.py#L134-L154)和[解耦衰减](https://github.com/pytorch/pytorch/blob/v2.9.1/torch/optim/adam.py#L375-L393)。没有执行外部仓库的训练程序。

## 旧结果怎样接到改稿上

[核对程序](position-rows-20261231-check.py)先比新版文件和两页预览用过的 16 份输入，再在内存中去掉两段新练习和一处组件导入。两页其余内容的完整字节摘要与此前第五、六编逐课检查的记录相同。旧记录仍指向原版。第 504 课六段可执行 Python 的标准输出摘要和退出状态全部对回，包括故意令标签更短的异常。第 605、606 课的旧代码例、前向形状和丢弃路径也通过原条件。原 Lab28 的 24 项自检通过。[这轮新增测试](../../tests/position-rows.test.mjs)和两份关联的 Node 测试共 11 项通过。只读目录检查从 Git 取 201 个归档。

## 操作和查找

[两页预览](position-rows-20261231-site.py)沿用书站样式与公式渲染。第一轮发现窄屏大字号下，行号按钮文字偏小，八行会分成三排。改成按钮继承字号，窄屏每排四个，再跑[浏览器检查](position-rows-20261231-site.js)。宽度 320、390、768、1280 像素各查浅色 17 像素和深色 22 像素，八组均走了两页问答、往返、切换与重置。小屏使用触控，大屏使用键盘，再由页面脚本逐个切换状态比对数值。每组检查 (4 + 8) × 4 × 2 = 96 种组合，共 768 次。没有横向溢出。

复看[第二轮记录](position-rows-20261231-site.json)对应的八张局部截图。大字号时窄屏的局部截图顶部会叠入固定导航。在 320 × 760 和 390 × 760 另向上、向下滚动，实看四张完整视口截图并测试元素中心命中。两处上方选择区域都在纵向 339 至 421 像素，下方四个结果行在 278 至 481 像素。这个追加检查没有把页面高度误记成一屏能容纳的高度。截图和两次临时构建都已清理。

[检索程序](position-rows-20261231-search.mjs)按 560 页分别构造作者 `ca3a73f2f` 和本版的内存索引。按目录顺序从 9,905 增到 9,907 节。标题和 92 个指定目标通过，230 个旧查询目标都保持原排名，六个新查询均为首项。[758 条原查询的复核](position-rows-20261231-search.json)中有九条命中数量变化，首项全都保留。再用相同的分词和匹配规则单独对两页检查差集。搜“单”、字母 p、“模型”与重复一次的“模型 模型”多出第 606 课新小节。搜 token、“同样计 13 道题”、“每一道看到的前文”多出第 504 课新小节。搜 0 或“的”则两节都新增。没有旧小节退出这些查询的命中结果。

```powershell
python -I -B -X utf8 research/first-edition-review/position-rows-20261231-check.py --torch
python -B -X utf8 labs/28-transformer-block/check_examples.py
node --test tests/position-rows.test.mjs tests/decoder-calls.test.mjs tests/recall-denominator.test.mjs
python -B -X utf8 research/first-edition-review/position-rows-20261231-site.py $cli
node --max-old-space-size=3584 --expose-gc research/first-edition-review/position-rows-20261231-search.mjs
```

前两条需要实验 Python 环境。第四条的 `$cli` 是 Playwright CLI 入口。末条需保留冻结的作者提交。以上没有生成新的整站部署包，尚未在正式分包或公网验证这两课。
