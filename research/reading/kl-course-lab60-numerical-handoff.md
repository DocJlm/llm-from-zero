# Lab60 数值包先行备份交接

2026-09-20。数值包作者检查完成、root已读核心实现并独立调用保存验证器；完整课程编辑/独立技术审校待做。此交接允许先行私有备份，不表示1104或完整书已经验收。

## 本批已经停止修改的文件

精确路径、大小与SHA见 `research/reading/kl-course-lab60-numerical-freeze.json` 的products。范围限定为：

- `labs/60-policy-divergence/`下8文件：mechanisms.py、oracle.py、checks.py、run_lab.py、verify_saved.py、fixture.json、requirements.txt、sources.json。
- `outputs/cpu-formal-v1/{identity,report}.json`和`outputs/cpu-foreign-v1/{identity,report}.json`，共4份正式输出。
- `research/reading/kl-course-lab60-behavior-v1/`下全部28份JSON：11项调用记录、8对坏副本、1份summary。空foreign-cwd目录不是产物。
- `research/kl-course-lab60-prepare.py`、`research/kl-course-lab60-behavior.py`、本批数值freeze脚本。
- `research/reading/kl-course-approval.md`与本交接。

README与1104候选仍在编辑，**不在此数值freeze中**。没有修改设计/主fixture历史字节，没有Git操作。设计与主fixture的身份仍见已有design freeze和批准记录。

## 实际运行结果

正常cwd与foreign-cwd共两次数值运行；28项数学/协议检查每次均通过，两份完整report和identity一致。各15次autograd，共30；每次6个不同差分坐标、12次标量求值，两次共12个坐标评估/24次标量求值，独特坐标仅6个。最大差分绝对误差为 `4.660971608672071e−11`。无SGD、critic或随机抽样。

11项保存行为通过，含8类坏副本拒绝、已有目录拒覆盖且原字节不变、foreign-cwd完整结果相等与完整验证器路径通过。验证器没有autograd；未将原研究51项作为新检查，也没有任何模型质量或速度结果。

两个正式运行首轮通过，没有先失败再挑概率/seed/配方。行为测试中的非零退出是预期的拒绝测试，完整stderr已留存，不能将这些预期拒绝误报为训练失败。

## 失败保存的实际边界

root源码审读指出：`run_lab.py`异常分支目前保存错误类型、错误文本、traceback、当时autograd调用数以及此前成功写出的identity；`checks.run`如果在数学断言失败时没有返回，run层并不能拿到其全部observations。

因此原设计中“失败时保存已经形成的全部中间输出”的更强目标尚未完整实现。当前两次成功没有实际丢失失败数组，但也没有注入一次数学断言失败来验证完整中间值保存。本批不为这一边界修改已报告的8源或重跑数值；交付说明据实现收紧，不承诺未来失败可恢复全部中间数组。实验失败目录与成功报告仍明确区分。

## 校验入口

```powershell
.venv/Scripts/python.exe -B -X utf8 research/kl-course-lab60-numerical-freeze.py --verify
.venv/Scripts/python.exe -B -X utf8 labs/60-policy-divergence/verify_saved.py labs/60-policy-divergence/outputs/cpu-formal-v1
```

第一条只核文件身份；第二条用标准库公式核保存报告，不训练、不调用autograd。第二条还比较本地源码、fixture、Python/已安装Torch发行元数据与绑定身份，不能用修改报告字段的方式跨版本验证。

root另有自己的 `kl-root-lab60-intake.md`，不纳入本代理所有权或freeze；其阅读和保存验证由root单独声明。本次数值freeze输出SHA在交接消息中给出，避免自哈希循环。
