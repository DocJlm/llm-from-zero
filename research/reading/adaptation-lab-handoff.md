# 1004 / 1005 与 Lab53 冻结交接

2026-09-20，作者 `/root/read_foundations`。本批作者正文、CPU实验和验证完成，交回root独立审校/整合。没有修改正式docs、共享配置、冻结旧研究或旧Lab；未commit/push、未部署。

## 文件与目标路径

- `research/reading/adaptation-drafts/lora-low-rank-updates.md` → `docs/zh-cn/course/10-finetuning/lora-low-rank-updates.md`（目标目录由root最终决定），id `course-lora-low-rank-updates`，order1004。
- `research/reading/adaptation-drafts/qlora-quantized-base.md` → 同编 `qlora-quantized-base.md`，id `course-qlora-quantized-base`，order1005。
- `labs/53-low-rank-adaptation/`：完整主程序、量化实现、独立scalar oracle、检查/验证器、fixture、来源、README、固定依赖与正式结果。
- `research/reading/adaptation-lab-notes.md`：真实来源身份、先设计后实验的顺序、数值与范围、12题人工核算说明。
- `research/reading/adaptation-lab-validation.json` / `adaptation-lab-math.json`：实际验证输出。
- `research/reading/adaptation-lab-first-run.json`：首次开发运行原始记录，未覆盖；正式结果另存。
- `research/adaptation-lab-validate.py` / `adaptation-lab-validate-math.mjs`：可复验作者检查。

第十编1001–1003由root制作，本批没有虚构相关ID或前置链接。1004目前回链现有Module/autograd/loss；root统一接入前三章。两章各6题details详解，共3个可独立运行Python块。页面含公式较多，特别矩阵并排式请root检查手机排版。

## 已验证的实质证据

335个连续坐标：零B、非零B、固定Dropout三组各81；两组量化底座各46。张量autograd对标准库解析梯度与中央差分，最大差分误差1.7398510410160384e−10。冻结W仍向X/前一层传播，LoRA实际更新仅B1/B2；A初始梯度为0，base参数grad=None。

3+2有效目标累计与整批梯度最大差2.78e−17；错误平均两批均值则差0.03813。eval合并一致，固定训练Dropout差0.03111。双量化分组/码本/尾项由独立Fraction/列表路径核对，误差交叉项实际为负。主网络只有一个scale的退化条件与多分组结果分开说明。量化merge两个不同起点的logits差分别0.03362和0.07451。

19组行为检查通过；新对象状态恢复、原base指纹、拒重复merge、保存新目录、拒覆盖、标签/非有限/形状/量化metadata边界通过。独立验证器不调用主量化/报告函数；外部cwd完整报告与正式JSON相同。默认stdout不创建实验输出。3正文代码块独立执行通过，162条KaTeX公式严格解析通过。12个答案另经作者逐题核算，details计数只是结构检查。

## 复验命令

```powershell
.venv/Scripts/python.exe -X utf8 labs/53-low-rank-adaptation/check_examples.py
.venv/Scripts/python.exe -X utf8 labs/53-low-rank-adaptation/verify_saved.py
.venv/Scripts/python.exe -X utf8 research/adaptation-lab-validate.py
node research/adaptation-lab-validate-math.mjs
```

正式数据路径：`labs/53-low-rank-adaptation/outputs/cpu-formal/report.json`。

- 主程序SHA256：`aa98a15f88046ae04948dc63b246ce943915deff8d7ead7ebc0905f439555781`
- 正式report SHA256：`34d5d0e39d1b059c9cd1b920de3aa6a1a7458d799596263e5c32742ef66cf00f`
- 完整交付文件/SHA见 `adaptation-lab-freeze.json`；该manifest排除自身以避免循环依赖。

## 未完成边界

等待root全文/代码独立审读、正式docs整合、搜索/导航/公式宽度/移动端验收与用户授权的私有备份。没有新增Lab或正文后续任务。

本实验不包括真实语言模型SFT、GPU/BF16质量复现、PEFT/bnb checkpoint兼容、分页优化器或速度测量、通用训练中断恢复、峰值显存。资源场景是逐矩阵条件算术，未实例化或训练；没有未报告的GPU结果。旧论文与源码阅读复用原台账，不新增虚构全文记录。
