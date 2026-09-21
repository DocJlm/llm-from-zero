# 1409 单页浏览器验收

2026-09-21，kl_independent_review。**本次限定范围通过，未发现需要修改正文或样式的问题。**只检查1409及指定相邻导航，不是全站、物理手机或模型能力验收。专属会话 `llm0-robustness-qa` 已关闭。

## 页面与工具身份

采用已缓存的 `agent-browser@0.38.1`，通过 `npx.cmd --offline --yes` 调用；按 agent-browser 与 agent-browser-verify 技能进行。没有安装依赖。已有 `127.0.0.1:4295` 仍由PID62340监听，实际命令为 `node_modules/vite/bin/vite.js preview --config preview.config.mjs --host 127.0.0.1 --port 4295 --strictPort`，没有启停预览或重建。

| 来源 | 字节 | SHA-256 |
| --- | ---: | --- |
| docs/zh-cn/course/14-evaluation-reliability/testing-robustness.md | 67,472 | 354d62d514bda6f1899e356e4fa4c48b1743bf11592c66c5d26ecae5d687dc12 |
| docs/zh-cn/course/14-evaluation-reliability/calibrating-confidence.md，仅指定导航 | 62,209 | a7a8dc205813d6e2dbc8a772f16da841e560455cf8ef0ca0b78b9aa02b446836 |

目标路径 `/llm-from-zero/zh-cn/course/14-evaluation-reliability/testing-robustness`。桌面1440×1000，窄屏390×844。原始动作、JS输入、CLI输出、失败、DOM观察和源/图身份保存在 `research/evaluation-robustness-browser.json`：98个有返回的编号步骤，另保留启动包装失败、直接open恢复及辅助工具错误。报告不是把最后成功改写成一次全过。

## 阅读与局部滚动

- 正文DOM为102个KaTeX公式、28个显示式、6个details、16张表、14个代码块和14个复制按钮，与正式范围相符。没有KaTeX error或Vite错误覆盖层。
- 桌面实际依次click六个summary（步骤5–10），六答均展开，正文可见；展开内容中公式数依次5/8/4/4/0/4。之后检查全部公式正尺寸、可见，未发现缺失。手机视口继承这六个已展开状态并重新检查，没有冒称又做了六次手机点击。
- 页面自身 `scrollWidth/clientWidth` 分别1440/1440与390/390，没有整体横向溢出。窄容器的横滚不会把整页撑宽。
- 桌面实际超宽只有代码块11、12、14，宽度688，对应内容宽897、709、701。逐个真实click聚焦及ArrowRight后，scrollLeft为40、21、13；后两个已达右端。没有本来就超宽的桌面表/显示式需要横移。
- 窄屏实际超宽全部逐个click并ArrowRight：表5/7/10，显示式6/7/23，代码2/3/5/6/7/8/9/11/12/14。其余容器未超宽，没有为了凑动作重复滚动。

窄屏观察如下（编号按DOM顺序，从1开始）：

| 容器 | 可视宽/内容宽 | 该轮真实方向键后的scrollLeft |
| --- | --- | --- |
| 表5、7、10 | 342/401、342/501、342/601 | 40、40、40 |
| 显示式6、7、23 | 342/360、342/346、304/346 | 18、4、40 |
| 代码2、3、5、6、7 | 390/686、390/589、390/579、390/609、390/637 | 各40 |
| 代码8、9 | 390/608、390/622 | 各40 |
| 代码11、12、14 | 390/897、390/709、390/701 | 80、61、53（继承桌面已有40/21/13，再真实增加40） |

显示式23随后再按一次ArrowRight显示右端，截图可见式子末尾；较长式的左侧此时在滚动区域外属于已横移状态，不是全文丢字。表10在真实方向键移动通过之后，为检查第5列，**另用程序设置scrollLeft到259右端**并截图；没有把这一步写成触屏或键盘操作。DOM属性标记、垂直定位和尺寸读取也是程序辅助，未修改持久页面源码。

## YAML复制、导航、搜索与收藏

§8 YAML是第14个代码块。成功的步骤70真实click复制按钮，步骤71截图显示“已复制”；随后插入临时textarea，通过真实click及Control+V粘贴。步骤75保存全文比较：DOM代码和粘贴均1,539字符，逐字符完全相等。再只读正式Markdown提取YAML，以LF统一换行后亦逐字符相等。临时框在步骤76移除。没有调用clipboard-read API，没有执行YAML；其余13个text块只核共享复制按钮结构，不宣称逐块都复制过。

实际导航与功能：

1. 从1409相关链接到1408，再从1408新增相关链接回1409，均核URL。点击前读取真实文字框；没有重验1408正文。
2. 收藏1409、reload后确认“已收藏”且aria-pressed=true，再取消，恢复“收藏本篇”。
3. 点站点标题进入首页；只输入一次完整标题“换一种问法，还能不能答对”，搜索出现章首及节内结果，真实click首个章首结果，回到1409标题锚点。
4. 最后仍是1409，临时框不存在，收藏false，六details恢复默认关闭；页面390/390。console与errors两命令都返回空，步骤98返回Browser closed。

未新增搜索负载或性能probe，没有从资源耗时推断网络/CPU或用户完整可用时间。

## 实际失败与恢复

**启动包装失败：**首次带Out-String的PowerShell包装停在set viewport，没有应用结果输出；其后计划的open/snapshot没有被记录为完成。两次Control-C未观察到退出。只读检查定位到QA包装pwsh PID62504；直接open成功后，仅终止经过命令核对的该包装进程。预览PID62340一直保留。浏览器随后按原会话正常工作；不将包装问题归因为页面。

**第一次复制未成功：**步骤19程序将长代码顶部贴到窗口顶，步骤20点击复制按钮被固定导航链接覆盖，CLI明确拒绝，exit1。批内随后粘贴为空，步骤24比较false；这次不能计为复制通过。临时框已移除。之后把按钮实际定位到y约160且hit-test确认就是button，再真实点击成功、截图反馈并重新Ctrl+V全文核对。无需改样式，这属于验证时滚动定位的恢复。

还有两项辅助记录工具错误：读取旧JSON时误取不存在的steps字段，以及一次报告元数据脚本因嵌套反引号在执行前解析失败。两者均无页面操作/实验执行，原错误与恢复说明留在JSON，没有创建额外仓库临时文件。

## 截图与实际查看

下面六图均已本人用view_image实际查看。没有仅凭截图文件存在就声明视觉通过。

| research/screenshots/下文件 | 覆盖内容 | 字节 | SHA-256 |
| --- | --- | ---: | --- |
| evaluation-robustness-desktop-top.png | 桌面首屏、先修、标题与正文 | 212790 | 83e6168240b7089c35905f6b280f8b148dfd62d9953b9acf1c48e489caf74b49 |
| evaluation-robustness-desktop-answer.png | 实际展开的练习2推导、符号讨论与段落 | 205867 | c3f3dc6ca6298153f77046d40b120919ed1a2b316058125eb103ecbbf9b9a856 |
| evaluation-robustness-mobile-top.png | 窄屏标题、先修、开场文本 | 55231 | 231bc83a3dad96d95d4fcae59eaecaec2c7c9dfbad255ac0b0deac9286ae3309 |
| evaluation-robustness-mobile-table-right.png | 表10程序辅助到右端，第3–5列实际内容 | 51212 | fd4931fb7bae68874522eb5b507d432a6fd1f76f9e8d5cb038711fcd773c8b3a |
| evaluation-robustness-mobile-formula.png | 练习2显示式真实键盘横移后的右端 | 59038 | 7e75cb82ba09be5e0bfb53425cca5fe7326791f684211d53090fe6ad9b72b859 |
| evaluation-robustness-mobile-copy.png | YAML局部横移状态与“已复制”反馈 | 42689 | 10d9cc8138998ff8b034bd5b67d4525a6ed37ccf3bafa8cf52db3576ffeb2848 |

所有截图符合所记录的视口、滚动与展开状态。这里只验证新页阅读功能；没有测试物理手机触控、额外浏览器/设备、全部外链、所有旧页或全站，也没有运行模型、Lab、统计、正文代码块或重新构建。未改正文、config、Lab、旧验收文件或Git。本报告与JSON至此封版。
