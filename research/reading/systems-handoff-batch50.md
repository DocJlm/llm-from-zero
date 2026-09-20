# Systems reading checkpoint 50

新增19：Index四正文和完整24cell NB；MLX全部14文件（一正文、二完整NB、二原图、配套代码/README/配置）。累计1395记录/530独立全文；2840下载SHA通过；剩1692，P1=75/P2=1118/P3=499。记录systems-batch50-self01/02.jsonl。

对资源、推理、微调章节的价值：
- Index NB实际LoRA可训11,575,296/all2,184,394,752；699step725.0242秒，作者训练loss2.96233168/epoch3。MD错下载DeepSeek路径且无adapter注入，NB有注入；24cell完整和69loss行已读。pad/unk同0而eos2，训练尾端写unk不是EOS。父母身份反复输出不能作质量验证。
- Index NB138段警告是两条字符串各69次，已按块精确重建并断言等值后阅读唯一内容，证据systems-index-warning-repeat-evidence.json，未用去重略过其他日志。
- Apple对照MLX是4bit/含think/25prompt；TF是FP32 CPU/关闭think/29prompt。MLX从解码文本重新分词计数，TF按生成ID；MLX allocator峰值与TF生成后RSS不同。不能把两列数字直接归因框架或统一内存优势。
- NB与截图也不是同次运行。MLX NB173token15.59秒11.1tps/8.58 vs图256token3.70秒69.3tps/4.40；图最终答案中途截断。TF NB15.10秒1.6tps/28.44 vs图16.04秒1.5tps/28.41。原链接基准脚本缺失，现存NB依赖mlx-lm0.30.2与requirements0.31.1不同。
- 双后端代码说明TF整段generate后yield一次不是真正逐token流；跨家族硬编码Qwen EOS；模型切换先加载新权重再替换旧引用可能短时两份内存。这些为静态代码观察，没做模型运行或峰值实测。
- MLX清单中社区转换、小模型名字不能直接视作官方家族版本；模型出现在配置里不证明能装进指定设备，也不证明文本后端支持其多模态输入。

仅阅读和数据验证；无上游执行/API/GPU，不改网站。继续剩余设备与模型正文；外部未固定库、原图和其余源码缺口仍明确保留。
