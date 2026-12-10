# 生产网页实际携带哪些字体

从普通生产构建的 CSS 逐条读取 `@font-face`，将每个 URL 解出的原始字节按 SHA256 匹配回锁定安装包，再读取字体名称表的版权、家族、版本、许可文字和许可网址。全站 CSS 中 38 条声明有 34 条携带字体，另四条名为 Punctuation SC，按字重选择读者设备上可用的中文标点字体。四条声明只有 `local(...)`。[逐项匹配记录](site-font-assets.json) · [核验程序](site-font-assets.py)

VitePress 2.0.0-alpha.16 带来的 Inter 有正体、斜体各七个字符子集。14 件的版本均标记为 4.000、提交短号 `a52131595`。名称表能读到 The Inter Project Authors，所查字体没有第 13、14 号许可字段。按该版本找到原始英文版权与 SIL Open Font License 1.1，按原字节保存，SHA256 为 `262481e844521b326f5ecd053e59b98c8b2da78c8ee1bdbb6e8174305e54935a`。[保留的 Inter 原文](../../docs/public/notices/Inter-OFL.txt) · [对应版本的上游原件](https://github.com/rsms/inter/blob/a521315959ee183f0c1195149335a0720edc403f/LICENSE.txt)

KaTeX 0.18.1 的字体生成脚本列出 20 个字体样式，每种生成 TTF、WOFF、WOFF2 三份。60 件全部与安装包字节相同。字体名称表标注 Design Science 与 Khan Academy 的版权和 SIL OFL 1.1，并按家族给出 12 个保留字体名。逐个保留版权和保留名，再附同版英文协议全文。生产目录中只能数出 59 个 KaTeX 文件，因为 3,624 字节的 `KaTeX_Size3-Regular.woff2` 直接编码在 CSS 里。[保留的 KaTeX 字体声明与协议](../../docs/public/notices/KaTeX-fonts-OFL.txt) · [固定的字体构建脚本](https://github.com/KaTeX/KaTeX/blob/cdf479f6749fd2a04c2ccad9be0ead2ac26c33d2/dockers/fonts/buildFonts.sh) · [SIL OFL 1.1 官方原文](https://openfontlicense.org/open-font-license-official-text/)

复核需要 FontTools 和 WOFF2 解码器 Brotli。运行 `python research/first-edition-review/site-font-assets.py docs/.vitepress/dist`。有本地预演目录时，加 `--compare 路径/pages` 可按每件的解码前 SHA256、家族和标记复核另一版。此次检查覆盖字体的原始字节与元数据；浏览器运行库和实验包中的其他依赖另行核对。

本批另用同一程序比较本地 Pages 分包与普通预览，74 件逐个核对版权标记和字节散列，四条本机字体声明相同。两份随库英文文件可供后续站点分发接入。
