---
id: navigation-resources
title: 实验资源与核算
description: 按任务、精度、上下文和训练方式理解内存与计算需求。
kind: navigation
order: 5
outline: false
---

<script setup>
import { withBase } from 'vitepress'
const builtSite = import.meta.env.PROD
</script>

# 实验资源与核算

“这个模型需要多少显存”没有一个脱离条件的答案。加载权重、生成文本、全参数训练和 LoRA 微调，保存的东西各不相同；上下文长度与批量大小也会改变占用。

先写清要做的任务，再算账。估算中的每一项都应说明模型结构、精度和配置；算出的参数存储量，还不是程序运行时的全部峰值。资源指南会把这些条件拆开，让你知道哪些数字可以推算，哪些需要实际测量。

<ContentDirectory kind="resource" />

## 下载的实验包和书里的是同一份吗？ {#check-lab-zip}

在[取件卡实验](/zh-cn/labs/answer-windows)点下载，电脑里会多一个 `answer-windows.zip`。有些较大的实验包从 GitHub 附件下载。无论下载窗口从哪里打开，都可以核对手里的文件。

1. 打开[实验 ZIP 的 SHA-256 校验总表](/labs/archive-checksums.txt)，在浏览器里按 Ctrl+F（Mac 用 Command+F，手机可在浏览器菜单中选“在页面中查找”）找 `answer-windows.zip`。这一行左边的 64 个字符是书里那一份文件的摘要，右边是它的路径。
2. 打开下载文件所在的文件夹，在这里打开终端。保留 ZIP 原样，按自己的系统执行下面的一条命令。换另一个实验时，把文件名换成你下载的那个。

   ~~~powershell
   # Windows PowerShell
   Get-FileHash -Algorithm SHA256 -LiteralPath ./answer-windows.zip
   ~~~

   ~~~bash
   # Linux
   sha256sum ./answer-windows.zip
   # macOS
   shasum -a 256 ./answer-windows.zip
   ~~~

3. 把算出的 64 个字符与表中该行逐位比较，字母大小写都可以。改文件名不会改变摘要，重新打包却可能改变摘要。若有一位不同，先检查所选文件和版本，再从对应实验页重下原包。核对成功后再解压，按包内说明运行。

## 网站来源与许可 {#site-credits}

本书原创讲解和图示采用 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/deed.zh-hans)。阅读界面的基础样式、进度与书签功能改编自 Datawhale easy-vibe。本书重新编写课程内容，调整了导航、字号和键盘操作。[easy-vibe 来源版本](https://github.com/datawhalechina/easy-vibe/tree/130e9b75b28b524e8cc74e615fd9733a4e2b330d)

网页上的西文字体 Inter 和公式里的 KaTeX 字体各有自己的版权声明，采用 SIL Open Font License 1.1。[Inter 字体许可全文](/notices/Inter-OFL.txt) · [KaTeX 字体许可与保留名称](/notices/KaTeX-fonts-OFL.txt)

<p v-if="builtSite">构建工具会收集网页客户端引用的依赖版本和许可。<a :href="withBase('/notices/dependencies.txt')">查看这次构建的依赖声明</a>。其中 fastdom 将 MIT 全文放在软件包的 README 中，本站另附<a :href="withBase('/notices/fastdom-MIT.txt')">fastdom 的原始许可声明</a>。</p>

第 1207 节的向量加法与逐行 softmax 示例改编自 Triton 官方教程。[代码来源与修改说明](/zh-cn/course/12-training-systems/kernel-tiles#triton-sources) · [Triton 原始 MIT 许可全文](/notices/Triton-MIT.txt)
