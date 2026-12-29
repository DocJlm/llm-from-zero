# 第十六编前三项实验的读者包复跑

2026-12-30，从私有作者库 `e69af488fd279aabfb754b76b01ba0d296512c6b` 直接读 vision-alignment.zip。当前包 3,785,619 字节，747 个唯一成员，摘要 `1c20cec1264776f8ce3579aea95924634ea952dfd0f18b4869dbd81dc2cf5fb4`，与下载清单相符。包内 START.txt 和较早的 part16-reader-check.json 指向路径修订前版本。这次按当前 ZIP 内保存的文件作比较。

[程序](./part16-vision-replay-20261230.py)使用 Python 3.13.7、Pillow 12.3.0、NumPy 2.3.5。把读者包的程序与所需输入放在临时目录，按 START.txt 运行，用压缩包中的历史结果逐件核对，退出时释放。各命令在子进程执行，未下载或加载预训练权重。见[版本、产物与分数](./part16-vision-replay-20261230.json)。

| 实验 | 记录版本 | 产生结果 | 按预期拒绝 | 附加检查 | 非总报告产物逐字节相同 |
| --- | --- | ---: | ---: | ---: | ---: |
| Lab97 | reference-v1，含预期修订 v2 | 31 | 13 | 7 | 189 / 190 |
| Lab98 | reference-v1 | 43 | 20 | 121 | 231 / 232 |
| Lab99 | development-v1 | 33 | 32 | 116 | 118 / 118 |

172 条路线符合作者合同。两套产物先逐件核各自清单、字节数与摘要。Lab97 N01 的错误保持在识别阶段，状态为 invalid_image。仅在确认 Pillow 异常的完整固定格式后，忽略 BytesIO 实例地址。Lab98 的故障注入按设计触发 projection 阶段的 RuntimeError。仅去掉两处 pipeline.py 和三处 unittest/mock.py 的本地目录前缀，保留文件名、行号、堆栈正文、异常类型和原因。两处差异都由首次严格比较发现。总报告另核，略去实际时间和平台名，Lab99 单独核阶段顺序、计数与报告本身的清单行。

随后调用读者包自带的 part16-score-check.py，从原来保存的图文向量复算。当前 12 图、6 句的固定小样本上，两个模型的图找文首位命中都是 12/12。文找图取前二，查询命中都是 6/6，正对覆盖分别为 CLIP 9/12、SigLIP 12/12。重新计算分数与原记录的最大绝对差分别约 1.24e-5、5.44e-6。这些是固定记录的复算，未做模型前向或普遍能力比较。逐课目标和页面另核。

```powershell
python -B -X utf8 research/first-edition-review/part16-vision-replay-20261230.py
```
