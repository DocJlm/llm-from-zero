# 1412 单页浏览器验收

2026-09-21。本次有限范围检查完成，未发现需要修改正文或样式的页面问题。专用会话 `llm0-circuits-qa` 已关闭；收藏恢复未收藏，图定义与六份详解在最后导航后均关闭，临时粘贴框和临时ID均为0。不是全站、物理手机或模型科学结论验收。

## 环境与原件

使用已缓存的 `agent-browser@0.38.1`，通过 `npx.cmd --offline --yes` 调用。本轮重新读取 agent-browser 与 agent-browser-verify 技能；只读确认 PID62340 为使用 `preview.config.mjs` 的 Vite preview，监听127.0.0.1:4295且带strictPort。未重启服务、构建、安装依赖或运行模型/旧Lab/代码块。

目标：`http://127.0.0.1:4295/llm-from-zero/zh-cn/course/14-evaluation-reliability/features-and-circuits`。

| 源文件 | 字节 | SHA256 |
|---|---:|---|
| `docs/zh-cn/course/14-evaluation-reliability/features-and-circuits.md` | 90,924 | `2c380fc261451713ce3c178bdfc5a7f1d18a741c1b87bb4c84af713e2f465cd4` |
| `docs/zh-cn/course/14-evaluation-reliability/observing-and-intervening.md` | 63,236 | `97fdc5f2e9da7dd94208724f0e611efbf85a3125fd16d4dffef2956b3586817f` |

两源在本次操作前后字节/SHA一致；1411只作指定导航往返，不复验其全文。

原始记录 `research/evaluation-circuits-browser.json` 为241,344 B，SHA256 `da84b65b3631308d31777b24088fbd919dab050c6c8f92d28a93c0029a4f1bb9`。包含134条实际环境/浏览器/源身份命令与返回、两视口完整容器测量、33项键盘前后读数、复制文本与源对照、六图身份。保留工具失败与截断，详见后文。

## 页面、公式与折叠内容

- 1440×1000桌面和390×844窄屏的根clientWidth/scrollWidth分别为1440/1440、390/390，没有整页横向溢出。
- DOM共有557个KaTeX公式、125个显示式、11张表，数量与正式页预期一致。六份练习答案及图定义全部展开后，两视口的557个公式均有正宽高，KaTeX错误与框架错误覆盖层为0。
- 共7个details，其中1个是“查看图的文字定义”，其余6个是练习详解。桌面7个summary分别真实click打开，不把图定义算作第7题。窄屏确认全部仍开，并分别对图定义和第一题做一次关闭/重新打开。
- 原稿两个围栏在页面中对应一个普通text代码块与一个Mermaid图定义pre；没有把Mermaid源定义当成第二个普通复制代码组件。

Mermaid实际生成了正尺寸SVG，四节点文字是“输入 q”“a = 2q”“b = ReLU(a - 1)”“y = b - q”。四条边标签实际显示“乘 2”“减 1，再过 ReLU”“加到输出”“从输出减去”。左右两张截图亲看了节点与正负两路：起点和输出受容器宽度分处两侧，容器可横滚，不是节点缺失。这里只验显示及操作，不重算本章回路示例。

## 实际超宽容器：全部用键盘横移

桌面只有Mermaid图容器超宽，clientWidth686、scrollWidth931。真实click后连续按7次ArrowRight，scrollLeft由0到245，达到右端；显示式、表与两个pre均无实际横溢。

窄屏完整测量11表、125显示式、2个pre和图容器，实际超宽33个：31个显示式、图定义pre、图容器。全部逐项真实click再按ArrowRight，读取到相对原位置的正向位移；**没有使用程序赋值scrollLeft**。全部11表与普通text代码不超宽，因此没有制造无必要的横滚动作。

| 窄屏实际容器 | 初始→按键后scrollLeft，px |
|---|---|
| 显示式1、12 | 0→30、0→31 |
| 显示式36、48、60 | 0→7、0→16、0→35 |
| 显示式83、88 | 0→21、0→13 |
| 显示式107、110 | 0→26、0→11 |
| 显示式5、17、24、25、33、35、46、61、64、73、74、78、91、97、103、114、115、116、117、118、119、122 | 各0→40 |
| 图定义pre2 | 0→40；宽304/396 |
| Mermaid图 | 245→285；宽340/931。起点245继承桌面真实按键位置 |

完整每项clientWidth/scrollWidth在JSON保留。这里不声称每项都到达最右端；超过40px的较宽内容主要验证了实际可移动，桌面图另明确到右端。窄屏公式截图保留40px横移状态，因此左右部分裁切属于已测滚动位置，不是整页布局丢失。

## 复制、导航、搜索与收藏

普通text代码的唯一复制按钮被竖向定位在视口中部，真实click后DOM记录其class为 `copy copied`。随后临时创建textarea，真实click并按Ctrl+V，粘贴得到66个JavaScript字符串字符，与代码DOM逐字符相同，也与正式Markdown唯一text围栏内容逐字符相同。源对照仅将CRLF规范为LF并排除围栏分隔换行；未执行文本内容，未调用clipboard-read API。临时框随后删除，最后再次确认数量0。截图记录复制位置；短暂copied反馈由独立DOM记录支持，不以截图仍保留反馈为前提。

以下均通过实际click/keypress完成，没有用程序设置location或localStorage代替：

1. 从1412先修链接“看见一个激活值，能解释行为吗”到1411，确认URL/h1；再点击1411相关区新增的“从单个特征到一段计算过程”返回。1412原相关区没有1411，因此明确记录去程用先修、返程用related。
2. “收藏本篇”初始aria-pressed=false；点击后reload，看到“已收藏”、true，再点击取消。最终恢复false。
3. 只填写一次完整标题“从单个特征到一段计算过程”；局部搜索快照出现标题结果，实际点击该结果回到新页正确标题锚点，搜索框关闭。没有额外检索矩阵、资源耗时或性能探针。
4. 最终console与page errors输出均为空，close返回Browser closed。最终根宽仍390，KaTeX错误0，全部details关闭、临时DOM/ID清空。

## 工具失败、辅助操作与范围限制

这次并非所有工具命令都成功，原记录没有删除失败：

- 初始CLI help和第一次全页interactive snapshot各发生一次输出截断。未把被省略部分当作检查证据；后续通过完整而有限的DOM尺寸与计数、实际按钮/链接查询补足本任务所需范围，未反复抓全文DOM。
- 搜索框打开后，用 `[role=dialog]` 取局部snapshot返回未匹配、exit1。实际DOM显示搜索组件是 `.VPLocalSearchBox`，并非dialog角色；改查这一实际组件后，一次标题查询/点击成功。这个定位假设错误不是页面未显示搜索。
- 首次尝试把累计JSON经PowerShell长命令写盘时，工具在创建进程阶段报Windows os error206（文件名或扩展名太长）。没有浏览器动作失败；改用apply_patch保存获授JSON文件。失败说明单列于JSON notes，未因这一记录写入问题重开浏览器。

134条已取得exec结果的命令中1条非零退出、2条输出截断；另有上述1次未创建进程的记录写入错误。无浏览器动作超时或页面阻断。

程序辅助仅用于DOM/尺寸/文字读取、临时ID、竖向定位和粘贴用临时输入框。答案与图定义开关、局部横移、复制粘贴、导航、搜索、收藏与刷新均有真实输入记录。没有CSS/正文修改，也没有程序横向移动容器。

未覆盖物理触屏、其他浏览器/主题、全站或首页整体验收、外部论文链接、科学机制正确性、模型/API/Lab/统计执行、服务容量或性能。源码内容只读text围栏用于复制比对及两个源文件身份；没有把浏览器显示成功当成模型实验成立。

## 六图身份与亲看范围

共6张截图，全部实际用view_image打开查看；没有额外或未披露截图。

| `research/screenshots/` 下文件 | 字节 | SHA256 | 亲看范围 |
|---|---:|---|---|
| `evaluation-circuits-desktop-top.png` | 230,865 | `b656d44063bab81441a5c70fae3781ad72eec0010c3b7ae4ef1ca41974cfb237` | 桌面首屏、侧栏、标题与前置 |
| `evaluation-circuits-desktop-diagram-left.png` | 197,794 | `0acdb8c1d8a7c3c5d06901a953ac1f3a3131bff3f66b555e6e2dd1efeb85506b` | 图左侧与实际展开的文字定义 |
| `evaluation-circuits-desktop-diagram-right.png` | 198,822 | `6728ae5b0dbe6434a59b25922865e70af296f65d27ace10ed16937d8f5c365dd` | 真实键盘至图右端，输出节点和正负路径 |
| `evaluation-circuits-mobile-top.png` | 58,043 | `46dc3ab96bbfd4e403175042f917e63c66c8f22d8f016c1bd48611a92de8901c` | 390窄屏首屏、标题自然换行 |
| `evaluation-circuits-mobile-formula.png` | 65,768 | `6a148a721d7daabfcd3ce16cf553e099160169a7861131700ad0264985fd81fb` | 展开详解中的显示式116，已横移40px |
| `evaluation-circuits-mobile-copy.png` | 63,697 | `a105901fe73747c2ef798964bcc69d4a618b9f3b1aad561db35b450f63501606` | 普通text代码和复制位置 |

两份验收记录与六图至此冻结，交根任务接收；没有继续浏览或重跑既有功能。
