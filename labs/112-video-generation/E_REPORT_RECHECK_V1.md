# E报告序列化修正与限定重跑

首轮工具ac8b13执行结束于`json.dumps(... allow_nan=False)`，`TypeError: Object of type int32 is not JSON serializable`。原get_frame_indices返回的列表含NumPy整数。目录已创建，但report.json没有写成；未取得各组结果，不能把它记为九项通过。失败属于作者报告器，不能归给VBench或模型。

原规格、输入、适配和首轮脚本保持字节。`e_evaluation_report_recheck_v1.py`只通过AST为报告JSON编码器添加NumPy标量到Python标量的default，并补充修正身份；原检查函数、预期和来源定义不变。严格allow_nan=False保持，E03的预期NaN仍明确保存为字符串。因为首轮逐项结果未落盘，九项都需重跑才能验收；不重跑旧A/C/R，不下载权重。

先保存首轮失败记录与所有原输入SHA，再执行：

```powershell
python -X utf8 labs/112-video-generation/e_evaluation_report_recheck_v1.py --output labs/112-video-generation/results/e-evaluation-report-recheck-v1
```

新目录保存全部结果和原函数来源。此修正不改变分数，不测试完整指标网络或媒体解码。
