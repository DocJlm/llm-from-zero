# 同样能看见角色名，消息编号可能不同

2026-12-14。网站输入 `7c5ec96157f11e47e01be7ca398470edb37ea4ba`。[ChatGLM 家族第 5 节](../../docs/zh-cn/models/chatglm-glm4.md#role-ids)加入系统、用户、助手、工具结果四种角色对照。独立例句取自[固定分词器检查](../reading/self-chatglm-20261214.md)。用户、助手的角色标记在默认配置下是单个编号，系统和观察标记会被拆开。启用标记识别后，整串编码与分段编码仍可能在正文起点分叉。这里比较一条消息，不计会话前缀。

## 读者可以核到哪一层

[输入数据](../../docs/.vitepress/theme/data/glm-role-examples.json)只有四条短例、角色编号、分词序列与解码文本。浏览器不下载词表，不执行模型代码。[组件](../../docs/.vitepress/theme/components/GlmRoleTokens.vue)的第一栏可以在三个入口间切换，第二栏始终使用同角色的消息构造结果。[比较函数](../../docs/.vitepress/theme/utils/glm-role.mjs)对齐原始编号，标出开头的标记和第一处差异，使用可见空格与换行提示分段边界。

[四项测试](../../tests/glm-role.test.mjs)逐条核对四种角色共 16 条完整编号与解码结果，另核系统标记和助手标记的讲解数字，以及错误标记、无差异和入口越界。生成目录后仍为 549 篇正文、七个导航页。共 673 项测试通过，无跳过。

## 本地构建和浏览器

每版按本次提交重新生成 1002、1507、1509、1510 与 ChatGLM 家族页，另外 38 个关联 Markdown 目标检查文件存在。普通和分包规则两种构建都收到超过 500 kB 的分块提示。没有发布分包、重建所有正文或上线。

- [浏览器脚本](roles-ui.js)与[数据和服务入口](roles-ui.py)从 1509 搜索新小节，在普通版与分包规则版各打开两种视窗。320 像素暗色、1280 像素亮色都试 17 与 22 像素字号，每种设置检查 4 × 3 种切换，总计 96 组。比对两条编号序列、每个位置的标记类别、解码时的空白、首个差异和总数。用键盘和鼠标操作，展开、收起练习，检查收藏和进度。重新打开时标题都落在距顶部 85 像素。入口页 27 个公式、家族页无公式，均未见公式报错、页面错误和横向溢出。
- 检查了普通版两张手机截图与一张桌面截图。四对跨版图片摘要一致。见[普通版](roles-ui-normal.json)与[分包规则版](roles-ui-pages.json)。
- 全书两种规则各生成 9,534 个标题、187 个搜索分片，去掉新标题后与上次层级摘要一致。全部分片做来源校验，[748 个查询](roles-search-cases.json)打开其中 186 个，指定首位目标 82 个均命中，两版命中集合与前 16 个结果顺序的摘要相同。见[普通版](roles-scan-normal.json)与[分包规则版](roles-scan-pages.json)。

[累计预期程序](roles-expected.mjs)先核上次完整图文站点 `8cecc8903`，再替换这五页。前三节课程及 1510 的下载地址归一后正文与[上批结果](candidates-expected.json)逐项一致。新页面核两个相关链接、编号和锚点。[下轮预期](roles-expected.json)仍为 556 页、557 个网址、20,761 个公式节点、4,197 个块级节点。这是对下一次完整构建的检查依据。

## 复核方式

沿用 [candidates 的环境和顺序](candidates.md)，每版各用一个空闲回环端口，本次为 4359、4360。把 WORK 设为新的目录，旧整站位置为 OLD，REV 用本页首段的提交，CLI 指向 Playwright CLI 的 JS 文件，MODE 分别为 normal 与 pages。历史报告与对应提交的脚本一起查。

1. `npm.cmd run catalog` 后执行 `npm.cmd test`，输出以 UTF-8 保存在 WORK/test.log。
2. `node --max-old-space-size=1100 research/first-edition-review/attention-preview.mjs MODE WORK REV --roles`
3. `python -B -X utf8 research/first-edition-review/roles-ui.py WORK MODE PORT CLI`
4. `node --max-old-space-size=1750 research/first-edition-review/attention-scan.mjs MODE REV roles`
5. 两版结束后执行 `node --max-old-space-size=800 research/first-edition-review/roles-expected.mjs OLD WORK`。
