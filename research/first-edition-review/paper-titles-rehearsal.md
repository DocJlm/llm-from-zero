# 在本地 Pages 分包里按论文编号查找

本次用 `d506f32e5` 生成本地 Pages 目录及独立附件。该版本和[普通构建](paper-titles.md)的 `9b12e1229` 逐项比较了六个 Git 输入，包括站点源文件、构建脚本、测试和依赖锁文件。运行日志保留了大分块警告。产物均在本机。[构建和目录摘要](paper-titles-stage.json)

| 项目 | 复核结果 |
| --- | --- |
| 分包估算 | 站点 6,009 个文件、717,038,695 字节，距项目采用的十进制 1 GB 上限还余 282,961,305 字节。 |
| 下载 | 119 个 ZIP 留在站内，29 个预留附件共 738,664,716 字节。148 个现用包逐个对照摘要；20 个历史包不计入这 148 个。 |
| 页面 | 检查全部 515 个 HTML 的下载目标。509 个目录页中的本地正文链接与片段吻合，普通版与分包版的 20,030 处公式片段逐页一致。 |
| 全文检索 | 按 HTTP 实际读取 177 个分组，比对 9,159 个搜索目标、197,972 个词项和 3,804,204 条词频。4,420 个内部编号变更。以目标地址对齐后，463 条查询的前 16 项次序一致。 |

[文件、公式与各下载位置](paper-titles-files.json) · [HTTP 分组与冻结查询](paper-titles-pages.json)

## 在浏览器里走一遍

320、390 和 1280 像素模拟视口分别用六种输入筛选论文目录。直接读出全部 131 行的主资料题名和地址，与目录清单逐条比对；键盘打开中文带读再返回，恢复全部条目。三种字号下的布局测量和普通版一致。[分包版目录检索与键盘操作](paper-titles-exercise.json)

另一组 320、360 和 1280 像素会话从搜索结果进入两处正文，经目录进入 Lab10 查看 70 种分法，下载第三编包并复核字节；同时对照预留附件在站内导航和刷新后的地址。独立附件保存在本地，公网下载、实体手机和原声公开分发分别验收。[跨页与下载操作](paper-titles-ui.json) · [汇总及各项文件摘要](paper-titles-summary.json) · [语音听核和分发范围](huihui-distribution.md)

## 复查方法

在同一份输入上完成普通构建后，运行下列命令。用脚本打印的 **绝对路径** 替换 `$work`，Vite 的预览根目录设在 `docs`。第二个终端沿用同一绝对路径。`$cli` 指向本机 Playwright CLI 的 JavaScript 入口。

```powershell
$review = 'research/first-edition-review'
python -B -X utf8 "$review/paper-titles-stage.py"
$work = (Resolve-Path 'tmp/pages-本次目录名').Path
node node_modules/vite/bin/vite.js preview --config preview.config.mjs --host 127.0.0.1 --port 4268 --strictPort --outDir "$work/pages"
```

```powershell
node --max-old-space-size=6144 "$review/search-parts-pages.mjs" $work paper-titles
python -B -X utf8 "$review/paper-titles-stage.py" $cli $work checks
python -B -X utf8 "$review/paper-titles-stage.py" - $work summary
```
