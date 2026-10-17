# 1612正式长文页面的本地验收

2026-10-17。对象为正式`image-diffusion.md`，不是之前的独立组件预览。初次正式源168249B/SHA74ae489a67ee6437e33107b82f35de8794a3ff2fa35fcd7eb9c8a8057fb63e70；f56a37静态609公式/129显示式、23表、38来源通过。用Playwright CLI隔离会话`diffusion1612full`，本地端口4182，无公开部署。

## 初次正式构建和通过的范围

4fe343启动session85776；bda4c8确认exit0，日志`output/playwright/diffusion1612-formal/build.log`记录275.83秒、237内容+7导航，既有500kB chunk提示保留。原始构建与后续修补构建分别保存。

| 检查 | 实际结果与工具证据 |
| --- | --- |
| 页面加载 | init.js/init.json，289c4f启动、e10c83完成；七模式全部加载，页面/控制台/请求/HTTP错误为空 |
| 完整排版 | layout.js/layout-attempt1.json，1ffde5启动、47b153完成、405ee7读取报告：桌面1440×1000和手机390×844根宽不溢出；七组件均在容器内且label可定位；六答案真实点击展开后609公式/129显示式均有正尺寸，无重复ID |
| 手机横移 | 同一报告实际逐一聚焦并按右箭头，75个超宽公式/表格/组件内部条目发生scrollLeft变化；不是仅检查overflow CSS |
| 交互在长文中工作 | c44ec7/ae46da九项：七模式各一次输入/预设操作，完整记录复制，以及七复位动作；有限给定值响应正确，无网络/模型运行 |
| 阅读工具 | baaabd启动、9fd9ef完成、021f0f报告：手机22px字号不撑宽，收藏刷新仍在，保存并恢复scrollY20000，进度控件Enter回顶，1611上下节往返及新增related回链、Lab108链接目标正确 |
| 本地全文搜索 | eb0a4b启动、336cbd完成、4b7126报告：完整标题16条命中；新正文“窗口开始前”变为唯一6.4命中，确认结果集已变化后点击，标题落在视口top134.375；不能拿旧标题结果假装新关键词检索完成 |

所有报告初始至以上步骤的页面、console warning/error、失败请求及HTTP>=400集合均为空。工具snapshot输出非常大，初次文本读取被截断；实际只定点阅读控件/导航行，未声称全无障碍快照通读。源文的全章复读另见course-root-review-v1。

## 实际截图查看

已看20张：layout的12张（top桌面/手机、桌面posterior/sampler、手机forward/decoder/unet/evaluation/resources、余弦公式、答案6、暗色resources）；reading的手机22px和真实页顶2张；搜索标题/正文/定位3张；手机outline/section8及失败后的sidebar3张。

手机公式和内部宽表在容器内横向滚动，裁出视口的部分不作为全公式截图；其键盘可达性由实际75条移动检查支持。各widget截图是实际视口，不声称一张图已包含其全部高度。真实页顶截图另列mobile-page-top，避免把定位到h1后的视口当成整个页面顶部。

## 手机同页目录问题与最终修补验收

d2ee5f启动的mobile-navigation.js在章节8目录跳转后，再点侧栏当前章节，目录未收起；92a35b/d8b98f保留30秒等待超时的原报告。017868及截图确认地址已回到无hash的当前页，而目录aria-expanded仍true，不是测试字符串拼错。章节8标题跳转本身成功，top124.46875。

定点读锁定VitePress2.0.0-alpha.16的Layout.vue、composables/layout.js与sidebar.js：默认只watch route.path关闭目录，同路径去hash不会触发。源码见2efb9f/ca1082，公开theme导出与包exports见f924db；未改node_modules。

在本项目Layout.vue复用该锁定版本的useSidebarControl。只处理侧栏内、无修饰键、主键、自窗口、相同origin/path/query的链接，保留路由原动作，补close；键盘触发后将焦点还给目录按钮并禁止焦点滚动。不同页面仍由原watch处理；Ctrl/Meta/Shift/Alt、下载和新窗口不拦截。内部composable依赖在注释中明确，升级VitePress时需复查。

5fc7e8启动最终构建session55623，日志build-final.log。后续应只做这个修补需要的同页鼠标/键盘、不同页往返和长文基本回归，再记录最终状态；不能把第一次失败删除或直接写成通过。

4e3670最终构建exit0，307.57秒；6e9857启动最终导航、7d4b93完成，a38600报告九项通过：同页鼠标、同页Enter并返焦、跨页往返、从锚点同页回顶时关闭、交互和收藏不受影响、两尺寸的七模式/609公式/129显示式与根宽、桌面侧栏保持。未改变原失败报告。Ctrl/新窗口等分支本次只作实现检查，不声称浏览器已逐项操作。

修补截图mobile-sidebar-fixed.png是在aria状态改变后立即取得，实际查看时仍处于CSS关闭动画，不能当稳定关闭画面。a2c050/3da393已关第一浏览器/核PID28468停止预览后，为补视觉证据重新启本地预览（确认原进程已终止），会话diffusion1612final。第一探针83b813因遮罩已移除却调用getComputedStyle(null)失败，原脚本/日志保留；这个失败是检查脚本错误。v2等待侧栏实际right<=0和遮罩不存在/透明后截图，25a021/e94cb3成功：aria-expanded=false、right=0、遮罩节点已移除、根宽390，无错误。稳定图stable-mobile-sidebar-fixed.png已实际查看；网页源码未再改，无第三次构建。

合计22截图实际看：原20张、新动画中截图、稳定图。原缺陷图与动画中图不算最终稳定视觉结果。314010关闭最终浏览器，c536f0核身份后停PID3748，45c3f4预览会话exit1是主动停止。两次预览和浏览器均已收尾，见shutdown.json。正式本章的限定本地验收完成；不据此声称全站每页、完整模型或整书均已验收。a4e7d5确认PRIVATE/main。
