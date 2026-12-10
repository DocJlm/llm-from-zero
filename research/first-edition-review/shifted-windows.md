# 第五编的可逆分词与窗口计分

[第 502 节](../../docs/zh-cn/course/05-text-language/tokenizers-and-bpe.md#roundtrip-bytes)新增固定作业分词器与原 Lab20 的十二组对照。实际分别加载两份固定 SHA-256 的配置，核同一输入的 token ID、保留特殊符号与跳过特殊符号的解码文本。组合重音与单码点预组字符在 Lab20 保留不同字节，在对照词表合并到编号 49306。单个 U+0001 解码为一个空格加未知标记，跳过特殊符号只剩空格。离线默认读取随包记录，单独指定原件时才重新运行外部分词器。[核两份原件](roundtrip-sources.py)

[第 504 节](../../docs/zh-cn/course/05-text-language/next-token-objective.md#shifted-windows)接入三篇原创文档的 16 个编号。15 对右移输入标签里有 2 个跨文档目标被忽略。每块四个新位置，只取满块计 10 个目标，保留尾块计 13 个。保留尾块并额外带回两个输入，缺少同篇前文的目标从 9 个降到 3 个。来自[上游 128 宽满块检查](../reading/bpe-artifacts-20261210.md)的反例在正文另作真实文件算术说明。

第五编原下载入口现提供 50,598 字节、23 个成员的包。独立解压后，Lab20、21、23 的 20、22、23 项原自检通过，另运行了第五编正文的独立 Python 片段、170 组窗口算术与四个窗口命令。Lab20 包内命令在无第三方包模式下执行，再用安装了 tokenizers 的独立解释器读本地两份原件，另查错文件的摘要拒绝。[解压与实际输出](shifted-windows-pack.json)

普通生产输入 `6d3aaeadf`，618 项站点测试通过。497 条查询的全量和按需结果一致，三条新增查询均把指定小节排在首位。全书 512 页目录中有 20,210 处公式，9,191 个搜索目标均能唯一定位，152 个现用 ZIP 从本地 HTTP 取回并核内容。[生产检查](shifted-windows-render.json)

在宽 320 暗色、390 与 1280 亮色视口从搜索进入两节课，展开解答，核未知符号的实际表格渲染并下载 ZIP，再从新节抵达第 506 节。三档字号下文档宽度与视口一致。390 宽实选 50 种参数组合，四种条件下各逐键走过 15 个位置；另外两个视口各查 8 个组合。逐项对照数字、可见位置、掩码状态及右邻标记。图中位于位置 12 的编号为 173，默认只可见自己，预测位置 13 的 166。已查看[窄屏暗色](../../output/playwright/fifth-windows/shifted-windows-320.png)、[窄屏亮色](../../output/playwright/fifth-windows/shifted-windows-390.png)和[桌面亮色](../../output/playwright/fifth-windows/shifted-windows-1280.png)原截图。[浏览器记录](shifted-windows-browser.json)
