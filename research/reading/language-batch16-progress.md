# 第16批阅读检查点

本批实际阅读全文20项：公共project_runtime与算法60—76（53—59此前确认为元数据，72虽Reserved命名但实际有正文），另79/80。具体逐项范围在language-batch16a至16h.jsonl；未执行上游训练、服务、安装或多卡代码。Notebook文本/代码/文本输出均按单元完整阅读，SVG仍仅题注。

累计1012个路径已有记录：744全文、112去重、150非教程、6部分。当前清单545个未读（algo519、DIY26），另6部分和图表缺口仍要完成。自动库存不证明已读。

## 本批关键发现

- 69前缀cache key缺前文链，跨不同上下文可能错误复用KV；具体反例见16d记录。
- 60匹配LoRA/全量比较存在smoke模型驻留、批均值val loss、提示标签未屏蔽等比较边界。
- 66 batch只进报告未改变工作负载；68正式请求/重复配置未传运行器，G1只启动服务；69/70等共享服务清理handle/path类型问题。
- 73 AMP fallback FP16没有GradScaler，存档输出配置与源码不同；74允许offload/hybrid却未实际实现，不能从标签推定策略。
- 76在GPU单元导入旧shared runtime覆盖正文新答案，缺baseline_available使decision恒拒绝；部分OOM未排除。
- 75敏感性循环覆盖decision字典，主报告错误保存最后场景字符串；79/80只有报告字典处理而无实际分布式训练。

## 接续

先81后77/78及82—89逐份检查真实内容，继续Part02训练/RL项目与导读。然后Part03 Triton/Part04 CUDA/Part05及专题；核对docs镜像真实差异，不能从文件名判重复。DIY剩余英译与PDF/图表保留队列，base长PDF仍partial。
