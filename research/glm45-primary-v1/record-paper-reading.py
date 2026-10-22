"""Record actually read pages/figures; this script does not itself perform semantic reading."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];C=R/'.references/glm45-primary-v1/paper-v1';O=R/'research/glm45-primary-v1'
sha=lambda b:hashlib.sha256(b).hexdigest()
notes={
1:'标题摘要与图1完整查看。榜单截至2025-07-28，非当前排名；12任务混合ARC，GLM63.2/Air59.8是汇总而非单题准确率。图中Air agent55.2/coding41.5与后表55.7/43.8不一致须保留，reasoning68.8也不等于后表AA估计67.7。',
2:'介绍及结构开头完整读。ARC三能力、MoE355B/32B与Air106B/12B、官方glm-simple-evals为入口；相对参数效率不等于同硬件吞吐。更深更窄是作者选择，比较图并非单一架构因果消融；loss-free routing与sigmoid gate明确。',
3:'图2和表1原图核回严重错位提取。GLM3Dense+89MoE、Air1+45，均另有1MTP；参数含MTP却排除词嵌入/输出。宽5120/4096、96查询头/8KV、头128，QK-Norm仅大版Yes，AirNo；96*128=12288不能用hidden/heads硬推头宽。2.5倍头数文字近似不能当精确2.5。闭源模型横轴Unknown不是推定参数。',
4:'图3全读：15T一般+7T代码推理+500B仓库代码+500B合成推理+100B长文agent，合23.1T，与摘要23T概括分开；长度4K→32K→128K。高质量桶超过3.2epoch，语义去重补MinHash；全源代码使用FIM，代码网页二阶段检索/质量分级/重解析。mid-training明确可含instruction，不能和预训练末Base混称。',
5:'仓库级代码拼接issue/PR/diff，长文与agent续训；预训练不best-fit因随机截断增强，中训用best-fit避免截断推理/仓库。Muon排除embedding/bias/RMSNorm，NS5/动量.95/RMS.2；余组优化器此段未给不猜。cosine lr2.5e-4→2.5e-5，首500B批量16M→64M，wd.1/no dropout。首15T路由bias更新.001后0，仍有seq balance1e-4；MTP权重.3→.1。expert训练指三类整模型后训练专家，不等同MoE FFN专家。',
6:'冷启动与Overall SFT全部读，后者从不同专家采样百万级混合长推理/无显式思考到128K。工具XML-like标签减少代码转义，非保证不用任何转义或可执行权限；图4跨6/7页，上半原图查看。天气与think示例仅论文材料，没有执行或当作本任务指令。',
7:'图4下半和正文全读。拒绝采样分格式/重复截断、客观正确、主观reward、工具协议/终态；按回答长度删短50%后增2–4%、难题四答另1–2%是作者经验，非通用因果保证。自动agent轨迹仅保留成功，失败选择偏差须解释。推理RL基于GRPO无KL，明确本节消融用更小实验模型而非355B。',
8:'图5/6原图核颜色和分母：图5后段难度改变且每题采样16→512，pass@8=0/pass@512>0只是筛题条件，不是单次成功率；不能当等rollout预算纯难度消融。图6红单阶段64K83.4、蓝16→32→48→64K80.6，起点SFT已64K，不能外推所有训练都应直接最长。纵轴截断、无误差条/多seed信息，不伪造曲线原数。',
9:'图7两消融原图已读。Code token-weighted mean更快到46.5与sequence-mean46.3，不把步数相等当token或算力等价；Science expert-verified MC峰值65.8对混合62.9，不声称固定最终值/统计显著。动态温度在heldout上选性能比当前最优下降不超1%的最大值，原文未明确相对百分比或百分点。不能用测试集调温。',
10:'全文与原式视觉复核：LRL(theta)仅写组内r减均值再平均，同一组按式恒为0且无显式theta依赖，不能直接作为可训练目标或补猜实际GRPO实现。仅模型生成token入loss、环境反馈忽略是另一个明确规定。工具格式错则终止并0奖励，终态奖励/迭代蒸馏/交互轮数扩展分别处理；不执行示例外部工具。',
11:'图8交互轮数横轴log，曲线不披露原始重复/误差，不能与输出token预算一一换算。图9奖励与SysBench双轴，仅约1000步未见明显hacking，非保证无reward hacking。Holistic约5000提示7/33/139类别，IF7主151子约束及规则/reward/critique混合；不能把信号源数当独立正确性证明。',
12:'步骤严格格式+全部字段精确匹配奖励，与完整轨迹环境完成奖励分开；后者含singleturnmultistep及LLM用户多轮。pathology低于1%为问题发生率概述，定向提示提高采样效率。Slime入口只是架构引用，未因此通读整个框架；agentgym/MCP环境也未执行。',
13:'图10系统流程原图：DataBuffer→Megatron训练→参数同步SGLang rollout，buffer/custom生成/router关系完整。同步共置用于较短一般/推理任务，长agent异步分离；BF16训练/在线blockwise FP8 rollout，存在版本与精度边界，未披露全部校正/调度超参。不能把结构图当本书运行性能。',
14:'表2原图全读，预训练末checkpoint明确未instruction，而mid训练含instruction，两阶段身份须保留。Base内评GSM79.4低于对照92.1/94.4，MMLU86.1低于多个对照，不是每列领先。12ARC任务清单与TAU/BFCL/BrowseComp定义明确；基础分数不替代最终Chat表现。',
15:'表3及跨页图11上半原图已读。GLM TAU79.7/60.4先平均70.05，再同BFCL77.8/Browse26.4三任务平均58.1；Air55.7不同图1的55.2。Grok Browse32.6高于o4mini28.3，正文仍称o4mini第二需保留冲突。TAU使用改过用户模拟提示，不擅称与默认协议相同；提示内容仅研究数据。',
16:'图11下半和表4/5全读。AIME Avg@32、GPQA Avg@8不是pass@k；HLE仅text，GPT4o判分；LCB2024-07-01至2025-01-01。七任务原平均与AA估计不同，GLM AA67.7/Air64.8。SWE500Verified、OpenHands.34.0，Air57.6/30平均43.8与图1coding41.5冲突。',
17:'SWE续条件100iterations、128K截历史、temp.6/top_p1；Terminal使用Terminus和函数调用。表6原图核MMLU90、SimpleQA26.4、IFEvalPromptStrict86.1、SysBench81、MultiChallenge52.8，不能统称智力百分比。MMLU引用[14]实际MATH书目错号。SafetyBench介绍11435双语选择题，但逐题清单未给，不推部署安全率。',
18:'表7/8/9原图核齐。Safety平均89.9(正文89.87)、偏差77.4，不能由高分保证行为；660人工题392EN/108ZH/160其他，随机回答顺序、同一评审0–10、隐藏思考。英文8.66vs8.62无置信区间，不能断言显著；中文GLM数学7.68低于R1 7.76。',
19:'表10与图12/13原图全读，其他语言栏目顺序与英中不同。CCBench52题/ClaudeCode/人工多轮同专家策略；WinTieLose与工具调用成功不同，GLM对Claude40.4/9.6/50。90.6工具成功与1,388,259输入+输出/多工具/无缓存不是单次模型窗口或输出长度；原轨迹数据集仅入口未读。',
20:'CCBench续评分先任务完成，平手才效率/可靠性；GLM赢Claude少于输，不能拿90.6工具率说任务全面胜出。新逻辑题表11 62.0vsR1 62.1，未列样本数/不确定性，设计新题不等证明零污染。翻译昵称例子原图仅“胖”且fat white/镜头名称可疑，未核原行业事实，不采用为本书知识。',
21:'表12全读：100个特选困难翻译例，盲评0–3，GLM1.71不是准确率57%也不是全语言一般翻译领先证据。emoji与猫色例子只为作者示意，不推出该语言模型已输入图片或实测新检索。结论排名沿固定历史榜单。',
22:'完整贡献/团队名单、标记已离职与致谢读完；仅署名/组织范围，没有训练超参补充。不能从名单推断具体实验贡献，也不增加其他论文全文信用。',
23:'参考1–16全文读，SemDedup/Polaris/LongBench/FIM/MTP/QK-Norm/RULER等是独立原文入口。尤其[14]是MATH题集，核回p17 MMLU错号；书目存在不等方法已复现或这些论文已读。',
24:'参考17–33全文读，Muon博客与可扩展Muon论文、DeepScaleR博客、BFCL/FineWeb2/HLE/SysBench/GPQA/DeepSeekMath/NemotronCC均区分类型与版本。o1系统卡不是o3全部实现，未用一个引用自动解释全部服务。',
25:'参考34–50全文读，包括KimiK2、TerminalBench、SciCode、Michelangelo、QwenLongL1、loss-free balance、entropy minority、OpenHands、MMLUPro、SimpleQA、BrowseComp、AgentGym、Qwen3、tau、DAPO及GLM130B；已有阅读需另查，未重复赋信用。',
26:'末尾SafetyBench与IFEval两条引用全部读，本PDF26页止于书目，没有隐含附录或完整训练代码。不能补猜未披露GRPO损失细节、agent权重同步频率或验证清单。'
}
visual={1,3,4,6,7,8,9,10,11,13,14,15,16,17,18,19,20,21};rows=[];images=[]
for i,note in notes.items():
    row={'source':'GLM-4.5 ARC report','version':'2508.06471v1','url':'https://arxiv.org/abs/2508.06471v1','page':i,'status':'full_text_read',
     'read_scope':'complete extracted text including references; all numbered figures/tables plus p10 formula visually checked on stated pages',
     'text_sha256':sha((C/f'page-{i:02}.txt').read_bytes()),'png_actually_viewed':i in visual,'note':note}
    if i in visual:
        p=C/f'view-{i:02}.png';row['viewed_image']=p.relative_to(R).as_posix();images.append({'page':i,'path':row['viewed_image'],'bytes':p.stat().st_size,'sha256':sha(p.read_bytes()),'actually_viewed':True})
    rows.append(row)
assert len(rows)==26 and len(images)==18
(R/'research/reading/glm45-v1-pages.jsonl').write_bytes(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rows).encode())
(O/'visual-reading.json').write_bytes((json.dumps(images,ensure_ascii=False,indent=2)+'\n').encode())
p=R/'research/manifests/glm45-primary-v1.json';m=json.loads(p.read_bytes());(O/'manifest-before-reading.json').write_bytes(p.read_bytes())
for r in m['pages']:r['state_when_acquired']=r.pop('reading_status');r['current_reading_status']='full_text_read';r['png_actually_viewed']=r['page'] in visual
for r in m['sources']:
    if r.get('path','').endswith('paper-v1/paper.pdf'):r['current_reading_scope']='full_26_pages_all_13_figures_12_tables_and_p10_formula'
m['paper_license_url']='https://creativecommons.org/licenses/by/4.0/'
p.write_bytes((json.dumps(m,ensure_ascii=False,indent=2)+'\n').encode())
old=[]
for name in ['systems-batch35-self02.jsonl','systems-batch35-self03.jsonl']:
    p=R/'research/reading'/name
    for line in p.read_text(encoding='utf-8-sig').splitlines():
        r=json.loads(line)
        if any(k in r.get('path','') for k in ['GLM-4.1V','GLM-4.5']):old.append({'ledger':'research/reading/'+name,'ledger_sha256':sha(p.read_bytes()),'record':r})
assert len(old)==7
(O/'prior-reading-reconciliation.json').write_bytes((json.dumps({'scope':'metadata reconciliation only; no new semantic reading of these articles/notebook','new_full_reading_credit':0,'records':old},ensure_ascii=False,indent=2)+'\n').encode())
print(json.dumps({'pages':26,'figures':13,'tables':12,'visual_pages':18,'prior_records':7}))
