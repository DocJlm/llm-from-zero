# 1511限定浏览器验收：多走几步以后，怎样让过程停得下来

2026-10-06，root作者验收。使用本地生产构建与agent-browser，不是独立审阅、全站全设备验收或公开站点验收。

## 正文与构建身份

正式文件`docs/zh-cn/course/15-applications/agent-control-loop.md`，59292 B，SHA-256 `3b59a8785fee6d840a7bd6b24e1b60df68760a459b6b0634d6454c9f72ddfc4d`。候选只移除维护注记和相邻空行，读者正文不改写。全章八节、六份完整解答、58处公式（13显示式）、16表、七个围栏（含一张Mermaid图）通过静态核对。42来源对象、179冻结输入和639非report实验产物身份已在静态接收时复核。

唯一生产构建从cc1706/session99290开始，21ba1c确认exit0；VitePress报告142.02秒，包含prebuild的命令墙钟146.206秒。222内容页、7导航页，ID、related及先修DAG检查通过。仅既有大chunk提示，未改依赖或站点组件。详细日志与身份见`application-agent-control-build.{log,json}`。

本地预览4295/PID43960经a14f4b核为本项目Vite preview，未把旧PID直接当新证据。189211新建`agentcontrol1511`浏览器会话，启动exit0。没有公开部署。

## 实际读者操作

桌面1440×1000与手机390×844，布局根宽分别1425/375，均等于根scrollWidth，未见整页横向溢出。两宽六解答分别通过真实Space展开；全部58公式正尺寸，13显示式，无KaTeX错误或Vite遮罩。五个桌面和14个窄屏超宽容器均经聚焦、原生ArrowRight、再测量，scrollLeft增加。检查包含SVG容器、文字定义、表、代码及超宽公式；容器数不是“所有元素都在同一屏幕内”的承诺。

Mermaid SVG为1080.5×809，八个节点标签与正文对应，没有error节点。两宽都用Space展开“查看图的文字定义”，与407字符围栏（剔除边缘换行）一致。桌面左右截图共同覆盖全部节点，手机保留容器横滑和可读文字定义。没有用文字定义代替SVG渲染验收。

Python结果读取代码通过页面复制按钮Enter，另开空白页并Control+V，524字符与DOM及正式Markdown逐字相同。只复制和核对；浏览器没有执行代码或调用模型。

收藏刷新后仍在，再取消测试收藏；滚动1300 px后刷新恢复1300 px和5%进度。完整中文标题搜索后实际点击精确结果。页脚1511→1510→相关链接1511，以及首页→浏览器Back1511均通过。采集的初始和最终page errors/console为空。

## 保留的过程情况

- 204次driver调用和一个bootstrap各有原始结果；三处标签重复由两次展开前观察及关闭状态复查产生，记录未覆盖。
- 补拍右侧图时End没有使图横向移动；随后只为截图定位使用scrollLeft=418，不将该定位计为键盘通过。方向键通过证据来自前述两个scroll报告。
- close返回成功后，紧接的session list短暂仍列会话。e4514f一次后续读取为No active sessions。两次真实结果都保留，没有启动替代浏览器掩盖状态。
- 九张PNG均由root实际查看：桌面开篇、Python代码、图左右；手机开篇、图、文字定义、公式、展开解答。中文正文、公式和所见标签可读；超宽内容保留局部滚动，无遮罩或空白页。

原始证据：`application-agent-control-browser-calls.jsonl`、两个`scroll-*.json`、九张PNG及启动记录。573707执行接收检查通过，汇总见`application-agent-control-browser.json`。验收脚本将结果接入source-acceptance与integration，独立审阅仍为not_performed。

本批没有主模型、tokenizer、API或云GPU运行，也没有重跑70条正式Lab93结果。之前正文核对只读取保存的S12/S48/S67，并新增两条小型内存预算变体；详见chapter-checks和作者审阅。全书剩余内容、独立复核、最终公开与线上验收仍待完成。
