# 为什么安装包还要带一份浏览器代码许可

2026-12-30。原始输入为作者提交 `31e1abc17`。从 [Lab96](../../docs/zh-cn/course/15-applications/delivering-a-debuggable-assistant.md) 的安装包中读取网页脚本，最先看到的是浏览器是否支持模块预加载的判断。Lab114 的两份安装文件也有这段检查。按原有名单能找到 Vue 的五份 MIT 许可，三个 wheel 和一个源码包里的普通文件都没有找到 `2018-2021 Guy Bedford` 这行署名。

## 找到生成这段代码的环节

[Vite 对 HTML 入口的构建说明](https://vite.dev/config/build-options.html#build-modulepreload)提到默认加入兼容代码。[Vite 7.3.6 的函数](https://github.com/vitejs/vite/blob/v7.3.6/packages/vite/src/node/plugins/modulePreloadPolyfill.ts)写明改编自 es-module-shims，函数前另列 Guy Bedford 的版权行。通过 GitHub 文件接口取回固定版的文件对象 `d0558fd44f6ff40725e44eafd9820da1e62b7a59`，3,845 字节，SHA-256 为 `5b5e7909c0ca30f239ce1c3f35d21706d6e2508a3c1e1f4a5a364b7932be4836`。

该注释的免责段末尾停在 THE。对照 [es-module-shims 0.12.0 的许可](https://github.com/guybedford/es-module-shims/blob/0.12.0/LICENSE)，自版权行开始合并连续空白，补上末词和句号后两者相同。保存的是这份完整许可的原字节，文件对象 `e67426b5f4157427f0e5ab00547c0b726c5b56bf`。选择它是为了对上署名、年份和许可文字，不能据此确定当初改编自哪个代码版本。

[浏览器代码说明](../../docs/public/notices/browser-MIT.txt)还保留了 [Vite 7.3.6 核心许可](https://github.com/vitejs/vite/blob/v7.3.6/packages/vite/LICENSE.md)和构建所用的 [@vitejs/plugin-vue 6.0.9](https://registry.npmjs.org/@vitejs/plugin-vue/-/plugin-vue-6.0.9.tgz) 许可。后者是随生成辅助代码一并提供的说明。这里没有把安装器用到的每个开发依赖都算作交付给浏览器的代码。

## 从哪个界面能重建手里的文件

[重建程序](browser-notices-20261230.py)从指定提交只取四个界面的输入。首次尝试离线安装时缓存缺 `source-map-js`，该次安装未成功，临时目录已撤去。随后使用 Lab96 已装的本地依赖，先核四份锁文件中 85 条依赖的版本和完整性标记，再逐项核本地 35 个已装包与安装记录。缺省项均标为可选。没有把元数据相符写成对每个依赖文件的完整性扫描。

| 入口 | 默认脚本 | 默认字节 | 关闭兼容代码后的字节 | 实物 |
| --- | --- | ---: | ---: | --- |
| Lab96 现用版 | index-BnXU6vZI.js | 96,557 | 95,847 | 第十五编的 wheel 和源码包 |
| Lab96 作者 `378cb55f0` | index-C5uWCIzS.js | 94,831 | 94,121 | Lab114 所带基础 wheel |
| Lab114 的 ui | index-Wefwcxfa.js | 102,770 | 102,060 | dev2 扩展 wheel |
| Lab114 的 distribution-v1/ui | index-B4rgW8iK.js | 102,656 | 101,946 | 旧界面对照，不能重建上行脚本 |

前三份脚本的完整 SHA-256 与对应的安装文件相同。第四行来自首次误取的旧界面，保留为反例。两个 Lab114 界面的 src 目录中差异在 EvidenceApp.vue，现用版给保存后的两个按钮都加了等待状态。见[安装说明中的查找题](../../docs/zh-cn/labs/multimodal-evidence-assistant.md)。

只改 `build.modulePreload.polyfill` 为 false 重新构建。四次都不再包含该模块，入口脚本都少 710 字节。直接删掉默认脚本开头的 710 字节，余下部分和重建结果的摘要却都不同，不能靠切掉开头还原另一种构建。见[两种构建和安装文件逐项对照](browser-notices-20261230.json)。

## 发给读者的两个 ZIP

[改包与比对程序](browser-notices-20261230-packs.py)在原有文件旁加入同一份 `browser-MIT.txt`。第十五编入口在 `assistant-workbook/dist/`，Lab114 入口在外层 ZIP 顶层。前者原有的 1,057 个成员全部保持原字节。后者保留两个 wheel、安装说明及约束文件，另更新包内 SHA256SUMS.json。新旧 ZIP 的身份见[版本表](../../docs/.vitepress/application-versions.json)。压缩设置和成员日期也影响外层长度。

[核验程序](browser-notices-20261230-audit.py)只在内存中构造六份变体。依次对两份包做缺失说明、截短说明、安装文件少一字节三项修改。Lab114 每次还把包内清单改成与变体自洽。六份均未通过对照。原始安装文件未改，之前的安装检查仍指向当时的版本。这里没有重新安装 Python 程序、生成录音或运行模型。

## 实际阅读和下载

以作者 `a13e73793` 的变更内容核对。重新生成目录，核对 553 篇文章与 7 页导航。按现用 201 个 ZIP 重算张量、媒体和来源查找表。媒体程序另核 2,282 个独立文件、30,444 个指定后缀的包内成员，945 处与网页素材逐字节匹配。来源表另查 20 份历史包。临时检出最初缺旧验收脚本和 VitePress 源码，单独复制搜索组件又造成局部依赖遮住完整依赖。补齐对应的 VitePress 包和脚本后，Node 全套 1,212 项通过，无跳过。发布程序要读取提交中的原始记录，临时子目录不代表完整 Git 树。改从作者库根目录执行，33 项均通过。

[三页生产渲染](browser-notices-20261230-render.mjs)选资源页、第 1514 课与 Lab114。第一次把站点根入口也算入中文目录导致断言停止。改为比对 560 个目录路径再单列根入口。另有 27 个链接目标只核到文件。构建仍提示部分分块大于 500 kB。这三页的 235 个脚本中未找到与安装器相同的预加载选择器。框架中的预加载字符串和对 prefetch 的支持判断都不能单独证明使用了上述函数。

[浏览器脚本](browser-notices-20261230-site.js)与[本地服务](browser-notices-20261230-site.py)实测 320 像素深色触屏与 1280 像素浅色键盘。两档各下载两个新 ZIP，交给资源页核对，再用摘要检查两个直接前版、一个更早的旧包、四个内层文件和一个未知值。共 20 次。两档各保存许可六次，四个包与十二份说明的下载字节全部吻合。26 次页面宽度检查均无整页横向溢出。查看了两份直接前版的两档截图。更早且缺实验样例的旧版不会收到只补许可的提示。[本轮回执](browser-notices-20261230-site.json)不保存原图和下载副本。临时目录退出前 11,564 个文件，长度合计 1,397,340,799 字节，已确认撤去。远端 main 复核到 `a13e73793` 后，把单独检出的两份 ZIP 也收回。两份合计原分配 2,052,096 字节，其他按需检出标记未变。

在有完整作者历史的仓库根目录执行以下命令。首条核对当前文件、变体和固定回执。第二条需 Lab96 已安装且符合锁文件的依赖。两者均可从按需检出的作者库运行。发布前还需将两份更新后的 ZIP 与这三页纳入新读者版本，核完整构建、搜索、附件和线上行为。

```sh
python -B -X utf8 research/first-edition-review/browser-notices-20261230-audit.py
python -B -X utf8 research/first-edition-review/browser-notices-20261230.py
```
