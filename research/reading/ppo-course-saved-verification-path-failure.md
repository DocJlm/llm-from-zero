# 首次保存CLI检查的路径失败

2026-09-20。正式机制运行 `cpu-formal-v1` 已完成并通过32项，实际5次autograd，报告SHA `7c6b0147fcf7028bd3c34e85c9dd48b77085c0fd5a32f26e4dad647d5ddfff3b`。此后从仓库根目录传入相对输出目录执行保存验证：

`.venv/Scripts/python.exe -B -X utf8 labs/61-ppo-clipping/verify_saved.py labs/61-ppo-clipping/outputs/cpu-formal-v1`

工具输出的实际traceback末段：

```text
File "labs/61-ppo-clipping/verify_saved.py", line 18, in main
  if storage["report"]!=protocol.identity(path) or storage["counter"]!={"autograd_calls":5}:raise ValueError("Storage report identity")
File "labs/61-ppo-clipping/protocol.py", line 27, in identity
  return {"path":path.relative_to(ROOT).as_posix(),"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}
ValueError: 'labs\\61-ppo-clipping\\outputs\\cpu-formal-v1\\report.json' is not in the subpath of 'C:\\Users\\___________\\Desktop\\零基础入门大模型'
```

上文为同一堆栈的相关文件/行号及错误内容，省去了本地绝对前缀重复。原工具调用在Python命令之后还有只读Get-Content，因而外层PowerShell返回0；这不等于Python保存检查成功。这里按实际traceback记为失败。

来源和数组没有变。`protocol.verify(report)` 已走完标准库数值/身份重建；错误发生在随后用相对路径核 storage 绑定的报告身份时。`protocol.identity`要求可对绝对ROOT调用relative_to的路径，CLI未先resolve。这是读回入口路径问题，不是clip数学或保存报告内容失败。

当前不改原报告或7来源，不重新执行tensor/autograd。下一步用绝对输出目录验证同一份旧字节；相对路径入口修复要另存源码/映射与记录，不把这次失败覆盖成首次通过。
