# 1103 / Lab59 实际执行记录

2026-09-20。制作人 `/root/rl_foundations_primary`。只新增本轮分配的 `research/gae-course-*`、`research/reading/gae-course-*` 和 `labs/59-advantage-estimators/`；没有改正式docs、旧Lab、旧研究包或Git。

## 接收与设计

完整接收的资料范围见 `gae-course-1103-outline.md`。先执行：

```text
.venv/Scripts/python.exe -B -X utf8 research/gae-primary-freeze.py --verify
```

退出0；16产物、45来源文件、28归档成员身份一致，源freeze SHA `8f6b507b8b1d42b3d4fefa664ecd2ead7cc12ab0e4bc4a06070fb11ea27a46a3`。这不是重复通读原论文的声明。

另外通过网页工具打开官方 `https://arxiv.org/abs/1506.02438v6`，核到2015-06-08首稿、2018-10-20 v6；只把该访问记作元数据核验，不作正文阅读。本轮推导与引用依照已完整接收并独立审读的原始研究包；正文原文技术细节的第一手阅读归属仍在该包台账。

设计SHA `a1563074992b374039df8ba6964ed5a167d4557e6433be2fc081c7125a8208d2` 先保存，再获root批准。padding的唯一新增固定条件也在运行前获批准，见独立 `gae-course-lab59-approval.md`。原设计没有回写结果或改未知栏。

## 第一次运行：失败原样保留

```text
.venv/Scripts/python.exe -B -X utf8 labs/59-advantage-estimators/run_lab.py --output-dir labs/59-advantage-estimators/outputs/cpu-formal-v1
```

退出1。独立oracle检查首个tree设置时发现 `1.5666666507720945` 与 `47/30` 的差距大于1e−12。原因是 `torch.where(condition, Python scalar, Python scalar)` 的结果使用默认float32；其他张量虽为float64，这个中间结果已丢精度。

`failure.json` 原样保留时间、输入、5个生成文件身份和traceback。该旧runner没有保存完整计算结果，因此不能声称失败运行的全部数组已归档。修改前把当时5个生成文件保存到v1的 `sources/`，逐个可与failure里的SHA核对。

修复只有：后继value改为显式float64张量；runner后续若失败，增加保存已经生成的partial_results。没有改任何概率、奖励、lambda、critic误差、预算或容差。未重新运行v1或覆盖其记录。

## 第二次运行：相同设计通过

```text
.venv/Scripts/python.exe -B -X utf8 labs/59-advantage-estimators/run_lab.py --output-dir labs/59-advantage-estimators/outputs/cpu-formal-v2
```

退出0。报告SHA `2b601124b150a6fa5baa60438757ba7e6cdd91144f80655f23513d6ae298308b`。44个具名机制检查；72条完整tree路径；16个IID理论有序路径对；6种两步边界；固定拼接与错误对照；1个批准的padding补充。单次执行3个backward（八轨迹actor1次、共享参数2次）；两次完整尝试合计6个backward，0次SGD/0次critic拟合。没有随机采样或搜索。

三个差分坐标最大绝对误差 `2.920391706240366e-11`，阈值2e−8。报告记录的环境为Python3.12.10、PyTorch2.8.0+cpu，CPU float64单线程。没有记录/推断大模型训练时间或硬件成本。

随后运行保存结果验证：

```text
.venv/Scripts/python.exe -B -X utf8 labs/59-advantage-estimators/verify_saved.py labs/59-advantage-estimators/outputs/cpu-formal-v2
```

退出0，44项与原保存结果完全一致。验证器只用标准库，不导入PyTorch、不给参数做新反向传播，也不产生训练更新。

## 正文代码与表达核查

完整候选 `gae-course-1103.md`，37,758字节，ID `course-baselines-values-advantages`，order1103。候选SHA `12099757734b99486409d21e7350ea56e9232a92e97ad587fa3dab4b3e0df42b`。

```text
.venv/Scripts/python.exe -B -X utf8 research/gae-course-chapter-check.py --output research/reading/gae-course-chapter-check.json
node research/gae-course-math-check.mjs research/reading/gae-course-math-check.json
```

二者均退出0。2个完整Python块分别在新进程执行：边界代码输出 `[[1.03,1.5],[3.622,5.1]]`；共享参数代码的额外导数与 `log P(A)` 都为−1.3862943611198908。章节代码重放单独增加2个共享参数backward，仍0优化步骤，不计作新的机制设置。17项正文数值转录/练习数/命令检查通过；9行均值方差表逐行与正式报告格式化数值一致。

数学与元数据检查：188个公式严格KaTeX解析及整文渲染一致，6个详细答案块，前置ID/标题/链接、related ID和先修DAG通过。此检查不等同数学正确性的独立审读，也不等同浏览器/网站验收。当前只映射建议最终URL `/zh-cn/course/11-reinforcement/baselines-values-advantages`，没有写入正式docs。

## 仍需根代理接收的事项

这是完整作者候选与有限机制实验，不是已独立验收的正式章节。root接收后安排独立数学/教学审读、正式目录和网站连接、构建与浏览器检查，并按用户要求私有备份。本轮不扩展完整PPO/GAE训练、不追所有变长token/环境API，也不重新解释未确认的历史论文配置。
