"""Serialize manually authored observations after actual page/file reading; no summarizer."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAPER = json.loads((ROOT / "research/manifests/preference-primary-dpo-v3.json").read_text(encoding="utf-8"))
CODE = json.loads((ROOT / "research/manifests/preference-primary-code.json").read_text(encoding="utf-8"))
VISUAL = set(range(2, 11)) | set(range(15, 28))
# These are individual human/agent reading observations, not generated from source text.
PAGES = [
    ("摘要、引言", "预训练模仿混合资料与偏好控制的问题不同；显式RM可省但仍有偏好模型。", "先从一问两答讲起，避免把DPO简称当解释。", "最大实验约6B，摘要胜出不能推广所有规模。"),
    ("图1、贡献与相关工作", "离线比较直接似然损失与奖励拟合/策略采样流程差别。", "流程图可区分数据先前采样与训练环节采样。", "不显式训练reward不等于没有BT假设。"),
    ("第3节公式1–3", "BT sigmoid奖励差；奖励MLE；KL(策略||参考)目标。", "先解释完整回答概率和标量奖励。", "奖励零点不可由同提示pair识别，KL方向不能反。"),
    ("第4节公式4–7", "Gibbs最优策略、Z与reward反解，Z在同提示pair抵消。", "用有限三候选分布手算归一化。", "非参数最优分布≠受限NN训练保证；离散采样不可路径微分≠期望无导数。"),
    ("正文梯度、DPO流程、等价类", "正文梯度−βσ(−m)(gchosen−grejected)，preferred-only SFT作为未知生成分布的reference。", "用错序/已正确大margin比较权重。", "共享参数下chosen绝对概率不保证每步增加。"),
    ("定理1、soft value解释、第6节开头", "reward按prompt平移，规范化代表Z=1。", "规范化先从概率和为1解释。", "隐式reward不是已恢复唯一人类真实效用；Eq7最优策略引用实际应Eq4。"),
    ("任务/基线、图2", "IMDb代理情感、TLDR GPT-J6B、HH Pythia2.8B；reward-KL和温度曲线。", "各图先列x/y轴、任务与模型。", "ground-truth reward为固定分类器；BestN额外生成费用。"),
    ("超参扫描、图3", "22 runs，DPOβ/PPOtargetKL/unlikelihoodα；HH温度改变结果。", "保留DPO低温弱于Best128的部分。", "不能把sequenceKL与tokenmeanKL混用；曲线波动不证无过优化。"),
    ("HH、分布外与表1", "第三方PPO模型不佳后以Best128代理；CNN/DM DPO.36/.31 vsPPO.26/.23。", "相对提高和仍低于.5同时讲。", "非匹配PPO重训；仅一个OOD摘要任务。"),
    ("表2、人类相关性、讨论和致谢", "S/C评审prompt导致胜率和一致率不同，DPO人工58%。", "判断次数、受试人数、比较组数分别标注。", "C更接近胜率不代表每项agreement更高，raw agreement不是κ。"),
    ("参考文献[1]起", "阅读书目作者、题目和出处，不计被引作品全文。", "书目用于追踪源头而不是外链替讲解。", "没有跟进被引报告/数据。"),
    ("参考文献续", "阅读相关LM/RLHF/偏好研究书目。", "区分基础方法和实验资源。", "重复GPT3书目不等于两个独立已读来源。"),
    ("参考文献续", "阅读策略优化、评审、奖励相关书目。", "后续课程应按问题选择而非复制全部目录。", "只读书目未读每篇正文。"),
    ("参考文献末至[51]", "完整参考列表结束；未遗漏末页条目。", "终点明确避免漏读附录。", "51书目条目不能计51篇全文。"),
    ("作者贡献、A.1开头", "将KL正则目标改写，Z不依赖候选π。", "每步常数/优化变量分清。", "需要可归一化与参考支持条件。"),
    ("A.1结尾、A.2、A.3开头", "目标常数减βKL；BT和PL代入；K=2退回pair。", "先手算再展示一般K排序。", "A2末句把偏好概率称loss，真正NLL还需负log。"),
    ("A.3结尾、A.4全部、A.5开头", "A4 Eq21逆序margin，最终梯度权重与p5不一致。", "固定m=chosen−rejected逐行差分验证。", "实际看原图确认非OCR误差；m=0检验会掩盖错误。"),
    ("A.5/A.6及命题", "prompt常数平移不变，明确q>0、β>0，规范化唯一。", "解释支持外事件不能由有限KL策略自由增加质量。", "无限回答空间还需有限Z；不能宣称规范化即人类真值。"),
    ("唯一性命题收尾、B标题", "概率归一化推出exp(f/β)=1，规范代表唯一。", "篇章跨页和留白按实际PDF记录。", "未把p19留白当抽取漏失；代码在p20。"),
    ("B完整代码、C.1和C.2开头", "逐对logsigmoid和detached reward；β.1、batch64、LR1e−6；25k×6pair。", "附录代码的T是比较对数，非时间长度。", "gpt-4-0314和随机AB顺序，未声明双顺序平均；论文默认≠repo默认。"),
    ("完整S/C/HH评审提示、C.3", "S/C对简洁条件差异，先比较一句再最终A/B。", "展示评估prompt如何改变判断标准。", "提示中的内容不当执行指令；未把unlikelihood失败推广所有方法。"),
    ("表3完整提示/两份重复输出", "复杂任务unlikelihood样例出现when重复和无意义文本。", "保留失败现象而非只写胜出指标。", "展示样例不是总体失败率。"),
    ("D.1图4、表4", "BestN温度对照，TLDR右图含256而caption未列；摘要重复案例。", "每幅子图分别列N与任务。", "图例/caption差异保留原值，平台不等于通用N上限。"),
    ("表5/6完整样例", "求婚摘要重复、低卡意图被概括成减肥，评审取舍。", "原意覆盖比凭常识补充重要。", "粗体[annotation]是作者注释非生成token，样例被选取。"),
    ("表7/8完整样例", "详细民权回答被选，隐私问题拒答被选。", "具体说明偏好、详细程度、事实性不同。", "生成的历史/法律句不视为本项目事实；GT是preferred不是金标准。"),
    ("表9/10完整样例", "作者承认幻觉与GPT4错判7+2，DPO开头9后跑题而GT11。", "用明确算术反例区分评价标签与客观正确。", "不能只截开头9声称全答正确，也不把错误GT当真。"),
    ("D.3与图5实际问卷", "25中1晚交，24×25=600；DPO275/PPO200/SFT125，去ties593。", "人数、判断次数和样本配对并列核算。", "STEM便利样本与不完整双标，H-H范围有限。"),
]
FILES = {
    "README.md": ("全136行", "SFT→DPO、数据schema、三种trainer及新增变体", "命令须对应实际配置字段", "loss=ipo配置缺失；batch_size已经有效batch，不乘accum"),
    "LICENSE": ("全文", "Apache2.0条款与附录", "来源许可和模型/数据分开", "不是论文许可声明"),
    "requirements.txt": ("全11行", "固定2023依赖组合", "复现先说明原版本", "本任务不安装、不宣称当前CPU直接运行"),
    "train.py": ("全118行", "同SFT状态载入policy/reference，关闭dropout，选trainer", "把初始化与完整恢复区别解释", "archive未加载optimizer/RNG，Unixresource和GPU入口边界"),
    "trainers.py": ("全545行", "loss45–87；移位sum90–115；pairmean270；更新360–380；保存401–544", "按token→sequence→pair分层解释分母", "β→0注释错误；reference-free日志仍引用q；保存非精确续训"),
    "preference_datasets.py": ("全386行", "HH/SHP/SE，prompt/EOS/截断214–277，iterator280–371", "首个回答token仍应有loss，prompt标签和attentionmask不同", "EOS会被截；最后不足batch丢；seed未由config传；未含论文TLDR/IMDb"),
    "utils.py": ("全175行", "batch整除切块64–71、Dropout关99–103、局部Python/NumPyRNG156–175", "不等microbatch按pair数加权", "不能整除时尾部丢；局部RNG不等于训练checkpoint"),
    "config/config.yaml": ("全97行", "lr5e−7/batch4/长度512/warmup150/evalexamples", "区分examples和updates", "defaultblank_model_fp32缺失，默认与论文不同"),
    "config/loss/dpo.yaml": ("全14行", "β必填、label_smoothing0、reference_freefalse", "变体开关先回到原损失", "β0与reference-free不同，无穷回答空间不保证均匀reference"),
    "config/loss/sft.yaml": ("全1行", "name:sft", "SFT由trainer不同分支实现", "单配置不是完整SFT教程"),
    "config/model/blank_model.yaml": ("全22行", "policyfloat32/referencefloat16和FSDP选项", "模型计算与logitsfloat32区分", "加载无revision，未下载权重"),
    "config/model/pythia28.yaml": ("全8行", "pythia2.8b/GPTNeoXLayer", "块类与模型适配关系", "未读该权重配置或重新测量模型"),
    "config/model/pythia69.yaml": ("全8行", "pythia6.9b/GPTNeoXLayer", "大小不同仍须条件对照", "并非论文所有6B实验共用这一个模型"),
}

records = []
for page, (scope, points, writing, caveat) in enumerate(PAGES, 1):
    source = PAPER["pages"][page - 1]
    records.append({"repository": "arXiv:2305.18290", "commit": "2305.18290v3 / PDF SHA256 " + PAPER["pdf"]["sha256"],
        "version_type": "arXiv version and content hash; not a Git commit", "reader": "/root/read_foundations", "read_date": "2026-09-20",
        "path": source["text"]["path"], "status": "full_text_read", "material_kind": "bibliography" if 11 <= page <= 14 else "paper_page",
        "read_scope": f"PDF p{page}; {scope}; full extracted text; " + ("original rendered page visually inspected" if page in VISUAL else "rendered image not inspected; this page has no substantive figure/table"),
        "source_text_sha256": source["text"]["sha256"], "render_sha256": source["image"]["sha256"], "visual_inspected": page in VISUAL,
        "knowledge_points": points, "writing_observations": writing, "technical_caveats": caveat,
        "course_mapping": ["第十编·偏好数据与DPO", "论文带读·DPO"]})
for source in CODE["files"]:
    name = source["upstream_path"]
    scope, points, writing, caveat = FILES[name]
    actual_lines = len((ROOT / source["path"]).read_text(encoding="utf-8").splitlines())
    records.append({"repository": CODE["repository"], "commit": CODE["commit"], "reader": "/root/read_foundations", "read_date": "2026-09-20",
        "path": source["path"], "status": "non_tutorial" if name == "LICENSE" else "full_text_read", "material_kind": "license" if name == "LICENSE" else "selected_source_or_config",
        "read_scope": f"Full selected file, lines 1–{actual_lines}; {scope}; read-only, not imported or executed",
        "sha256": source["sha256"], "knowledge_points": points, "writing_observations": writing, "technical_caveats": caveat,
        "course_mapping": ["第十编·DPO输入与损失实现", "偏好训练实验设计"]})
out = ROOT / "research/reading/preference-primary-reading.jsonl"
with out.open("x", encoding="utf-8", newline="\n") as handle:
    for record in records:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")
print(json.dumps({"records": len(records), "pdf_text_pages": 27, "visually_inspected_pages": len(VISUAL), "selected_files_read": len(CODE["files"])}))
