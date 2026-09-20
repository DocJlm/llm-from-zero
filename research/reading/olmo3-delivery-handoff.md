# OLMo 3/3.1 三稿与 Lab48：作者冻结交接

2026-09-20。仅改获配路径，未修改docs、共享配置、旧报告冻结包、Lab47或依赖。此批现在交由root审读/集成/私有进度备份；作者冻结后不再改动，除非收到具体返工要求。提交与push由root执行，公开与部署仍留完整首版验收后。

## 文件与目标位置

|当前完整草稿|目标正式路径|ID／order|
|---|---|---|
|research/reading/olmo3-drafts/model.md|docs/zh-cn/models/olmo-3.md|model-olmo-3／120|
|research/reading/olmo3-drafts/paper.md|docs/zh-cn/papers/olmo-3.md|paper-olmo-3／130|
|research/reading/olmo3-drafts/lab.md|docs/zh-cn/labs/olmo-rl.md|lab-olmo-rl／125|

三稿分别解释模型形成过程、数据选择/公式证据、给定轨迹的可复算代理目标；各6题详解。共同从原创学习助手情境入手，不模仿easy-vibe选题，也不重复Lab47的全投影QKnorm/z-loss/soup实验。模型稿1张Mermaid有中文accTitle/accDescr。各页已有相互链接与实际已存在先修，author静态检查通过；root可按最终顺序调整元数据。

Lab48：`labs/48-olmo-rl/{config.json,mechanisms.py,oracle.py,run.py,check_examples.py,verify_saved.py,requirements.txt,README.md}`；正式产物 `runs/2026-09-20-cpu-v1/{report.json,queue-checkpoint.json,sha256.json}`。默认无写入，显式输出仅新目录。

研究：`olmo3-delivery-plan.md`、`sources.md`、`reading.jsonl`、`record-sources.py`、`independent-review.md`、`verify.py`、`verification.json`及本交接。统一逐文件SHA在 `olmo3-delivery-freeze.json`，排除pycache；原118页报告阅读冻结包不重复纳入。

## 实际执行与结果

固定Python3.12.10、Torch2.8.0+cpu、CPU float64单线程；未导入/修改NumPy2.5.3，未下载权重/数据、未访问API或GPU。执行：

```powershell
.venv/Scripts/python.exe -X utf8 labs/48-olmo-rl/check_examples.py
.venv/Scripts/python.exe -X utf8 labs/48-olmo-rl/verify_saved.py
.venv/Scripts/python.exe -X utf8 research/reading/olmo3-delivery-verify.py
```

22项检查均通过，包含中心/单侧差分、符号剪裁、mask零梯度、冻结旧状态、1+9目标微批量、零组分母、极值/非法输入、实际JSON保存恢复、身份校验、耗尽、拒覆盖和异cwdCLI。独立标准库oracle复算保存结果与源码SHA通过；正文两块分别输出 `6 0.5` 和 `-0.06795`。三稿静态frontmatter/内链/相关ID/数学定界通过；18个details只按容器计数，答案正确性来自作者逐项核算而非计数脚本。

正确loss −0.06795，行梯度 `[0,0,0.039375,-0.14]`；错误合比−0.10675，无cap−0.16795。响应等权−0.173625，不等微批量误平均−0.6030833333333334；增加两组零优势目标并除30后−0.02265。队列连续/游标2与pending[1]恢复得到相同两批混合组。正式结果是小张量算术，绝不是语言模型训练成绩或无偏纠正证明。

另有只读子审校者Fraction复算三目标/梯度，4种批量×9断点=36个队列恢复对照，未发现算法阻断；只收紧非有限值说明，未改正式源码/结果。首次差分因错误合比落在r=.8拐点失败，保留输入、改按单侧导数检查，完整说明已写README和sources。验证器早期把数学中的方括号乘法误识别为Markdown链接，已排除数学后解析，最终实际通过。

## 来源边界和需保留的差异

原报告v2全文118页与全部图表已在前批真实通读。此次复用，不新增全文计数；本轮直接重读p7/38/45/109。另实际读固定OLMo-core必要片段、Base7B/32B与3.1配置、3.0Think模板/3.0及3.1生成配置、三份卡的明确局部。16条SHA与实际范围在reading.jsonl；未读的模型卡余部/图片、Open-Instruct源码、生产轨迹不计已读。

保留5.8T阶段边求和与报告表13的6.2T、p35末3份checkpoint与固定卡4份的差异。模型演进采用同表14 GPQA58.1→56.7，不拼表1的57.5。Table49的TIS cap2只用于32B Think和7B RL-Zero，本例group4是原创缩小；真实group8。CORE窗口接口直接核为(window_size−1,0)，缓存估算明确局部实际裁剪、batch1、65536位置、BF16、仅K/V。没有采用途中Lab47报告为正式事实。

## 尚未完成的验收

root尚需三稿独立全文/公式/18题审校、网站整合、构建、数学/Mermaid/手机/深色/搜索/导航与截图检查。本作者没有运行共享build或部署，也没有检查所有外部链接当前在线可达性。真实OLMo生产训练、GPU性能、教师生成、完整异步恢复均不在本批范围；固定队列恢复不替代这些工作。
