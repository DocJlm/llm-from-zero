# 学习助手界面来源与修改

本界面使用 Vue 3.5.29、Vite 7.3.6；具体依赖身份见 package-lock.json。它是课程实验的本地网页入口，书站仍采用 VitePress + Vue。

`src/book-base.css` 改编自本仓库 `docs/.vitepress/theme/upstream.css` 的 1–68 行：正文 14px/1.65 节奏、段落与引用间距，以及 `#0071e3`、`#0077ed`、`#0066cc` 蓝色。该文件继承 Datawhale easy-vibe 版本 `130e9b75`，作者为 Datawhale easy-vibe 贡献者，许可 CC BY-NC-SA 4.0。完整上游身份与归属见仓库根 `THIRD_PARTY_NOTICES.md`，原许可见根 `LICENSE.md` 所列原文。

修改：变量改为适合独立应用的名字，正文规则限定于 `.reader-text`，去除上游品牌、导航及根元素横向隐藏。新的任务/笔记布局、证据栏、真实状态诊断、令牌连接和回执交互由本项目编写，不复制上游课程目录或案例。使用系统字体回退，不连接字体 CDN。用户与来源文本通过 Vue 文本插值显示。

构建命令 `npm ci` 后 `npm run build`。Vite 生成包内 `web/`；随后 `build-manifest.mjs` 对实际文件计算字节数与 SHA-256。此清单是静态文件映射和完整性检查，不代表浏览器、独立安装包或整书验收。

本项目原创及网站改编遵循 CC BY-NC-SA 4.0；第三方依赖仍遵循各自许可。与 Datawhale 没有官方隶属或背书关系。
