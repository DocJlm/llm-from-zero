# Seed视觉正式接入后的续作

本批已把Seed视觉路线、Seed1.5-VL与BAGEL两篇带读接入正式目录，新增两套原创交互与Lab113独立伴随包。当前389正文+7导航是集成计数，不是整书验收结论。最终证据用`final-evidence-v2.json`，下载包用`package-v2/seed-vision-v1.zip`；旧包与先前失败/修复记录留存。新增论文/Datawhale通读信用均为0。

## 先保留两项发布前门槛

- 一次浏览器`Hydration completed but contains mismatches.`警告仍未查明原因。7相关页重载、完整reader重跑、9次追加加载以及全新浏览器3页加载未复现，不能据此写“已修复”。详`runtime-warning.md`。后续全书终验应使用带详细Vue hydration诊断的本地构建，在保存阅读设置/书签及连续SPA导航条件下定位；不得仅把警告过滤掉。
- 生产构建仍有既有大chunk提示，体积、首屏与交互加载的全书性能验收未关闭。本批没有提高警告阈值，也没有上线公开站点。

## 下一条内容主线：Seedream / SeedEdit

先读`research/model-source-inbox.json`中“Seedream与SeedEdit图像生成/编辑”的原有条目。其状态仍为官方索引及既有Hunyuan比较标签范围；本批没有把它改为已读。

已有发现入口为：

- https://seed.bytedance.com/en/blog_list/visual
- https://seed.bytedance.com/en/seedream5_0_pro

这些是上批发现的入口，不是本批新核实的发布状态。下一批先现场核官方3.0、4.x、5.0与SeedEdit关键报告/博客、版本日期及采用机制；保存来源身份与实际阅读范围。既有Hunyuan章节里的Seedream比较图不等于Seedream原报告已读，也不能算本项目模型成绩。先做既有内容/实验的有限对账，再决定必要新增专题与实验，避免重复Lab113。

Seedance、实时音频、Seed3D等条目继续保留原状态；不因为已经列出名称就计阅读，也不扩张旧音频试听授权。其他家族、17方向、Datawhale逐篇阅读与全书验收仍属总Goal。持续提交和push私有备份，完整首版验收后才公开与开启Pages。
