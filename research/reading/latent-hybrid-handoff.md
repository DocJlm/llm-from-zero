# 905/906 与 Lab44 冻结交接

2026-09-20。本批作者完整制作、来源范围核对和CPU验证完成。下列路径交回root；不再自行修改，不包含正式docs、构建、图或浏览器验收。

## 两篇正文

- `research/reading/latent-hybrid-drafts/latent-attention.md` → `docs/zh-cn/course/09-modern-architectures/latent-attention.md`；id `course-latent-attention`，order905；SHA256 `94c8c515baf58b6e5beb61d52d9a2dde0c51a78b789e1b4b00b37406d2b54fb9`。
- `research/reading/latent-hybrid-drafts/hybrid-attention.md` → 同目录 `hybrid-attention.md`；id `course-hybrid-attention`，order906；SHA256 `73925d0ca5da51febf5086416545c5c7a6e8d98328a27080c93e0b0859e58563`。

每篇6题details完整解答，12题均人工复算；容器计数不代替答案正确性。6个独立Python块逐个在临时目录运行并精确比较输出。KaTeX静态解析105+63=168式，元数据、先修ID、正文内链通过。课程不是家族专题拼接：905从三维向量推导MLA三路等价条件，906从七位置推导多层可达和缓存裁剪，再回链具体模型例子。

## Lab44 与正式报告

目录 `labs/44-latent-hybrid/` 含 `common.py`、`latent.py`、`hybrid.py`、`run.py`、`scalar_oracle.py`、`verify_saved.py`、`check_examples.py`、`config.json`、`requirements.txt`、README及一次正式运行。

正式报告：`labs/44-latent-hybrid/runs/2026-09-20-cpu-v1/report.json`，SHA256 `9447a01b101d33891843dbfd8abae0d5b09868b21a7118a75331c671d319c689`。它记录当时7个Python源文件SHA，不含README/requirements作为运行参数；完整交付manifest另覆盖全部文件。

固定CPU/Python3.12.10/Torch2.8.0+cpu/float64/单线程；不使用NumPy、不改共享环境。MLA B2/T7/d6/H2/r3/dc2/dr2/dv2、seed20260920、gain[1.1,.8,1.2]、129参数。全部X/W保存在报告。三路前向/概率、整段/3+2+1+1/逐token核对；sum(output²)目标下全部参数及输入梯度保留，无detach组合矩阵。独立标量前向最大1.665e−16，保存解析梯度跨路径最大1.776e−15，5项中心差分最大7.246e−11。

hybrid B1/T7/d4/一头/dk=dv2/w3：LL/GL/LG/GG/LLL五组单文档，另两组文档隔离/仅global泄漏GL，共7组。全部多层输出由独立列表oracle复算，最大1.110e−16，21项选定输入差分最大1.417e−10；禁止路径导数0。`input_gradient`是sum输出通道对输入，不是逐输出通道完整Jacobian。

真实缓存：MLA共享c/rotary560字节；1344/1120为替代展开布局的条件预算。hybrid两层LL/GL或LG/GG紧凑storage192/320/448，full策略两层均448。均只含这些K/V tensor存储，不是进程峰值、优化器或GPU。norm反例值/梯度、sink手算5/3与导数−5/6、Gemma规则启发的25层来源映射均另存。

**应保留的失败边界**：初次提前裁剪负例测试发现原输入V1/V2/V3恰相同，错误预裁剪输出差为0。原五架构输入不变；明确另加input[0,1,0]+=0.1探针，错误误差0.0016638874460438435且第二查询仍0。正式报告`early_eviction`保存两份完整输入/正确/错误结果，正文及README解释，不抹去这次检查失败。

## 复验命令

```bash
.venv/Scripts/python.exe -X utf8 labs/44-latent-hybrid/check_examples.py
.venv/Scripts/python.exe -X utf8 labs/44-latent-hybrid/verify_saved.py
.venv/Scripts/python.exe -X utf8 research/reading/latent-hybrid-verify-docs.py
node research/reading/latent-hybrid-math-check.mjs
```

31组检查包括跨所有参数梯度、位置/形状/非有限、图/文档/窗口边界、真实storage、sink、RNG、异cwd与保存拒覆盖。正文验证器内部从不同cwd重跑检查/独立验证。已保存 `latent-hybrid-validation.json`、`latent-hybrid-static-validation.json`；不带`--output`不会覆盖记录。新正式运行须选新目录，旧报告的SHA不得随新源码改写。

## 资料、许可与未完成范围

`latent-hybrid-primary.md`解释本轮复用/实际回读；`latent-hybrid-sources.json`锁9个来源文件SHA，冻结前已逐一复验。`latent-hybrid-reading.jsonl`9条均为partial：DeepSeek-V3原p7–8/MLA与RMSNorm、MiMo-V2 p6–8与图、gpt-oss attention/cache所选段落、Gemma历史forward/cache与Gemma3n TextAttention/sliding cache。旧全报告记录按作者/协作范围原样保留，没有新增整篇已读计数。

原创Lab未复制上游实现、权重或图；参考PDF和快照不在交付包。没有新训练、API、GPU、完整Gemma3n深度共享前向或真实语言任务性能结论。尚未进行root独立内容/代码审校、正式docs集成、移动端和网站验收。后续现代架构章节不在本次完成范围，等待具体分配，不提前创建占位。

完整文件SHA见 `latent-hybrid-delivery-sha.json`（包含本交接、排除清单自身与pycache）。903/904和所有旧包保持不动；root已记录的旧包集成修改不纳入本批重新冻结。
