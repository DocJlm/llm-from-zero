# 一个词元用多少，模型里装了多少

2026-12-14，网站输入 `b047282644be0aa5d0c1f7f54c9361f911a7e92a`。在[混元 A13B 第五节](../../docs/zh-cn/models/hunyuan-a13b.md#expert-adapters)加入 LoRA 参数例题，替换第一节旧的复核状态说明。新核对的是[指令配置、笔记本与保存数据](../reading/self-hunyuan-a13b-20261214.md)。旧技术报告、对照评测和源码的阅读范围沿用[既有记录](../reading/hunyuan-dense-a13b-code-v1.md)。

## 可复算的结果

[组件](../../docs/.vitepress/theme/components/ExpertAdapterLab.vue)用 8×8 个格子表示一层里的候选专家，另列共享分支。读者可选一个词元、两个不重合的词元或全模型，分别搭配秩 4、8、16。[计算函数](../../docs/.vitepress/theme/utils/expert-adapter.mjs)只统计所选范围内不同的新增参数，假设每层选足。两个词元共用注意力和共享专家，不能直接把一个词元的数翻倍。没有模拟路由概率、显存、反向梯度或速度。

[四项测试](../../tests/expert-adapter.test.mjs)从[独立复算清单](../manifests/self-hunyuan-a13b-20261214.json)取对照值。秩 8 的三种范围依次为 56,360,960、100,401,152、364,642,304。边界测试拒绝把共享分支再加进路由专家数。目录生成通过，549 篇正文与 7 个导航页。共 677 项测试通过，无跳过。

## 本地浏览器与搜索

- 依次按普通版、发布分包规则构建 1002、1507、1509、1510 和 ChatGLM、混元 A13B 两篇专题。每版另核 54 个关联 Markdown 目标存在。两次都提示部分分块超过 500 kB。两版中 cynefin 与 mermaid.core 两个 JavaScript 文件分别为 687,917 与 683,201 字节。预览只放在本地，没有生成可部署的完整站点。
- [浏览器操作](adapters-ui.js)从 1509 搜索本节，按[脚本提供的独立期望值](adapters-ui.py)核按钮、格数、计入的分支、注意力与前馈参数、总数和提示。320 像素暗色、1280 像素亮色都试 17、22 像素两档字号，每档 9 种状态，两版共 72 组。另核鼠标与键盘、练习展开与收起、收藏和进度恢复。重开后小节标题都在距顶部 85 像素。入口有 27 个公式，目标有 2 个。未见公式、页面或横向溢出错误。
- 查看了普通版四张截图。两版对应图片哈希逐一相同。参见[普通版操作](adapters-ui-normal.json)和[分包规则版操作](adapters-ui-pages.json)。
- [全书查询清单](adapters-search-cases.json)沿用旧查询，新增例题标题。每版搜索索引含 9,535 个标题、187 个分片，逐片校验来源。749 次查询共打开 186 个分片，83 个指定目标都在首位。预设的三个空结果保持为空。两版每项命中集合与前 16 项的顺序摘要一致。见[普通版搜索](adapters-scan-normal.json)和[分包规则版搜索](adapters-scan-pages.json)。
- [累计核对程序](adapters-expected.mjs)先验旧整站 graph-paths，再替换此次局部生成的六页，归一下载地址后核对原五页的正文摘要和公式。新增小节查锚点、参数数字和两个材料链接。[累计预期](adapters-expected.json)仍为 556 页、557 个网址、20,761 个公式节点、4,197 个块级节点。此项用于下一轮完整构建检查，未做线上验证。

## 重跑

沿用 [上批](roles.md) 和 [candidates](candidates.md) 的环境。Node 22、Python 3.13、Playwright CLI，GOMEMLIMIT 为 176MiB，GOMAXPROCS 和 RAYON_NUM_THREADS 为 2，NODE_OPTIONS 为 `--max-semi-space-size=8`。在仓库根目录执行。WORK 为新的预览目录，OLD 为 graph-paths 的完整预览，REV 用本页首段的提交，CLI 指 CLI 的 JS 入口。MODE 先 normal 后 pages，各用一个空闲回环端口 PORT，本次为 4361 和 4362。

1. `npm.cmd run catalog` 后执行 `npm.cmd test`，输出保存到 WORK/test.log，编码为 UTF-8。
2. `node --max-old-space-size=1100 research/first-edition-review/attention-preview.mjs MODE WORK REV --adapters`
3. `python -B -X utf8 research/first-edition-review/adapters-ui.py WORK MODE PORT CLI`
4. `node --max-old-space-size=1750 research/first-edition-review/attention-scan.mjs MODE REV adapters`
5. 两版完成后执行 `node --max-old-space-size=800 research/first-edition-review/adapters-expected.mjs OLD WORK`。
