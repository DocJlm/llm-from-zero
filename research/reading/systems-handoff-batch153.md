# 第151–153批：候选来源、约束与异步接口

YingQian剩余38个P2来源完成：README、核心后端13 Python、9包入口、前端API/类型/配置及依赖。累计2465记录/600独立全文；3075下载SHA全部通过；剩635=P2 211/P3 424。P3组件、输出、图片及外部运行库仍未全清。

主要教学价值：
1. 实现明确三阶段，只有检索Agent可调用工具，客户端共用同模型。这适合解释角色、工具、底座与普通程序调度的区别。
2. 最终ID白名单确在代码检查，但白名单来源是检索Agent转写的文本，不是缓存的工具原始payload。候选自带poster时还跳过详情核对，因此最后一跳合规≠完整来源可追溯；静态可见，不假造真实模型编造结果。
3. 去重缺口：三个相同合法ID满足len(kept)3–5。自写列表/集合小例返回3项但唯一数1；未执行上游。runtime、why、overview仍有模型字段，不能说元数据全由源库校正。
4. 一次discover工具调用可内部最多四次放宽HTTP，另有首次类型缓存与详情；工具上限不是请求次数/成本上限。约束放宽只写日志、不随结果传回；is_fallback也不覆盖每一种中间降级。
5. to_thread避免直接阻塞循环，但共享Agent clear_history和工具计数仍跨请求可变；并发风险仅静态，未跑竞态。客户端abort不等于取消后端工作。
6. README用m.reason，而源码为why；第二返回值名trace_id其实状态message。参考耗时为作者说明，无我们实测。

22个Python AST（13核心+9包入口）通过，1TOML/4严格JSON解析；锁文件只读头1400字符及全JSON结构，不冒充81条包明细已通读。证据systems-yingqian-backend-static-evidence.json与systems-yingqian-front-static-evidence.json。无TMDB、LLM、前端构建、上游导入或服务运行；不扩展影视推荐主题。
