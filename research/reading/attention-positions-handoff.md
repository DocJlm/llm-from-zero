# 903/904 + Lab43 冻结交接

2026-09-20。当前批次作者制作与验证完成，以下路径交回root，后续不自行修改。正式docs、共享构建和浏览器验收由root负责。

## 正文对应

- `research/reading/attention-positions-drafts/shared-key-values.md` → `docs/zh-cn/course/09-modern-architectures/shared-key-values.md`；id `course-shared-key-values`，order903；SHA256 `4eacc0b6a3d52f4f247c5c851d447c2008962513b3505055749e08d60ff60a1f`。
- `research/reading/attention-positions-drafts/rotary-and-long-context.md` → 同目录 `rotary-and-long-context.md`；id `course-rotary-long-context`，order904；SHA256 `e39182344d09df1f8dd71c5e5b5948d67df891df4994ee87c5b41576166dcab7`。

每章6题详解。6个Python正文块独立运行，152式KaTeX解析，元数据/prerequisite id/现存内链检查通过；相互新链接指向这对已完整落盘草稿。没有做网站构建、手机排版或图验收。

## 实验与实际结果

目录 `labs/43-attention-positions/`：config、requirements、主程序、scalar_oracle、31组checks、verify_saved、README及正式run。

- 主程序SHA256 `12ef5011fc4458586eac2ea9d3b17b90301fc37738f91691f8b5ffe42f17f831`。
- 正式输出 `runs/2026-09-20-cpu-v1/report.json` SHA256 `e8cf715818667cddbd515856b7d3fb1793a147faddb0ce7c2228d7bb69f7dc65`。
- 固定CPU float64/B2/T7/d6/Hq4/Hkv2/dk4/dv3，局部seed20260920；原始X/W全在report。
- 全长vs3+2+1+1、逐token均约2.22e-16；复制相同KV的MHA约1.11e-16；梯度全图差8.88e-16；未来输入梯度0。错误重置位置0.2215017，旧K再转0.0788683；不伪装成训练效果。
- 独立标准库逐标量oracle复算输出/概率最大差2.22e-16/5.55e-17，并复算预算、共同平移与两种数值梯度。缓存行为通过另行重跑检查，不把report差值当独立证明。
- 参数/投影/core/BF16缓存账分别保存，float64真实元素存储另解释；没有GPU速度/内存实测。默认无文件输出、新目录拒覆盖、异cwd通过。

可复验命令（仓库根目录）：

```bash
.venv/Scripts/python.exe -X utf8 labs/43-attention-positions/check_examples.py
.venv/Scripts/python.exe -X utf8 labs/43-attention-positions/verify_saved.py
.venv/Scripts/python.exe -X utf8 research/reading/attention-positions-verify-docs.py
node research/reading/attention-positions-math-check.mjs
```

不带验证器 `--output` 不覆盖冻结记录；需要另存时使用新的文件名。主程序自行运行可 `--output` 指定全新目录，不改正式run。

## 资料与局限

四篇原文完整读取48页：MQAv1 9、GQAv3 7、RoFormerv5 14、PIv2 18，附录/参考条目/实质图表均实际覆盖。`source-manifest.json`锁PDF SHA，reading.jsonl四条真实范围，四份primary具体笔记。旧RoFormerv1部分阅读保持原状态；被引论文/外链代码未自动计读。

PIv2附录A p15的反向凸性不等式与几何和问题保存在笔记和 `pi-bound-probe.py/json`，反例核算0.1224174>0.00678585；课程使用位置缩放和真实任务条件，不使用其600倍常数保证。

没有新增训练、权重、API、GPU、长度质量评价或上游代码复制。没有声称普通GQA内核最高效、缓存加载器通用或长窗口质量已验证。亚种扩展如YaRN/NTK不在本批采用范围。

完整交付文件SHA见 `attention-positions-delivery-sha.json`，包含本交接记录，排除清单自身、pycache和只读参考PDF。接下来独立新任务905/906使用latent-hybrid前缀与Lab44，当前批保持冻结。
