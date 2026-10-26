# Seed声音原创伴随包

用Python 3.10+标准库复算14组固定问题；没有模型、训练、音视频生成或GPU。实际检查环境另保存在运行manifest。解压进入本目录：

```powershell
python -B run.py --out outputs/my-run
python -B verify_saved.py outputs/my-run
python -B verify_saved.py reference-run
```

输出目录必须不存在；禁止-O关闭断言。每次保存mechanisms.json、mechanisms.log、summary.json和manifest.json四文件。失败保留原目录，修复后换新目录。不联网、不安装依赖、不依赖.references。

14组包含171个论文所选数值、71个图表数值的冻结夹具，另核CLASI全部20条时长及片段合计；检查TTS取舍、四帧拼接、上下文概率混合与声学筛选、MWER有限差分、领域/片段分母、严格语义提交、1250种离散SVIP判断、时长/等待平顶、KL乘数、RL消融与图表量表。它们不是模型质量、真实延迟或听评。

原PDF选定数字的出现位置、行列和原图在research/seed-audio-primary-v1已核；本包只用带出处的冻结数值，不重复声称查看了未随包分发的上游快照。来源身份见source-identities.json；它记录来源摘要，不包含来源原字节。

verify_saved.py不执行计算模块，按固定答案逐字段核结果、来源文件和输出SHA；拒绝多余/缺失字段、重复JSON键、NaN/Infinity及溢出为非有限数、错误类型和改写数据。浮点比较容差abs1e-8/rel1e-9，其他值精确。固定答案不能防止攻击者同时替换代码、答案和所有清单，需要可信仓库或包摘要作为根。

DESIGN.md给出CPU至多GPU完整增量实验：可运行A层与尚未实现/执行的B/C/D入口分开；闭源Seed内部训练细节保留未知。既有Lab105/106/143/153原件不因这个包而变成新的模型结果。
