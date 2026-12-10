# 从本地发布分包进入采样练习

普通版使用 `0463e7713`，本地分包使用 `65e32331d`；构建涉及的六项 Git 输入一致。将生成页面与独立下载附件分别按路径、字节数和 SHA-256 验证。没有上传附件或启用公网服务。[构建回执](word-diversity-stage.json) · [文件核查](word-diversity-files.json)

| 读者会遇到什么 | 实际核查 |
| --- | --- |
| 首页全文搜索 | 本地 HTTP 读取 177 个搜索分组。匹配 9,160 个目标、197,989 个词项、3,804,924 条词频。4,104 个内部编号变化，按目标地址对齐后 465 条查询的前 16 项次序均与普通版相同。 |
| 搜索到“用词有多少变化” | 在 320、390、1280 像素模拟视口进入第 505 节。回车展开、空格收起、刷新恢复锚点，逐项对照三条回答的词对和分母；三个视口的 16、19、22 像素字号测量结果均与普通版相同。 |
| 电子书和下载包 | 6,009 个站点文件占 717,054,753 字节。119 个 ZIP 留在站内，另 29 个附件合计 738,664,716 字节。核对全部 148 个现用下载包的目标与摘要，并比较 515 个 HTML 中的下载位置。 |
| 公式和跨页交互 | 509 个目录页面上共 20,029 处公式与普通版逐页相符。另用三种模拟视口跑跨页导航、进入实验、读取结果并下载第三编包。 |

普通构建仍有大分块提示。占用量按本地文件计，既不是网络加载时间，也不是公网下载实测。本次只验这个发布候选的输入与产物。[搜索分组](word-diversity-pages.json) · [采样页浏览器记录](word-diversity-exercise.json) · [跨页检查](word-diversity-ui.json) · [汇总和证据摘要](word-diversity-summary.json)

复查时，在对应 Git 输入上先执行 `word-diversity-stage.py` 生成本地目录，将 `$work` 设为它打印的绝对路径；以 `$work/pages` 为 Vite 预览目录、绑定 `127.0.0.1:4268`。再用 `search-parts-pages.mjs $work word-diversity` 检查 HTTP 搜索，运行 `word-diversity-stage.py $cli $work checks` 与 `word-diversity-stage.py - $work summary`。其中 `$cli` 为本机 Playwright CLI 的 JS 入口。[核验程序](word-diversity-stage.py)
