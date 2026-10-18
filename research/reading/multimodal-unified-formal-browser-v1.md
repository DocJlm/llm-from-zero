# 1617与Lab113正式站点验收

2026-10-19，父b1bd7e03e0a38584b27caa487771ebbfd81324db。接收全章作者审校、正式页面、主题注册与本地生产站点整合；不代表整书已验收、独立代理审阅或公开部署。作者全文读取、技术修订与选定来源核对见multimodal-unified-course-author-review-v1.md。

## 构建与真实修复

正式页178055B/SHA7c7d1613687e76354961fab71856582ec0895aa0be0c0383b57a4ba56e9ef996，九大节、116源小节、312公式（105显示）、12表、44来源、六完整题解和六交互。候选只多一条制作状态及空行。Lab阅读页18433B/SHAc9acfb3a91c3d55956ea157421d0ffcfa1d630610fc38e26f60103c9689e423b，八节、三来源、十一命令块。目录244内容+7导航，相关/先修/目录入口齐备。

68e4a9 npm test：145通过、0失败、0跳过，1680.7433ms，退出0；中段TAP输出截断，不声称逐项人工读完。b0d3aa严格数学与静态v1通过。首轮build-v1在cfd90e退出0，213.6520104999945秒，但11497a/31d288真实生产浏览器报Hydration completed but contains mismatches。不能用build成功代替浏览器验收。

35cbb8对比实际服务端HTML与浏览器DOM：只有词表交互的完整精度JSON不同，Node Math.log(3)=1.0986122886681096，Chrome=1.0986122886681098，相关概率末位随之变化；其他五组件原始记录、标题ID和舍入显示一致。80fc40先保存原27481B组件到unified-hydration-before-v1/UnifiedMultimodalLab.vue.txt（SHA8efce1cb27ef11b7eec2a2b9d170c9bccc0c0f40a7ef420f4b18f106c88d4acf），再以mounted初始false保证首帧文本相同，onMounted后显示完整浏览器精度。未舍入导出数据、压制警告或更改计算函数。Vue官方SSR文档仅采用onMounted相关片段，不记全文通读。

v2严格静态通过，最终组件27771B/SHA8dae42b10b4c6ea1ab4105ce83f0d1244d4b79741c82bd43950cdf82437dfd48。build-v2因实际修复重新构建，退出0、199.761502999987秒；78be27读到完成summary，旧43116句柄已结束并消费，不再重启。两个build原日志均保留chunk大于500kB提示，非构建失败。没有重复已过145项测试、旧实验或六交互全部计算检查。

## 正式生产浏览器检查

隔离Chrome会话unified1617formal；本地preview4188/91632。第一次PID4436已关闭。修复后91aefb新开PID36148，2ba417 init-v2通过：9 H2、122运行时H3（含6组件）、312公式、0公式错误、13details，六模式齐全；全部错误/警告/失败请求/HTTP错误为空。以下JSON与脚本均在output/playwright/unified1617-formal，原始CLI输出同时保留。

| 真实检查 | 结果与边界 |
| --- | --- |
| search初次93ef08 | 标题搜索和锚点/课程目录可用；正文查询等待条件错误，读取到上一查询16结果。虽然脚本自报passed=true，正文搜索信用撤销，原记录保留。 |
| search-v2 7d8cb0 | 先输入无命中串并等待结果清空，再输入“夹角大于90度”；只命中7.7，点击后标题top134.40625px。课程目录单项命中及返回通过。 |
| layout 7a7cc5 | 六默认JSON、170唯一ID、0未标控件、词表键盘改0.25和2px可见焦点已过；原始剪贴板字符串比较失败。 |
| copy-diagnosis 66f059 / layout-v2 d8bb6c | 读回本检查刚写入的剪贴板，差异只有Windows CRLF与DOM LF。仅规范换行后逐字符一致，JSON解析后完整精度严格一致；没有读取用户原剪贴板。沿失败处继续，不重跑六默认组。 |
| layout-v2 d8bb6c | 390浅色与320深色下所有组件在视口内，页面宽等视口；六解答展开，答案内部80公式且0错误。题干加答案101是上一批范围，不能与80混淆。 |
| reading 9ad0ec | 390宽22px字号无溢出；收藏刷新保留；scrollY20000与保存书签及刷新恢复均准确。我的阅读收藏项点击返回和取消收藏已经执行；在页面顶部查不存在的进度控件超时，原失败保留。 |
| reading-v2 107fbb | 实际源码和DOM显示进度控件只在scrollY>0时存在。滚动后按可访问名称定位，Enter回顶部通过；1616下一节及related返回1617通过。无站点代码修改。 |
| navigation 8c4549 | Lab八节/十一代码块；移动目录当前页点击会关闭；长命令client390/scroll949、tabindex0，ArrowRight真实滚动。实验目录单项命中、Lab正文回课程通过。 |
| visual-final fcbe63 | 等待侧栏几何退出后重拍390浅色/320深色，页面无横向溢出；公式tabindex0、role group、overflow auto，ArrowRight使scrollLeft=2且focus-visible。 |
| final-state 290d6e | 重新进入Lab，等待顶部进度控件消失后截图；最终错误、警告、失败请求和HTTP错误均0。 |

书签、收藏和页面操作只发生在隔离预览会话。没有向其他人发消息，没有真实Janus/训练/GPU/DDP运行。完整B12训练与C1446请求仍not_started；本批接受完整实验设计及已说明的有限实现，不编造质量结果。

## 逐图视觉观察

共15张不同PNG实际查看。desktop-top、desktop-vocabulary清楚呈现主文和概率表；mobile-reading-settings显示22px及独立设置浮层；mobile320-dark-answer6折叠展开后正文正常，长公式局部滚动。lab-mobile-top表格正常换行，lab-mobile-command的长命令只在代码区横向滚动。

保留但不作为稳定验收图：search-body显示旧查询结果；mobile390-representation与mobile320-dark-attention拍到侧栏收起动画；lab-desktop-top刚切路由仍是旧侧栏与100%进度暂态。search-body-v2已显示唯一正文命中；两张*-stable交互图侧栏已退出、控件/像素图/深色矩阵清楚；mobile320-formula-keyboard有焦点框和局部裁切滚动；lab-desktop-top-stable显示正确实验侧栏与顶部状态。未把瞬时截图异常当产品缺陷或冒称最初图片合格。

## 结束状态

214516关闭PID36148浏览器；122f90有意Ctrl-C停止preview91632，退出1是主动停止。4753a9确认PID不存在、4188无监听、仓库PRIVATE。无待poll进程。最终验收清单research/unified-formal-acceptance-v1.json绑定实际字节；历史首轮报告及失败保留，不回写为成功。

下一步按curriculum-multimodal原表最后“给学习助手加入可回看的图像和声音证据”单元，接续证据综合项目与多模态收束；表中1614是旧规划编号，先按已细分到正式1617的实际目录确定新编号。第17编、家族、原文、Datawhale真实通读、全书验收与最终公开范围均保持，不默认运行全量模型实验。Goal继续active。
