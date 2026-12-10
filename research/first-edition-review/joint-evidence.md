# 三条原文都能定位，为什么会得到三个时长

[第 1509 节新增的练习](../../docs/zh-cn/course/15-applications/retrieval-grounded-answers.md#join-evidence)给出三条自编记录。问题限定第一次建索引。读者可以先遮住时间选出一对记录，再揭开时间算差。

| 取哪两条 | 怎么算 | 结果 | 能否回答第一次用了多久 |
|---|---|---:|---|
| E01 和 E02 | 换到 UTC 再相减 | 13 分钟 | 结束行来自重试，尝试号不同 |
| E01 和 E03 | 去掉偏移，只减当地日期和时刻 | 68 分钟 | 两地偏移差了一小时 |
| E01 和 E03 | 3 月 15 日 16:06 UTC 减去同日 15:58 UTC | 8 分钟 | 两行同属 L17 的第一次尝试，题设限定时钟已校准 |

重试只给了结束时刻，三条记录无法推出它的用时。多条材料放在一起时，除逐字定位，还要检查它们是否指向同一次操作、换算时采用什么单位、问题中有没有尚未回答的部分。数字偏移含义见 [RFC 3339 第 4.2 节](https://www.rfc-editor.org/rfc/rfc3339.html#section-4.2)。练习用精确到分钟的固定输入，没有做完整的 RFC 格式校验。另见[九版时区例的历史日期复算](../reading/easy-vibe-data-systems-20261210.md)。

## 读者脚本与实验程序分别做了什么

[复核脚本](joint-evidence-data.py)比对正文表格、问题与[读者脚本](../../docs/zh-cn/course/15-applications/retrieval-grounded-answers.md#join-replay)中的常量。先把代码原样写到临时目录，执行并逐行对照展示的输出，再在临时副本追加 11 组调用。覆盖原配对、换尝试、换任务、两个开始、反向传参、任一端缺偏移、负时长、零时长、同一时刻换偏移和结束推迟一天。[Python 3.12.4](joint-evidence-data-3.12.4.json) 和 [3.13.7](joint-evidence-data-3.13.7.json) 两份结果除版本号外一致。两种错误时长由核验程序另外计算，正文脚本遇到错配或缺偏移会拒算。

- [Lab91 七组原测试](joint-evidence-tests-lab91.json)重新执行通过。对照[原实验包清单](part15-retrieval-bundle.json)，逐一核对 [ZIP](../../docs/public/labs/application-retrieval/application-retrieval.zip) 中 1,236 个成员、测试所用的三个本地源码文件和整包散列。
- 另把本节的[三行教学数据](joint-evidence-input.json)交给 [Lab91](../../labs/91-grounded-answers/answers.py) 的字段分段、原文定位和聊天模板编码方法。[定位记录](joint-evidence-locate.json)中每行只命中一次，在该 JSON 字段解码后的文本中占码点区间 `[0,31)`、UTF-8 字节区间 `[0,35)`。把 E02 的文字放到 E03 里找会被拒绝。定位成功时支持关系仍为 `not_reviewed`。
- 离线核过 Qwen3-0.6B 固定版本的四个现有配置与分词文件。模板直接分词和先渲染再分词所得编号相同，输入共 569 个 token。新例未改冻结语料、调用 `prepare` 或 `check` 签发或核验新包，也没有生成模型回答、打分或加入原实验矩阵。此前 1503–1514 的独立审阅不覆盖新增练习。

## 普通构建与预览

[测试](joint-evidence-test.json)和[构建](joint-evidence-build.json)输入为 `f219a5bf4`。618 项通过，无失败或跳过。普通构建仍提示存在压缩后大于 500 kB 的分块。[汇总核验](joint-evidence-render.py)与[回执](joint-evidence-render.json)保留 32 项输入散列。

- 509 个目录页，正文内 12,097 处本地中文链接，含 9,358 处页内或跨页片段。目录的 2,018 条来源记录都有渲染入口，未逐条复访外部来源。428 页的 20,030 个静态公式按页核数量和散列。148 个 ZIP 及包中文档的 689 处相对引用检查通过，未展开嵌套包逐一执行。
- [搜索检查](joint-evidence-index.json)计 454 条查询，9,152 个目标。新增的“两条引文都找到了”“换一条结束记录”和 `check_interval.py` 都将对应标题排在首位。
- [浏览器记录](joint-evidence.json)覆盖 [320 深色](../../output/playwright/joint-evidence/records-320.png)、[390 浅色](../../output/playwright/joint-evidence/records-390.png) 和 [1280 浅色](../../output/playwright/joint-evidence/records-1280.png)。逐张看过表格截图，窄屏日期换行，编号和偏移仍可读。三种宽度都核两个标题定位、表格三行、代码、输出、复制按钮和下载文件。复制仅截取传给剪贴板的文本，忽略末尾空白，未写系统剪贴板。
- 正文字号通过样式变量从 16 调到 22 像素。21 组的整页均无横向溢出，表格、输出无需横滑。脚本框在两档窄屏分别能向右滚到 190 和 120 像素。未重跑全站 428 页浏览器巡检、真机或公网测试。已关闭本地预览。分包发布预演 `3819ec292` 早于本批，不能替代更新后的发布验证。

## 复跑

在已安装站点依赖、四个固定分词相关文件和 Lab91 对应依赖的项目根目录执行。下面的 `$labPython` 指向这次实际使用的既有环境，版本见定位记录。七组原测试要求使用未占用的报告名，因此把新报告留在本地，与存档分开。汇总脚本读取存档的七组结果，其余同名检查会更新。在核验副本运行，保持站点输入无未提交改动。

```powershell
$review = 'research/first-edition-review'
$labPython = '.venv-dense/Scripts/python.exe'
$env:HF_HUB_OFFLINE = '1'
$env:TRANSFORMERS_OFFLINE = '1'
$env:PYTHONUTF8 = '1'
& $labPython -B -X utf8 labs/91-grounded-answers/prepare_tokenizer.py
$report = ".references/joint-evidence/lab91-$([guid]::NewGuid()).json"
& $labPython -B -X utf8 labs/91-grounded-answers/test_answers.py --report $report
& $labPython -B -X utf8 "$review/joint-evidence-data.py" --locate
py -3.12-32 -B -X utf8 "$review/joint-evidence-data.py"
py -3.13 -B -X utf8 "$review/joint-evidence-data.py"
python -B -X utf8 "$review/search-status-build.py" test joint-evidence
python -B -X utf8 "$review/search-status-build.py" build joint-evidence
node node_modules/vite/bin/vite.js preview --config preview.config.mjs --host 127.0.0.1 --port 4267 --strictPort
```

在预览就绪后另开终端，令 `$cli` 指向 Playwright CLI 的 JavaScript 入口，执行以下检查后关闭预览。汇总脚本对照本次两个具体 Python 版本的输出，正文复算本身只需一个环境。

```powershell
python -B -X utf8 research/proof-pages-v1/check-production-math.py
python -B -X utf8 research/reader-archive-audit-v1/check-production.py docs/.vitepress/dist
node research/proof-pages-v1/check-search-index.mjs
node --max-old-space-size=6144 research/first-edition-review/split-ties-index.mjs joint-evidence
python -B -X utf8 research/first-edition-review/joint-evidence.py $cli
python -B -X utf8 research/first-edition-review/joint-evidence-render.py
```
