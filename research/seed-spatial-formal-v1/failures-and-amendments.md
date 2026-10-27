# 本批失败、修正和证据采用范围

## 组件加载与跨页锚点

build-v1的页面渲染、计算与32种正文布局检查通过，但串行browser-reader-v2在跳到spatial-evaluation时发现目标停在视口下约2014px。browser-anchor-diagnostic-v1与trace-v1保留连续位置记录；首个组件高度约1840px，SSR本身含两个组件。

初版theme全局defineAsyncComponent注册在SPA导航中留下组件展开前后的布局空档。修正将两组件直接导入唯一采用它们的DA3 Markdown路由，theme/index.js恢复为父提交原字节。没有添加延时滚动或修改共享书签逻辑。初版theme和页面分别存theme-index-async-v1.js、depth-anything-3-before-local-import.md。最终生产结果须看browser-reader-v3及anchor-loading-validation.json，不以开发预览通过替代。

VitePress官方using-vue#importing-components页面支持Markdown script setup导入组件；查询时官方文档为2.0.0-alpha.21，本项目为alpha.16，因此以项目构建和浏览器实测确认兼容，不把查阅该小节记为通读整份文档。

## 浏览器自动化错误

- browser-interactions-v1用End键假定横向滚动，断言失败。原生ArrowRight实测使横向容器滚动80px，修正测试后v2通过；不更改产品键盘行为来迎合测试。
- browser-reader-v1观察返回仍在运行时，又启动detail-shots-v1，两个页面操作发生重叠。reader-v1失败，detail-shots-v1即使返回passed也排除在有效验收与实际视觉审阅之外。原日志和截图保留，不将请求中断算产品故障。
- 之后浏览器调用均等待当前exec句柄终止再启动下一操作。reader-v2暴露的锚点问题是独立的有效失败，按上节修复。
- dev第一次锚点检查发生在服务尚未就绪时，连接被拒绝。检查同一PID和端口后复用该服务，dev-v2锚点通过。该阶段审计容器包含早先下载中断、连接拒绝和一条404，整体不计为生产清洁验收；最终生产检查重新开启浏览器并建立独立审计。
- ZIP链接触发浏览器下载时，该导航出现net::ERR_ABORTED属于已记录的预期事件。只有精确匹配附件URL的此类事件允许排除；实际下载成功、HTTP200、字节/hash和每个ZIP成员仍单独核验。

## 实验设计与附件版本

package-v1/v2/v3及各reference-before-design版本保留。后续设计修订补齐既有Lab坐标与数据契约、统一采样预算，并将B3输入明确为两个真实机械止点状态，保留单状态输入不可辨识运动范围的限制。设计范围不冒充Seed3D2的实际实现。

design-v1仅因脚本要求精确短语“未实现或执行”，而正文使用“尚未执行”失败；check-design-v1.py保留，修正断言后design-v2通过。这不是训练执行或新测量。最终DESIGN采用27da196fd913e3f62a622c1c480271a818ba10a3449f007373667d47ffcd4cc8；package-v4与reference-design-v4是最终附件，前三版不作为下载交付。

13个篡改拒绝控制最近一次是controls-v2，对应的校验器与算术产物在后续仅设计修改中保持不变。最终v4另完成重新运行、来源清单更新、隔离解包与重跑。build-v1之后曾只更新最终静态ZIP并记录static-package-refresh；build-v2应直接复制最终附件，仍须通过最终下载检查。

## 不被本批关闭的事项

生产构建的大chunk提示原样保留。旧hydration告警的原因、整书性能、全书来源时效、剩余家族与Datawhale阅读和公开验收继续开放。原论文与源码不一致、未披露内部配方、完整模型效果等继续按各来源台账保留未知。
