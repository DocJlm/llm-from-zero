# 一次未复现的hydration警告

`browser-runtime-final-v2.log`聚合到一次`Hydration completed but contains mismatches.`。原会话跨越本批三次生产构建；旧记录只保存错误文本，没有当时路由，不能证明是构建切换、书签恢复、异步组件或其他原因。没有用猜测替代定位。

补充检查均已真实执行：

1. `browser-hydration-diagnostic-v1.json`逐个整页加载三新页、实验页、两课程页和我的阅读，共7路由，错误/警告为空。
2. `browser-detailed-audit-v1.log`增加带时间/路由的监听后，`browser-reader-v3.json`重复搜索、复制、下载、3互链、4锚点、移动目录和收藏入口；`browser-detailed-result-v1.json`新增事件为空。
3. `browser-runtime-followup-v1.json`三新页各再整页加载3次，共9次，新增事件为空；原始一次警告仍保留，明确`historical_warning_resolved:false`。
4. 设计文字澄清、独立包更新后，关闭原浏览器并重新建立会话；`browser-package-final-v1.json`的三新页与下载检查无错误/警告。没有据此清除历史问题。

本批功能/数值/视觉检查通过，运行时发布门槛保留。全书公开前须以详细hydration诊断与连续导航/阅读设置条件复查；若可复现，修正文档结构或状态初始化并回归。如果最终判断是测试环境切换，应提供可验证原因。不能以屏蔽日志、`data-allow-mismatch`或把该文本加入通用白名单来代替原因核查。

独立包下载触发的`net::ERR_ABORTED`仅在确认为固定ZIP URL且下载成功、四份文件与HTTP SHA一致时解释为浏览器下载行为；其他请求失败没有被忽略。
