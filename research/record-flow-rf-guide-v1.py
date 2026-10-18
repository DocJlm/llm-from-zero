"""Record human reading already completed in this goal turn; never infer reading from acquisition."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "research/reading/multimodal-flow-rf-guide-v1-ledger.json"
assert not OUT.exists()


def ident(path):
    b = (ROOT / path).read_bytes()
    return {"path": path, "bytes": len(b), "sha256": hashlib.sha256(b).hexdigest()}


rf = """1|两个任意边缘分布的传输问题；成本与生成质量分别定义。
2|从随机线性插值到只依赖当前状态的速度；训练不需要解ODE。
3|Figure1比较少步与多步和蒸馏；挑选的猫图/人猫转换不是统计测量。
4|式1监督为端点差；引言把FID4.85与recall0.51并列，详细表分别对应2RF/3RF。
5|不相交是同一时间且ODE唯一解条件下；新递增逆向时钟应为-v(1-r,y)，原文显示式漏时间反转。
6|Algorithm1先拟合再取ODE新端点；保持单时刻边缘，不保持原配对。
7|straight要求恒速，S是速度对整段位移的偏离；核宽度0.1的玩具图不算本项目结果。
8|min_k S界而非每轮单调；文中承认误差积累；正密度/Lipschitz在内部区间的重要性。
9|核回归Nadaraya估计及非线性路径；非线性路径不自动继承凸成本与直化结论。条件事件排版疑点不照抄。
10|VE/VP/subVP路径与源端近似；非线性速度安排不能被线性标签代替。
11|独立高斯例子一步坍至均值；条件插值直不等于生成轨迹直。
12|rectifiable定义包括局部有界与积分ODE存在唯一解；并非任意有限网络自动满足所有定理。
13|测试函数与连续性方程导出边缘保持；凸位移成本结果依赖这些条件。
14|两次Jensen分别处理时间平均和条件平均；S、V给平方能量分解。
15|式13首行漏范数平方，与下行和c=平方范数不一致；本书重推平方恒等式。望远镜和只给min界。
16|一维单调耦合特殊；高维直线固定点不必全局OT，不相交也不等于语义保持。
17|与概率流ODE/SDE关系；保持边缘不等于保持随机轨迹联合分布。
18|score与扩散系数/时间导数需同定义核对；不复制未采用推导中的可疑符号链。
19|MLE段的KL方向排版疑点未作为本书采用结论；只保留与流似然有关的适用边界。
20|related work中的作者评价是比较论述，不推广为所有ODE优于SDE的定理。
21|讨论多模态/低维支撑时仍需边界条件；引用目录不等于已读所引论文。
22|附录算法用新教师端点做再训练；Euler与RK45的调用成本分开。
23|小网络平滑项和高维经验OT代价；主图像骨干DDPM++，不是DiT。
24|Table1保留每行模型/NFE/FID/recall：2RF蒸馏4.85/.50，3RF5.21/.51；RK45不把NFE等同步数。
25|小步改善与完整求解质量下降可以并存；外推终点稳定要与恒速程度联系。
26|Figure10实际轨迹与外推终点分开；256图是作者挑选样本，不能转成独立评价。
27|特征Jacobian加权改变欧氏损失，不自动继承先前条件均值证明；编辑噪声缩放改变分布。
28|高分辨率图像转换示例的方向/数据集限定；不把图像域结论泛化到任意语义任务。
29|domain adaptation表有Office/DomainNet任务边界；本单元不扩成相关分类算法教程。
30|参考文献页已读，引用的源论文未逐篇追读，不给二次信用。
31|参考文献含扩散/传输/生成建模工作，书目条目不算正文阅读。
32|参考文献续页；不会因相关标题进入本书就登记为原文已读。
33|参考文献续页；保留版本页范围，不据引用推断复现成功。
34|参考文献续页；相关评价或GAN工作仅为文献关系。
35|参考文献续页；没有将所有所引方法并入课程范围。
36|参考文献末段；后续技术采用仍需各自原始来源。
37|Algorithm2-4与训练细节：4M教师配对、reflow300k更新、k1感知损失，论文协议不等于当前代码默认值。
38|图像转换AdamW/EMA与训练损失选模、数据划分；仅作者协议，未下载数据执行。
39|Figure17/18潜空间插值与半径变化是选例，不构成语义连续性统计。
40|Figure19/20外推与前后向图例；理想可逆不保证有限步来回精确恢复。
41|Figure21密集翻译样例N100；已看整页，不声称逐张人工标注。"""

guide = """1|版本标题作者与摘要范围；并未据摘要认领83页全文。
2|目录定位连续路径、参数化、耦合、扩散关系，离散/流形部分未因目录而通读。
3|引言区分框架与代码，已读代码不替代整篇Guide理论阅读。
25|条件直线最小化动能上界；不自动解整体耦合的动态OT。
26|仿射路径及Theorem6充分条件含独立、正C1源、二阶矩与目标有界支撑；高斯反例采用直接解。
27|条件端点均值转换；Code5 CondOTPath名字与固定实现CondOTProbPath不一致，示例不直接复制。
28|输出目标转换保持理想条件期望，但普通MSE重加权；Code6优化器/模型变量不一致需修正才可运行。
29|scale-time变换需要时间可逆、输入缩放与链式导数；理想同终点不等于有限学习/积分相同。
30|VP/VE标签与列出的公式互换；Code7又把transformed solver覆盖成原model solver，不能原样采用。
31|score=-后验噪声均值/sigma；已看Table1图，确认score到velocity的a为正，疑似OCR负号不成立，不列为勘误。
32|批内指派保持有限两端集合；步骤3把第二端点写成X0的排版疑点应按上下文X1解释；不认领Multisample原文通读。
33|额外条件y与CFM中的端点条件区别；训练时条件信息的来源与目标要对齐。
34|CFG速度=(1-w)无条件+w有条件；引导后终分布不能只凭点态score恒等式宣称已知。
71|生成时钟t与加噪时钟r不同；线性漂移SDE产生条件高斯但源端常只是近似。
72|噪声CM第一行混合系数与本节定义次序不一致；采用前文一致的alpha*data+sigma*noise自行推导。
73|概率流ODE半score系数与时钟导数；额外Langevin漂移和扩散在密度方程中抵消。
74|完整时间反转的跨时刻联合要求强于单时刻边缘；有限误差下仍需比较采样器。
75|非欧氏去噪模型只是概述，本书本轮不据此扩展到未读的Generator Matching主体。"""


def pages(kind, text, tools):
    rows = []
    for row in text.splitlines():
        number, observation = row.split("|", 1)
        page = int(number)
        prefix = f".references/multimodal-flow/rf-guide-v1/{kind}/page-{page:02}"
        rows.append({"page": page, "status": "text_read_and_page_image_viewed",
                     "text": ident(prefix + ".txt"), "image": ident(prefix + ".png"),
                     "observation": observation})
    return {"pages": rows, "text_tool_receipts": tools,
            "image_review": "actual view_image calls, all listed pages viewed; acquisition alone earns no credit"}


observations = {
    "README.md": "正文196行全读；三张引用图未另看；1M建议与论文4M区分；示例参数不能证明实际配对数和播种。",
    "main.py": "train/eval/reflow入口分流；此处只设置TF GPU memory growth，无显式seed播种，依赖调用不在全读范围。",
    "losses.py": "z0/data线性混合，标签data-z0，t*999；eps=.001；t0/k离散与LPIPS分支分开；reduce_mean=False是半平方和。",
    "sde_lib.py": "离线RK45 eps到1且逆向用递减网格；在线euler_ode的dt=1/N与时间网格长度.999不同；reverse参数在Euler函数未使用；LPIPS有直接.cuda。",
    "sampling.py": "Euler实际NFE=N，RK45 nfev；Euler在sigma_var=0仍构造随机张量，但乘零；未验证非零sigma_var整个分支的正确性，不扩用。",
    "run_lib_reflow.py": "EMA教师；离线整批向下取整；在线固定教师20步；学生raw checkpoint+新optimizer/EMA可被旧工作目录恢复覆盖；含终值循环；eval配对池并非独立holdout。",
    "utils.py": "保存model/optimizer/ema/step，未保存RNG；strict=False恢复不能自动证明模型键完全匹配。",
    "default_cifar10_configs.py": "batch128，n_iters1300001，seed42只是字段；默认continuous=True由RF配置改False；设备CPU回退不证明LPIPS支持CPU。",
    "cifar10_rf_gaussian_ddpmpp.py": "1RF配置continuous=False、mean=True、centered=True、EMA.999999、dropout.15。",
    "cifar10_rf_gaussian_reflow_distill_k=1.py": "离线t0+lpips，EMA.9999；继承训练长度与dropout默认，不等于论文所有设置。",
    "cifar10_rf_gaussian_reflow_distill_k=1_online.py": "在线t0+lpips，教师来源由run_lib_reflow的固定EMA决定，不从文件名推断自更新。",
    "cifar10_rf_gaussian_reflow_distill_k_g_1.py": "k默认2、L2；随机抽离散直线位置而非教师中间轨迹。",
    "cifar10_rf_gaussian_reflow_generate_data.py": "总请求10000，checkpoint/data路径仍为占位；按batch128实际9984，不执行下载和生成。",
    "cifar10_rf_gaussian_reflow_train.py": "离线uniform+l2，EMA.9999，n_iters继承1300001；不会自动变成论文300k。",
    "cifar10_rf_gaussian_reflow_train_online.py": "在线uniform+l2，省存储但每训练/评价批都额外跑教师20步；成本不只学生更新。",
}
manifest_path = "research/manifests/multimodal-flow-rf-code-v1.json"
code = json.loads((ROOT / manifest_path).read_text(encoding="utf-8"))
files = []
for item in code["files"]:
    actual = ident(item["path"])
    assert actual["sha256"] == item["sha256"]
    lines = len((ROOT / item["path"]).read_text(encoding="utf-8").splitlines())
    assert lines == item["lines"]
    files.append({**actual, "upstream_path": item["upstream_path"], "lines_read": [1, lines],
                  "status": "full_selected_text_read", "observation": observations[Path(item["path"]).name]})
assert len(files) == 15
report = {
    "recorded_at": datetime.now(timezone.utc).isoformat(),
    "scope": "manual observations after actual reading, not automatically assigned from download or file listing",
    "rf_paper": {"version": "2209.03003v1", "full_paper_text_and_images": True, "total_pages": 41,
                 **pages("rectified-flow-v1", rf, ["8c83ab", "a8877c", "5b9dc3", "12e680", "75e2f9", "f3c5ab", "c86e2b"])},
    "guide_paper": {"version": "2412.06264v1", "full_paper_text_and_images": False, "total_pages": 83,
                    "read_pages": 18, "unread_pages": [[4, 24], [35, 70], [76, 83]],
                    **pages("guide-v1", guide, ["dbb13b", "dee5bc", "aeb680", "b0521a"])},
    "code": {"repository": code["repository"], "commit": code["commit"], "files": files,
             "full_selected_text_lines": sum(x["lines_read"][1] for x in files),
             "text_tools": ["03a330", "caf9f7", "dc875f", "1ad0b6"],
             "whole_repository_read": False, "executed": False,
             "not_read": ["README three linked images", "Colab notebooks", "run_lib.py", "model definitions", "dataset/evaluation dependencies", "other high-resolution configs"]},
    "manifests": [ident("research/manifests/multimodal-flow-rf-guide-v1.json"), ident(manifest_path)],
    "limits": ["OpenReview PDF verification page was not bypassed; only arXiv v1 credited",
               "author intro web lines0-85 read, not whole website/image credit",
               "a truncated combined image/source tool response earned no credit; affected selected inputs subsequently read in separate calls",
               "RF tree has no license-named path; some selected files contain Google Research Apache2 headers, not a whole-repository license conclusion",
               "Guide fixed code license remains CC BY-NC4.0; no upstream training code copied",
               "No additional Datawhale credit; all earlier gaps remain"]}
assert len(report["rf_paper"]["pages"]) == 41
assert len(report["guide_paper"]["pages"]) == 18
OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({"output": OUT.relative_to(ROOT).as_posix(), "RF_pages": 41,
                  "Guide_pages": 18, "RF_files": len(files), "RF_lines": report["code"]["full_selected_text_lines"]}))
