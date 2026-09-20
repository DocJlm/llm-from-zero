# 909 / Lab50 作者冻结交接

2026-09-20，`/root/read_foundations`。任务已完成作者制作与验证，等待root独立技术/编辑审读及网站验收。未写docs，未改共享索引/依赖/旧冻结包，未commit/push。Lab49保持不变。

## 交付路径

- 草稿 `research/reading/linear-state-drafts/linear-attention-and-state.md`，`course-linear-attention-state`，order909，目标 `docs/zh-cn/course/09-modern-architectures/linear-attention-and-state.md`。一篇完整正文、6题详解、1个UT深入折叠、3个独立Python块。
- `labs/50-linear-state/`：主程序、独立标准库oracle、行为检查、独立保存验证器、固定fixture/依赖、README及真实运行输出。
- 正式数据为 `labs/50-linear-state/runs/cpu-fixed-v2/`；v1及其原程序逐字节副本只作历史追溯，未覆盖。
- 设计 `linear-state-lab-design.md`、来源说明 `linear-state-lab-sources.md`、21条精确来源身份/阅读记录 `linear-state-lab-source-records.jsonl`。
- `research/linear-state-lab-validate-draft.py`、`-validate-math.mjs`、`-source-records.py`、`-freeze.py`；作者验证记录 `linear-state-lab-validation.json`是早期v1，其后 `linear-state-lab-validation-final.json`为最终v2。
- 最终逐文件清单为 `research/reading/linear-state-lab-freeze.json`，不将freeze自身纳入循环SHA。

## 当前关键身份

- 当前主程序SHA256：`f2d25060b7a6f394d6bdd0f5dc176752744a2e6e5e5519d15fabea04cd334ae6`。
- 当前正式report SHA256：`e4940ff1a8b0f46d67136f864efbcd133c769743a1224be51476d421df386e18`。
- 历史主程序SHA256：`4943057e6948565ed0490abd35794861d6824d733762399d32647eee9ff5b226`，保存在v1的program-used.py，与原报告字段逐字节核对。
- v1→v2只移除KDA无用全零z状态；两个版本的全部线性条件、KDA输出/loss/梯度/12个方法分块结果逐项完全相同。fixture未改。

## 实际检查

19组行为检查通过，不以测试条目数代替覆盖说明：

1. 三步手算S/z/输出；独立标准库Fraction精确得到 `2,0,1 / 6/7,12/7,1 / 5/6,19/12,4/3`。
2. 4个归一化条件（两映射×两epsilon），显式前缀、递推、标准库逐元素、4种分块、全部Q/K/V梯度。
3. 未归一化分子的前向/逆向累计adjoint与自动求导最大差1.776e-15，正文明确该算法没有代替分母链式法则。
4. KDA误差修正/矩阵转移/UT，四种分块含尾块、doc切换、padding洞、非零初态及重置；全部raw q/k/v/beta/logalpha/初态梯度核对，最大差1.11e-16。
5. 独立标准库468坐标中心差分：正特征误差≤1.78e-10；KDA≤1.86e-11；ELU≤1.375e-8。ELU零点C1非C2的误差与初次统一阈值失败保留，固定h1e-6/输入不变，仅ELU阈值2e-8。代数等价容差仍2e-12。
6. 全输出通道Jacobian：线性2694条、KDA误差式/UT各3828条禁路径全0；合法路径非零。覆盖q/k/v及KDA beta/logalpha；初态全梯度/差分另核。
7. beta0、单位键beta1覆盖/正交保持、alpha1 Delta、标量遗忘及非标量调序反例（差0.504），下溢负例。
8. 真实临时目录3+加载+3对连续6输出/状态相同；身份/元数据错误拒绝；异cwd可运行；默认不写；新目录拒覆盖。独立验证器重算保存的两个前缀状态、最终状态、输出、探针loss与梯度，不导入主程序或Torch。

正文3块独立新进程执行通过，5条本地链接存在；KaTeX32块公式+141行内=173处通过。6道答案已逐项作者核算；7个details容器包括UT深入段，脚本计数不等于答案正确性证明。尚未运行全站构建/浏览器/手机检查。

## 阅读真实范围

本轮新直接复读经典论文物理页3/4/5/11/12/13文字+原图；Kimi页3/4/25/27原图（3由图读全文，4/25/27另读文字）；固定FLA naive.py两函数全文。root的17页全报告/7源文件记录及旧Kimi全文记录以协作来源复用，没有改记成作者新通读。21条来源记录含PDF身份、页面/图/代码SHA、协作笔记和部分旧证据脚本范围；hash不是全文阅读证明。

## 可复验命令

在仓库根目录：

```powershell
.venv/Scripts/python.exe -X utf8 labs/50-linear-state/check_examples.py
.venv/Scripts/python.exe -X utf8 labs/50-linear-state/verify_saved.py
.venv/Scripts/python.exe -X utf8 research/linear-state-lab-validate-draft.py
& 'C:/Program Files/nodejs/node.exe' research/linear-state-lab-validate-math.mjs
```

默认不覆盖正式数据。需新保存结果，`linear_state.py --output-dir <新的路径>`；fixture相对于脚本目录，不依赖cwd。来源和fixture SHA与当前程序绑定，报告没有把自身SHA写回自身。

## 整合时应保留的边界

磁盘恢复只保前向状态/后续输出，不保旧反向图；内存分块另保梯度。标量alpha可交换的是两个线性状态算子，写入加项固定，不是任意调换完整含写入的更新。新文档清零前后顺序、padding不增加有效计数、写入区间i+1..r均已落实。

本章不含完整Kimi层/模型、短卷积/输出门、权重训练、语言质量、GPU性能或生产长上下文稳定性。状态64/48字节只计C2M3 float64单头核心，批次两个成员128/96，不等于整模型/训练内存。UT只在温和logalpha中验证。无新的待核阻塞技术结论；root整合审读和网页验收仍未完成。
