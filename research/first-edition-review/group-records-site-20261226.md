# 两次练习和七行资源记录的网页复核

2026-12-26。固定到 `7a8241c3e` 的本地分包。对照 `cdc3e1c65`，逐路径打开 556 个中文页面并比较 main 元素，只有[第 204 课](../../docs/zh-cn/course/02-computer-python/functions-and-dictionaries.md#group-attempts)和[第 1706 课](../../docs/zh-cn/course/17-independent-research/linking-results-runs-and-resources.md#allocation-keys)有变化。每页新增两段代码。浏览器里逐段读回文本，与从 Markdown 提取并在[课文重放](group-records-20261226.md)中使用的代码核对。去除末尾空白后各出现一次。没有访问系统剪贴板。

## 从练习名到报告文件

- 用实际索引查 556 个目录标题，对应页面都在首位，锚点在该页存在。另复查 758 个历史查询，92 个指定落点的排名没变，沿用的 23 条附加查询也逐项对照命中数和前排结果。5 条历史查询增加了结果，仅指向本次新增的两个小节，前 16 名不变。英文单字母前缀和常用字都可能带来低排位匹配，未将命中本身当作结果相关性的人工判断。
- “为什么只剩一次成绩”唯一命中第二编练习。“表里有五行”“换个顺序，为什么有时能算完”和 `check_groups.py` 均唯一命中第十七编对应小节。浏览器实点首两种检索，从第二编点链接进入第十七编，再点文内链接返回。
- 在 320 像素深色和 1440 像素浅色视口下，分别使用 17 与 22 像素字号，展开两个问题。四次导航的标题落点高度在 132–134 像素。窄屏四段代码可在代码区内分别横移 133、137、221、114 像素，均到达末端。宽屏四段代码均无须横移。所查段落和页面没有横向溢出。

初版在手机上能看全内容，但第 1706 课解答中的行内替换表达式太长，默认字号把 short 拆开，最大字号还会从 resource_summary 中间断开。只检查溢出量发现不了这个问题。截图与摘要保存在本机预演目录，[结合检查结果](group-records-site-20261226.json)保留输入版本和测量。

## 传输范围

本次 720 项 Node 测试及 19 项发布测试通过，工作流用 actionlint 1.7.12 复查。对照总表逐个核对 198 份现用 ZIP。实取 169 份站内包，另有 29 份附件。以回环 HTTP 传输网页归档和全部附件，共 30 次响应、1,037,889,178 字节。还原后重新读取 6,258 个文件，合计 803,712,211 字节，与打包范围逐项一致。构建仍有大于 500,000 字节的 JS 文件，两版各 16 个。以上结果只适用于此处的版本。

## 复核方式

按[前次实体构建说明](evidence-slots-site-20261215.md#怎样复核)使用本次固定提交，先生成分包，准备与回读程序各运行一次。将 `$old` 设为 cdc3e1c65 的分包目录，`$work` 设为本轮目录，`$review` 为 research/first-edition-review。令 `$cli` 指向 Playwright CLI 的 playwright-cli.js，`$log` 指向 `node --test --test-concurrency=3 tests/*.test.mjs` 的原日志。

```powershell
node "$review/compare-rehearsal-search.mjs" $old $work "$old/rehearsal-search.json" '为什么只剩一次成绩' '表里有五行' '换个顺序，为什么有时能算完' 'check_groups.py'
node "$review/catalog-title-check-20261215.mjs" $work
python -B -X utf8 "$review/group-records-site-20261226.py" browser $work $cli
python -B -X utf8 "$review/group-records-site-20261226.py" verify $old $work $log
```

[程序](group-records-site-20261226.py)与[浏览器步骤](group-records-site-20261226.js)使用本地回环地址和独立会话。未改 GitHub 可见性、发布资产或部署站点。
