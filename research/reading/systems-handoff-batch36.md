# Systems reading checkpoint 36

已保存 systems-batch36-self01..03.jsonl，共20条新记录：14篇独立正文、2份Notebook全文、2份配套源码、2份按单元映射去重Notebook。累计1090条记录、392篇独立全文；2751下载文件SHA检查通过；剩余队列1928（P1=239/P2=1180/P3=509）。首版研究未完成。

## 本批范围

Gemma3：API、Ollama、Evalscope、AMD准备、Lemonade部署、LoRA正文及Notebook、GRPO正文及Notebook。
Gemma4：上述7篇正文、api.py、verify_gemma4_tutorials.py、LoRA与GRPO Notebook去重映射。

## 新增实际检查

- systems-gemma3-api-inline.webp：内嵌两份同图实际查看。SHA fbd2ff25e9de0ce8d58de7d03bcd4822c5c209b4318b50d51fc6aec98dcfc8dc；本为WebP却声明PNG。Gemma4第二payload同SHA，第一为70字节PNG占位。
- systems-gemma3-grpo-reward-audit.py/.json：自写标准库表达式审计11例，实际执行成功。没有导入/执行上游代码。证明MULTILINE+search可接受标签外垃圾，数字regex越过结束标签、丢负号/逗号/科学计数，0.0/0受惩罚。等权总分仅算术，未核固定TRL聚合行为。
- systems-gemma4-reuse-audit.json：只读逐单元source/output比较。两个Gemma4 Notebook的输出在Gemma3→Gemma4名称替换后全部相同。LoRA的2796步/3162秒/279损失行以及GRPO的A800环境和16/50步日志不作为Gemma4独立实测。

## 关键写作/技术问题

Gemma3 LoRA打印start_of_turn而训练im_start，pad当EOS。Notebook虽有get_peft_model，正文缺少。视觉q/k/v被LoRA包装但纯文本训练不一定计算其梯度，需将模块被包装与实际更新区分。GRPO日志14行生成均达768且clipped_ratio1；loss显示零不能推断无更新，固定训练库需进一步核实；后续测试和导出无保存输出。原日志中海盗题从空SOLUTION标签之后抓到1000，与自主反例一致。

Gemma4 API改为model_validator是实质改动，但CUDA_DEVICE_ID只管清理，不约束device_map auto。兼容版本范围、权重精度/设备/时延未固定验证。Mock测试重写API，未直接测试api.py，且跳过项计入通过。作者示例timestamp换算到2025-04-03，不能据称2026实测认作可靠时间记录。LoRA/GRPO文字大量沿用与改名输出，需从原始模型卡和固定实现重新核对。

## 未完成/续读

所有新增截图中的GUI、后端支持表、曲线仍待像素核查；未将作者自报性能作本次实测。Gemma4官方模型卡、Unsloth/TRL/Transformers/Ollama/Lemonade实际版本尚未固定或运行。后续从systems-queue.jsonl未读项继续（Hunyuan/InternLM等正文和代码，以及必要图片）。不需要重新读上述Gemma3/Gemma4内容。
