# HTTP 与 Vue 源码阶段实际结果

2026-10-06。当前实现与本节实查不等于独立安装包或整书验收。原冻结 HTTP.md/CLI.md 的设计文字保留，当前入口见这里及 IMPLEMENTATION.md。

## 现在能做什么

CLI `serve --workspace DIR [--port N]` 使用与命令行相同的 Runtime、SQLite 和 Schema，持有独占写锁，绑定实际 127.0.0.1 端口。启动说明单独显示本次连接令牌，关闭时停止 HTTP 与执行队列。未保存连接文件，令牌不在 URL、数据库或一般请求日志中。网页接入和 API 验证使用的是这个 HTTPService；本批没有把终端 Ctrl+C 流程算作独立发行命令验收。

```powershell
# 在已经 init 的源码工作目录上运行；先按 IMPLEMENTATION.md 设置 PYTHONPATH。
python -X utf8 -B -m llm_study_assistant serve --workspace '.\my-study'
```

网页能够建立任务、以新问题检索当前材料、查看逐字摘录、来源位置、实际阶段和诊断原件，单独保存笔记及回执，再读回/修改。模型选项只在可信配置存在时开启；没有模拟 token 流或进度条。语义审核与机械检查分开。模型与人工审核页面代码存在，但本批浏览器没有操作真实模型或审核表单，后续产品检查还须覆盖。

一个工作线程执行尝试，等待队列最多四项；请求身份去重先于队列容量检查。接受时间的 monotonic 期限包含排队。取消回执只表示接受意图，实际终态由运行层写入；服务端计算结束不能由本地取消推断。重启恢复仍中断旧的 queued/running，不自动重发。

静态入口只从 `web-assets-manifest.json` 映射三份实际资源并核字节/SHA；源在 ui，版本锁在它自己的 package-lock.json。`npm run build` 先执行 Vite，再计算清单。采用 easy-vibe 衍生基础阅读样式，改编范围/归属见 ui/SOURCES.md，独立发行许可目录仍待打包。书站仍是 VitePress + Vue，本批没有换站点框架。

## 执行范围

共同源码摘要：`4e3371c1128863f7d47f96eed4382e596b90d50069affdc90bda8c0b2b0f468f`。

| 结果目录 | 实际范围 | 结果 |
|---|---|---|
| core-http-final / network-http-final / worker-http-final / state-http-final | 29核心、38网络（N29采用v2）、12进程、12恢复；实际 SQLite/loopback/Popen | 91通过 |
| http-boundary-final | 21原始 HTTP 输入，真实 socket 与任务副作用；用空静态映射隔离 API | 21通过 |
| development-http-final / boundary-http-final | 源码 CLI/严格输入/事务等13项，容量/启动目录4项 | 17通过 |
| http-lifecycle-v1 | H01静态文件/提问去重/保存重试/CAS/只读共存/撤权/令牌轮换/重开；H02四项排队/溢出/满队列去重/取消/排队期限 | 2组合检查通过 |
| browser-http-v2 | 实际 Vue/HTTP/SQLite，1440×1000、390×844，9截图与91条驱动记录 | 下述限定交互通过；驱动失败原样保留 |

共112/120个冻结案例位置通过；17+2补充检查不混入120。首次 http-boundary-v1 为同21输入的早期验证，不累加覆盖。全部模型/真实分词器调用为0；协议原件与H02人工检索闸门不能当模型或性能结果。

H02在第一项实际检索前放检查专用闸门，4000ms可信测试期限下排入四项、拒绝第五项，取消运行项和一项排队任务。其余等待超过期限后结束为deadline，没有检索或草稿；随后新请求仍能完成。测试闸门不是用户/API参数，生产180000ms未改。

## 浏览器观察与保留的失败

页面从空任务真实创建“保存回执与重试”，提问“保存回执丢失”。完成后展示3段实际原文；引用按钮把焦点送到来源。首次保存获得修订1，重开修改注释后获得同一笔记修订2。刷新页面清除令牌，重新连接后仍能读到修订2及新注释，localStorage/sessionStorage均0。

两视口未观察到根横向溢出。窄屏实际展开6层检查与阶段记录；显示1671 B摘录原件。原件容器宽295、内容宽6987；两次方向键使scrollLeft从0到80，焦点蓝框可见，根页面仍不溢出。以上是该页面/输入的有限验证，不是所有数据长度或辅助技术的全面验收。

首次 browser-http-v1 卡在Windows新驱动守护进程继承捕获管道：open命令的stdout EOF没有返回，Python超时。主动关闭本次命名会话后回收，HTTP/队列均关闭。helper改为仅对启动open使用DEVNULL并等待直接命令，后续快照/错误输出仍捕获到内存并遮盖令牌。失败说明在原目录，未删除。

v2第36/44步点击视口外“修改”按钮未触发页面变化，38/39步分别等待超时/元素不存在。第47步实际位置y=1603.8、active=false；随后focus+Enter成功进入编辑，明确scrollintoview后鼠标保存成功。保留原调用，不把驱动exit0等同于UI已操作。完成时浏览器errors/console为空；91步close及服务线程关闭均有记录。

## 剩余交付

需按原8项product输入完成sdist→wheel、独立venv/无源码回退、缺文件复制件、同一CLI任务的网页闭环、键盘审核和受控服务取消/关闭验证。当前doctor仍因release_not_built返回failed。还需独立审阅、1514八节六題与书站接入、1510–1512源码互链，以及整书其他未完成范围。未提前公开仓库或Pages。
