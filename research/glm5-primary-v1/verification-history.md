# 本批核查过程

- 原文40页文字先读，初读笔记保存在 `paper-progress-before-visual-v1.json`；随后26页原图实际核完。初始渲染记录的 `rendered_not_yet_viewed` 是当时状态，不覆盖。阅读台账写入最终范围。
- 伴随文件26项HTTP全部200；一次超长工具输出截断，未据此记全文。FP8配置712个排除项改用完整结构归组并逐项集合校验；标“完整结构差异阅读”，不称逐行通读重复数组。
- 图11的ToolCall-Badcase图例：浅色GLM4.7为60.8，深色GLM5为95.8。早期会话摘要曾误作95.8→60.8的错误率下降；原始页笔记没有采用这项错误结论。最终图核纠正：badcase是测试集名称，不是错误率定义。
- `record-reading.py` 首次因图片文件名 `view-1.png` 与实际 `view-01.png` 不同而退出1；改成两位补零。第二次40层断言退出1；核对PDF第6页和提取文字后确认印刷pattern有41字符（21 S、20 F）。保留原字符串与正文40层的差异，不删字符凑数。后续断言改核实际41项及差异状态。
- Lab131首轮160次标量反向/更新全部通过；展示新概率的 `float(z.sigmoid())` 触发requires_grad转scalar警告。保留初版脚本 `run-before-detach-display.py` 以及 `cpu-run-v1`，只改展示为 `float(z.detach().sigmoid())`。v2无此警告，结果JSON SHA与v1相同：98883f1bb898d686d24e2d49d555be5ea59bca9ae2ecc04f72eca6905c906092。
- 旧辅助文件路径 `glmv-primary-v1/validate-primary.py` 不存在；这次读取失败未当验证通过，改用本批明确检查脚本。没有运行上游slime代码、下载模型/分词器权重、创建新代理或产生收费调用。
