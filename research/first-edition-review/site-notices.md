# 从网站查编写来源、字体和浏览器依赖

资源页说明本书的内容许可与 easy-vibe 改编范围，列出固定的上游提交。首页页脚可直接跳到这个段落。两套字体的英文原文放在随站分发的目录，Inter 对应 14 份西文字体文件，KaTeX 对应 20 个样式的三种文件格式。[资源页](../../docs/zh-cn/resources/index.md#site-credits) · [74 件字体的来源与实际字节](site-font-assets.md)

Vite 7.3.6 从这次客户端构建的模块收集出 63 个包版本。清单有 78,852 字节，含 KaTeX 的 0.16.47、0.18.1 两个版本。我们按每个条目的包名、版本、许可标识回到锁文件与相应的安装目录。62 个条目的许可正文能匹配原包许可文件。fastdom 1.0.12 的清单项标注 MIT，作者将全文放在 README 末尾。13,150 字节的 npm 压缩包通过锁文件 SHA512；包内 README 和安装副本字节相同，从许可标题下一行取出的 1,094 字节随站提供，保留 2016 年 Wilson Page 的版权行。[构建选项](https://vite.dev/config/build-options.html#build-license) · [fastdom 1.0.12 发布包](https://registry.npmjs.org/fastdom/-/fastdom-1.0.12.tgz) · [fastdom 声明原文](../../docs/public/notices/fastdom-MIT.txt)

核验程序直接读取构建输出、锁文件和已安装原件；目录中其他仅供构建使用的依赖、论文、权重、实验数据分别按其来源台账处理。检查 ZIP 和 Git 树时另以路径名为单位，固定源提交的 122,378 个跟踪路径、433 个 ZIP 连同 8 个内层 ZIP 共检查 139,636 个成员名，列出的本地缓存、环境、常见私钥文件名和越界路径命中数均为零。这项核对只读路径名，凭据内容以及历史提交的范围需分别陈述。[查对依赖与原件](site-notices.py) · [Git 树和嵌套 ZIP 范围](tracked-package-paths.json)

在完整普通生产站，浏览器分别以 320 和 1280 像素宽度从首页页脚进入同一段资源说明，再点击两份字体声明、客户端清单和 fastdom 全文。四个地址均以纯文本响应，HTTP 字节与构建成品的 SHA256 相同。[逐包原件及 HTTP 散列](site-notices-ordinary.json) · [两个视口的点击记录](site-notices-ordinary-browser.json)

开发服务器也从首页实点到版权段落。在两档宽度下，资源页的两份字体原文均可直接打开，构建生成的依赖入口只在生产版显示。[开发模式实际点击](site-notices-development-browser.json)

最终同源普通构建与本地 Pages 分包按相同名称、版本、许可正文来源和四个文件散列核对。分包的站点为 749,063,150 字节，含 129 个留站 ZIP，另有 29 个发布附件候选。普通版与分包逐页比对 20,273 处公式、4,174 处显示公式及 90 个初始图像引用；538 项查询在两版的前 16 项一致。“网站来源与许可”的首项落在资源页许可段。生产工具仍报告部分 JS 分块大于 500 kB。此次预演上传数为零。[两版与下载身份](site-notices-staged.json) · [查询对照](site-notices-pages.json) · [618 项测试](site-notices-test.json)
