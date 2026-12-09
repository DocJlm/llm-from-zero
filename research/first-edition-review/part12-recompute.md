# 多列两个名字，合并后为什么还是 35,792 字节

2026-12-10。[第 1202 节](../../docs/zh-cn/course/12-training-systems/training-memory-lifecycle.md#一个实际的重叠账)先在第 1 步前向与损失结束时做预测，再到[第 1206 节](../../docs/zh-cn/course/12-training-systems/activation-recompute.md#storage-overlap)查出两个槽的去向。两节均可只下载[第十二编实验包](../../docs/public/labs/training-systems/training-systems.zip)，用 Python 标准库读记录。

## 从槽重建存储组

[复核脚本](./part12-recompute-data.py)把两节所引 JSON 与 `51bbc9252` 和[读者包成员清单](./part12-bundle.json)逐项核对。先从原始槽和命名对象按同一路、同一点的设备、底层存储地址和容量重新分组，再与报告中的组、别名和合计核对。空存储保留槽号，不按地址合并。Lab66 的 11 个时点另与网页控件的输入对照。[输出及四次标准库调用记录](./part12-recompute-data.json)包含以下结果，单位均为字节。

|记录|明确持有|可达槽去重|两边共有|仅槽可见|仅命名可见|并集|
|---|---:|---:|---:|---:|---:|---:|
|Lab66 第一次前向与损失结束|16,200|33,096|13,504|19,592|2,696|35,792|
|Lab68 普通路径 F|17,224|33,096|14,528|18,568|2,696|35,792|
|Lab68 重算路径 F|17,224|2,856|1,728|1,128|15,496|18,352|

- 两个实验的普通前向记录中，63 个外层槽逐号比较形状、类型、设备、步幅、偏移、逻辑字节与存储容量均一致。重复组分别是槽 12 和 14、37 和 39、59 和 60。重复计入的 512、512、448 合计 1,472，恰好把逐槽载荷 34,568 还原到去重后的 33,096。
- Lab66 的 35 个命名对象对齐 Lab68 普通路径后还差入口和出口。Lab68 槽 3 和 53 各对应其中一个。增加的 1,024 同时出现在明确持有和两边共有两列。两份普通前向的并集一致。只比较两次报告的内部关系，不用不同进程的地址推断跨运行对象身份。
- Lab68 普通路径有 16 个非空组与 Block 参数重叠，共 12,800。重算路径中外层看不到这 16 组，但参数依旧在命名清单上。反向练习计算仅命名可见的部分，15,496 减去 2,696 也得到 12,800。
- 30,240 是两路外层保存可达容量之差。加上命名清单后并集相差 17,440。两项均未覆盖整个进程或反向重建期间的临时峰值，无法换算成设备节省量或耗时。

## 原张量证据只读复核

[历史接收记录](../reading/training-systems-recompute-root-results.md)中的“逐位”需要区分两次检查的范围。原 [Lab68 入口](../../labs/68-activation-recompute/run_lab.py)先检查类型、形状、设备，使用元素相等和容差判定。仅靠原报告中的精确相等计数，无法判定正负零的符号位。[补充检查](./part12-recompute-tensors.py)用正零和负零作对照，得到数值相等、字节不同。

原运行保持 Python 3.12 和 PyTorch 2.8.0+cpu 的冻结条件。本次复核使用 Python 3.13.7 与 PyTorch 2.9.1+cpu。先核[封存清单](../../labs/68-activation-recompute/results-freeze.json)与固定提交、执行来源及原始 PT 文件的 SHA-256，按已核验的内存字节以 [weights_only 模式映射至 CPU](https://docs.pytorch.org/docs/2.9/generated/torch.load.html)。先比较形状、类型、设备及[逐元素数值](https://docs.pytorch.org/docs/2.9/generated/torch.equal.html)，再将逻辑元素按连续顺序展平，[按字节查看](https://docs.pytorch.org/docs/2.9/generated/torch.Tensor.view.html)并比较。脚本限定本项目三个文件，不接收任意路径。

[复核结果](./part12-recompute-tensors.json)显示两路恢复的初态分别与初始文件中 32 个张量一致。下表按每一侧的逻辑元素统计。同一缓冲可能出现在多个字段中，合计不能当成去重存储。

|比较范围|张量数|元素数|逐元素内容字节|结果|
|---|---:|---:|---:|---|
|输出与损失|2|57|456|相同|
|全部参数梯度|29|1,936|15,488|相同|
|一步后的模型、优化器和缓冲|118|5,965|46,708|相同|

原始运行文件、训练脚本和实验包未改。没有比较两份 PT 容器文件是否字节相同，没有额外运行模型、反传、更新、推断训练质量或测 GPU 峰值。

## 普通构建和读者路径

[测试](./part12-recompute-test.json)和[构建](./part12-recompute-build.json)对应 `85061e334`，603 项通过，无失败或跳过。仍有压缩后超过 500 kB 的大分块警告。上次本地分包预演早于本次改动，本批没有重新预演或部署。

[浏览器记录](./part12-recompute.json)包含 320 像素深色、360 像素浅色、1280 像素浅色三个独立 Chromium 会话。各自切换 11 个观察时点，检查分类、步数、并集与初始及返回状态。从 1202 跳至 1206，展开题目，核表中八个数、代码和固定来源地址，切换 16 至 22 像素字号，沿页内链接到复算段落，再返回 1202。逐张查看六张局部截图，例如[窄屏观察器](../../output/playwright/part12-recompute/union-320.png)、[窄屏大字号解答](../../output/playwright/part12-recompute/answer-320.png)与[桌面解答](../../output/playwright/part12-recompute/answer-1280.png)。320 像素、22 像素字号时表格可向右滚动 29 像素，整页宽度仍是 320 像素。未测真机、读屏软件或公网。

三次实际下载均得到同一份 2,690,014 字节的 ZIP，SHA-256 为 `152991e4508d20eca9f94f68d8aedb69370bbf76f8dfc08488869127ac9da254`。逐一校验 175 个成员，在解压目录执行两章的三段标准库示例和集合差反向练习。每次均与本地包输出一致。两章先前的框架代码不在此次执行范围内。

[汇总](./part12-recompute-render.json)核了 509 个目录页、12,067 处正文区中文内链、2,018 条来源、20,017 个公式标记和 9,136 个搜索落点。来源面板的数量不包含本次正文内新增的报告链接。148 个 ZIP 和其中 689 处相对文件引用通过原有下载检查。[索引检查](./part12-recompute-index.json)逐组对照 175 个响应与磁盘文件和摘要，431 条查询按需加载与完整索引的结果一致。新加的三个查询均将指定段落排在首位。

## 核验副本复跑

从根目录使用已锁定的依赖。构建输入须已提交。复跑会刷新检查记录，张量脚本由只读复核环境执行。

~~~powershell
$qa = 'research/first-edition-review'
python -B -X utf8 "$qa/part12-recompute-data.py"
.venv-dense/Scripts/python.exe -B -X utf8 "$qa/part12-recompute-tensors.py"
python -B -X utf8 "$qa/search-status-build.py" test part12-recompute
python -B -X utf8 "$qa/search-status-build.py" build part12-recompute
node research/proof-pages-v1/check-search-index.mjs
python -B -X utf8 research/proof-pages-v1/check-production-math.py
node node_modules/vite/bin/vite.js preview --config preview.config.mjs --host 127.0.0.1 --port 4267 --strictPort
~~~

保持预览，在另一个终端的仓库根目录把 `$cli` 设为本地 Playwright CLI 的 JavaScript 入口路径，依次执行下列命令。完成后关闭预览。

~~~powershell
python -B -X utf8 research/reader-archive-audit-v1/check-production.py docs/.vitepress/dist
node --max-old-space-size=6144 research/first-edition-review/split-ties-index.mjs part12-recompute
python -B -X utf8 research/first-edition-review/part12-recompute.py $cli
python -B -X utf8 research/first-edition-review/part12-recompute-render.py
~~~
