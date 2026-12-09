# 第 1306 节 · 每一步都能放下吗

2026-12-10。[章节练习](../../docs/zh-cn/course/13-inference-deployment/affine-quantization.md#partial-overflow)沿用 Lab77 标量例的五个有效码、零点 4 和尺度 1/4。本节另写一列输入，也设零点为 4、尺度为 1/4，未改变[原始矩阵实验](../../labs/77-affine-quantization/README.md)。读者先换顺序，再改位宽，最后可以[从下载包复算](../../docs/zh-cn/course/13-inference-deployment/affine-quantization.md#integer-replay)。

## 用三条算路核同一组乘积

[组件](../../docs/.vitepress/theme/components/IntegerAccumulator.vue)调用[整数计算](../../docs/.vitepress/theme/utils/integerAccumulator.mjs)，按位掩码保留低位后再移回有符号范围。正文 Python 用取余。[第三条路径](integer-accumulator-data.py)从两个半加器构成一位全加器，在每一位传递进位。发生有符号溢出时，饱和路径按原操作数的符号选择端点。另用 Python 任意长度整数与 [Node 的 BigInt 对照](../../tests/integer-accumulator.test.mjs)检查结果。控件中的位掩码只在本题给出的 8 到 11 位范围内验证过。

| 条件 | 首次精确和越界 | 精确整数和 | 回绕最终值 | 饱和最终值 |
|---|---|---:|---:|---:|
| 原来五对，正序 8 位 | 无 | 66 | 66 | 66 |
| 原来五对，倒序 8 位 | 第 2 步 | 66 | 66 | 50 |
| 原来五对，倒序 9 位 | 无 | 66 | 66 | 66 |
| 自身点积，正序 8 位 | 第 5 步 | 150 | −106 | 127 |
| 全取最大码，正序 10 位 | 第 5 步 | 605 | −419 | 511 |
| 全取最大码，正序 11 位 | 无 | 605 | 605 | 605 |

[逐步结果](integer-accumulator-data.json)保留 24 组轨迹及乘回尺度的分数。原来五对的整数乘积为 −44、−33、0、22、121。将每对视为整体，120 种顺序里，8 位有 20 种出现越界。这需要 22 和 121 都排在两个负数之前，0 可以放在任意位置。因此有 2 种正数顺序、2 种负数顺序、5 种零的位置，共 20 种。饱和结果在这 20 种顺序中均为 50，其余 100 种为 66。回绕则在全部顺序中都回到 66。界面高亮看的是当前精确部分和是否超出范围。已经饱和的路径以后还可能有误差，颜色随各栏与精确值的差异单独变化。

进一步允许两边的码在 0 至 15 任选。先枚举 256 种码对，去重得到 82 个整数乘积。每一步把所有已达整数与所有乘积两两相加，取新的可达集合，五步分别有 82、282、447、612、777 个不同的和。第五步最小 −220、最大 605，足以排除有符号 10 位。这里逐步穷举的是可达数值，没有逐条执行所有长度为五的码序列。

## 实际验收

- [第十三编压缩包](part13-bundle.json)共 38 个成员，逐一核对名称和字节摘要。解出 Lab77 相关文件与本地比较，再用标准库复跑。旧报告 Python 3.12.10，新报告 3.13.7。第一次整文件对照发现差异，逐字段查明仅 `created_utc` 和 `python` 不同。保留旧件及其摘要，其余字段包括代码与输入摘要、精确分数、显示小数和执行计数全部一致。
- [浏览器结果](integer-accumulator.json)来自同机三种模拟视口。320 暗色、360 亮色、1280 亮色各检查 24 种选择，每种核五步的顺序、乘积、三个读数、越界提示及还原后的结果，共核 360 行。用空格和回车测试切换，核对三个锚点、展开题与页面代码。另在倒序 8 位下逐档检查 16 到 22 px 正文字号，所查区域无横向溢出，按钮、选择框和标签高度至少 44 px。实际查看 [320 倒序](../../output/playwright/integer-accumulator/cancel-320.png)、[360 最大码](../../output/playwright/integer-accumulator/maximum-360.png)、[1280 倒序](../../output/playwright/integer-accumulator/cancel-1280.png)及相应三张对照图。
- 三个视口均实际下载 222,740 字节的包，执行固定 Lab77 脚本和正文原程序及 23 个变体。无新增模型运行或设备性能测试。此处的饱和与回绕均为教学定义，未验证特定处理器或量化内核采用何种规则。
- [构建](integer-accumulator-build.json)输入 `acb0637ed`，[618 项测试](integer-accumulator-test.json)通过，仍有大分块提示。[站点检查](integer-accumulator-render.json)含 509 个目录页、12,085 处中文正文区内链、2,018 条来源记录、9,144 个搜索目标、[444 条查询](integer-accumulator-index.json)和 148 个 ZIP。三个新增查询均排名第一。与上一版逐页比较 20,030 个静态公式外框摘要，并检查完整与首载模块中的公式标记。没有重跑上一批 428 页的浏览器巡检。未测真机或公网，未部署。

## 复跑方法

使用本批脚本、已安装的站点依赖和同版源文件，在根目录执行。测试与构建以执行时的 HEAD 记账，构建输入须已提交。核验命令会重写相应检查记录。

```powershell
python -B -X utf8 research/first-edition-review/integer-accumulator-data.py
python -B -X utf8 research/first-edition-review/search-status-build.py test integer-accumulator
python -B -X utf8 research/first-edition-review/search-status-build.py build integer-accumulator
node node_modules/vite/bin/vite.js preview --config preview.config.mjs --host 127.0.0.1 --port 4267 --strictPort
```

预览就绪后另开一个终端，在项目根目录运行以下命令。`$cli` 指向 Playwright CLI 的 JavaScript 入口。完成后关闭预览。

```powershell
python -B -X utf8 research/proof-pages-v1/check-production-math.py
python -B -X utf8 research/reader-archive-audit-v1/check-production.py docs/.vitepress/dist
node research/proof-pages-v1/check-search-index.mjs
node --max-old-space-size=6144 research/first-edition-review/split-ties-index.mjs integer-accumulator
python -B -X utf8 research/first-edition-review/integer-accumulator.py $cli
python -B -X utf8 research/first-edition-review/integer-accumulator-render.py
```

另见[八位逐位加法与 API 状态的阅读核对](../reading/easy-vibe-cpu-api-20261210.md)。
