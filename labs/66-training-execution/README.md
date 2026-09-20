# Lab66：沿两次更新看计算和存储

状态：实现初稿，等待静态核对与首次固定执行。当前没有本实验的实测结果。此目录随写作私有备份；完成后再填写真实运行范围，不用预期数值冒充输出。

这个实验继续用Lab28的1936参数小解码器及原两条符号输入。它观察模块形状、反向保存槽、参数/梯度/Adam状态在不同阶段的变化；另设没有hook的两步对照。两臂总计4次前向、4次反向、4次AdamW更新、32个目标呈现，没有新测试集或模型质量结论。

复用的旧源文件保持原字节，由固定SHA核对。输入、CPU float64、先FP32初始化后转换、优化器条件及预期手算在 `config.json`；预设计与实际资料范围在 `research/reading/training-systems-execution-*.md`。

## 环境与运行

使用Python3.12和PyTorch2.8.0+cpu。与Lab28使用同一个固定环境即可，不升级其依赖。输出目录必须不存在：

```bash
python -B -X utf8 labs/66-training-execution/observe.py --output labs/66-training-execution/results/my-observation
```

脚本不启动CUDA、不下载权重、不读取外部数据。现阶段这条命令尚未执行；正式结果在完成固定执行及审读后交付。

## 保存的是什么

- `run-start.json`：运行前配置、来源身份与零调用计数。
- `control.json`、`observed.json`：各阶段元信息、逐步loss/logits/梯度/参数/优化器数值。观察臂另有模块边界、保存槽和unpack事件。
- `checks.json`：指定配置的形状、状态创建/保留、手算及两步数值对照。
- `execution.json`：实际尝试/完成次数和错误信息，成功时complete为true。

每步依次记录前向与loss、反向、optimizer.step、清梯度、删除logits/loss。`zero_grad(set_to_none=True)`不会清Adam矩状态；此检查点仍显式持有logits/loss，下一检查点才删除它们。

一个保存槽不必对应一份新数据。pack返回共享storage的detached对象，收集器只留元信息和packed对象的弱引用。检查点去重只覆盖当时仍能通过这些弱引用访问的存储；死掉的包装对象不证明所有别名或底层数据都已释放。保存的地址只在当前进程、同一检查点比较，不能跨运行或跨时间当成分配身份。

模块hook能读到模块输入输出；源码内部functional步骤的Q/K/V与scores形状仍需按源码推导，不能将推导值伪称hook实测。保存槽scope含model和交叉熵构图，不含backward中再创建的所有临时量。

这里没有整个进程内存、分配器峰值、GPU显存或速度测量。两臂数值相同也只说明这些输入的两次更新没有被hook改值，不能证明观察工具没有内存或时间开销。
