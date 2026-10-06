# 1503–1514 独立审阅与修复接收

2026-10-06。承接用户明确授权的四组并行独立审阅。这里记录本批修复与证据范围，不把私有备份、作者检查或局部通过当成整书首版验收。

四份原独立报告均已由root全文阅读，保留原字节和当时“尚未修复”的结论。首次共6项P2、4项P3；修复复核又发现Lab94收尾I/O异常P2-F1。当前这11项源码问题均有对应修复与独立复核关闭结论。Lab96新版安装证据的最后一份补充独立复核已完成并由root全文接收；该补充范围无剩余待办。

| 范围 | 修复 | 采用的独立补充 |
|---|---|---|
| 1504 | Toolformer权重固定除以3；短后文只截断求和，不重新归一化；增加0.9÷3=0.3不能过0.4阈值的手算 | application-independent-review-1503-1506-followup-v1.md |
| Lab86、88 | JSONL严格UTF-8后只按物理LF分行，保留U+0085/U+2028/U+2029；CRLF允许尾CR作为JSON空白 | 同上 |
| Lab89–91 | 当前README补课程回链与真实实验入口，历史results副本不改 | application-independent-review-1507-1510-followup-v1.md |
| Lab94、95 | 未配对surrogate在字符串值及键处拒绝，合法补充平面字符保留；不再迟至canonical编码才崩溃 | application-independent-review-1511-1513-followup-v1.md |
| Lab95 | 只依据评审视图独立推导拒绝原因、缓存/派发分支；任意状态或错误的合法状态不能冒充有效日志 | 同上 |
| 1512、Lab94 | 区分5秒worker/30秒执行预算与每child一次1秒收尾；未知不重启、不读DB；缓存生命周期记录在文件写入前，传输/单份证据I/O错误不再重复收尾或阻断其它handle | application-independent-review-1511-1513-followup-v2.md |
| Lab96 | 清旧结果、绑定task/attempt/选择代次；跨任务编辑走完整切换；未知ask按任务保留原ID；CLI用最新审核与中性保存提示；严格UTF-8复制保留BOM | application-delivery-independent-review-followup-v1.md及v2.md |

以上补充文件与原报告都位于本目录。root已连续全文阅读上述六份补充报告，区分作者执行、审阅者只读复核、内存协议替身、实际子进程和实际浏览器。

## 新增检查到底做了什么

- `research/application-review-fixes-v1/{before,after}`：Lab86/88各12组合；Lab94六项、Lab95十项，共40项针对性检查。before真实保留失败；after全部通过。Lab94准入检查是实际方法加ledger spy，没有把它写成数据库成功提交。Lab95原126份评审视图只读重算保持123 complete、3 unknown，没有重新跑模型或控制器矩阵。
- Lab94 `results/independent-review-fixes-v1`：N01/C03/W01实际3场景、5个worker和8组附加检查通过，187产物；最终I/O修复后v2另跑N01及8组附加检查，129产物。各次源码身份独立保存，不能合称最终源码重跑完整52场景。
- `cleanup`、`cleanup-v2`：各一次实际owned sleep child超时终止与输出收集，退出分别确认；明确的未知收尾协议替身另列。`cleanup-errors-before/after`是三种传输/文件错误、每例两handle的协议替身，before均失败，after均按预期处理。最终独立审阅另查11种异常分支及幂等收集。
- UI函数检查4项、CLI显示2项通过；CLI最初helper在读取review:null时提前失败，保留helper-error，不能计为“应用修复前2项失败”。独立审阅另做26项状态、CLI与client检查，当前LF字节身份单独绑定。早期作者结果的CRLF身份不冒称与最终文件相同。
- v7通过隔离构建，从sdist构建wheel。46个清单成员与当前源码逐字节一致，含清单共47个文件；wheel为140517 B，SHA `0d82e3cc827d95a06899b5409d361751c01f4fefdc0e1a649611a934bffb4a06`，manifest为 `160ec52b3a87fed735981427cf9c30b5d88b2141547e1efa916a0d1bf9b9517f`。旧v6、旧112/120案例身份和结果不改。

## 安装版浏览器证据如何采用

三次均用同一v7 wheel在仓库外新环境安装，从site-packages运行。`research/application-review-fixes-v1/installed-acceptance.json`绑定归档、源码、三份逐次报告。

1. installed-v1采用第19动作：一次作者注入的读取失败后，旧结果与保存入口都撤下。之后root误用`#query`，实际输入框是`#question`；结束checkpoint又误读不支持的notes表，保留失败说明，不能称v1完整成功。
2. installed-v2采用第37、48、67动作及实际checkpoint：跨到B后问题为空、top_k=3、历史只有B的一条、A的未知请求不显示；返回A可用原ID重取，前后均4个相同attempt，原top_k=5未变；实际复制按钮与Control+V粘贴得到580 B和原SHA。BOM检查仅把artifact响应替换成保存的N38原字节，未重新运行模型或N38网络场景。后续保存扩展因root没有等到正确导航状态、又让外部恢复与已排队的close交错而失败，9个失败命令和外部恢复日志保留。名为saved-b-revision-2的checkpoint实际仍revision1，不能靠文件名宣称成功。
3. installed-v3将这项保存检查改为单控制器顺序执行，每步等待实际前置状态。40个浏览器命令均exit0，A→B编辑后真实保存，回执和读回均为B笔记revision2，draft/annotation归属在driver中明确断言；最终3个attempt、1份笔记。v2/v3均确认HTTP及scheduler线程关闭，临时环境清理完成。

v2的失败扩展没有改产品源码；v3不是为了抹去失败而覆盖原目录。原始日志、失败截图和通过截图共存。root亲看关键通过截图，包括B编辑桌面/窄屏、BOM提示与复制、失败选择后的空结果、v3修订2回执。这里是定点安装验收，不扩写为所有网络竞争、所有平台或原120案例重新通过。

## 正文与冻结边界

`npm run build` exit0，VitePress构建161.94秒，225内容+7导航；只有既有chunk-size提示。复用已活跃的127.0.0.1:4295预览，未公开部署。两处改动正文在1440×1000、390×844下根宽1425/375且无横溢，29/75处公式均有正尺寸；root亲看四张段落截图。

修改的Toolformer显示式在窄屏为327/421px容器，真实ArrowRight移动0→94并有焦点，最终分母3可见。最初附加键盘助手误选另一处含0.25的公式，记录不用于本次公式验收；按`u_t`与`w_t`精确定位后的证据另存。首次重开浏览器用匿名捕获管道导致助手timeout，也保留说明；正确重开使用文件句柄。所有本批owned浏览器最终关闭，原书站预览保留。

原Lab94/95/96冻结清单63/109/147项由root重算全部匹配；原独立报告、上游快照、旧参考结果未改。原论文权重页图及文字已核；新增唯一Datawhale全文0，模型/真实tokenizer调用0，无GPU费用。

全书17方向、模型家族/论文带读、相关教程真实通读与最终公开仍待。Goal保持active；下步继续1601图像输入合同和Lab97原创设计。
