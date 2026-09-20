# 文字表示与下一 token 章节核对

日期：2026-09-19。本项完成不代表全书或网站验收完成。

- 原创章节：`course/01-understanding-models/text-and-next-token.md`。教学词表、人工概率与真实分词样例明确分开；教师强制、因果约束、自由生成与事实核查分别解释。修正指代例句中可能暗示训练偷看后文的表述。
- 实测来源：Pythia-70M 分词器固定提交 `de3e4e2d6cbb3b1a51f90fe153ea51fcd8c7c852`，本地已缓存文件。`scripts/build-token-examples.py` 使用 `local_files_only=True`，未加载模型权重、未调用付费 API。导出 8 组原创文字到 `token-examples.json`，记录依赖版本与脚本 SHA256。
- 导出实际执行成功，全部整体解码等于输入的 NFC 形式；无特殊 token。核对 NFC、ByteLevel、BPE 配置；空格使 hello 的编号 25521 变为 23120，两种 é 表示均得到 860。单 token 的替换符仅用于这组已知样例的“部分字节”显示，不作为通用损坏检测器。
- Python Unicode HOWTO 实际阅读编码部分与 Comparing Strings 段（含 normalize/NFC/NFD 说明）。未把关联外链或整个 Python 文档标记为已读。
- 浏览器：生产构建通过，16 篇正文＋7 个导航页，ID、相关页、先修图与内部链接通过构建检查。TokenExplorer 在桌面及 390×844 窗口实际运行；无空白页、错误遮罩、浏览器 console/error 输出。
- 表单实际检查：组合表情 3 码点/11 字节；“你”1 码点/3 字节；空输入 0/0 并显示空状态；中英混排 12 码点/22 字节/7 token；组合重音输入 2 码点/3 字节/1 token、整体解码为 é；hello/前置空格样例编号切换正确。选中 radio 后按右方向键会切换并移动焦点到字节模式。
- 移动截图已查看，控件、分块、部分字节提示正常换行；文档 scrollWidth=390。浅色、深色截图保存在 `research/screenshots/token-*.png`。首页深色生产版本亦核对背景 rgb(32,33,39)，没有旧版浅色背景覆盖。
- 三篇新 Python 章节（异常、类、Git）正文已由主代理通读；390 宽实际打开，无页面横向溢出。代码执行与故意失败检查参见 foundations-debug-class-git 记录，不冒充在所有操作系统执行过。

边界：尚未逐个辅助技术/屏幕阅读器检查；原站继承组件中的少量英文控件标签仍需全站统一检查。首版其他课程、家族与论文内容继续制作中。
