from pathlib import Path
import hashlib,json,re
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/indexcache-primary-v1'
notes={
1:'标题8作者/摘要/图1全读并看。GLM5半保留图示约1.2倍，不能混30B四分之一保留1.82/1.48。图1MRCR71.1/72.3、GW92.7/90.8、LB264.5/66、RULER97.7/97.3、LCR66.2/67.2；HLE30.4/30.4、tools50.4/50.3、SciCode45/47、AIME95.9/95.9、IF71/70，并非每项无降。',
2:'全文与未编号profiling图实看：10/60/120/200K，prefill索引占比27/50/68/81%，decode27/31/38/41。索引选择prefill仍二次，decode单步随历史长度；不是所有GPU上固定占比。邻层overlap70—100是特定样本平均，不保证关键token全留。',
3:'图2两段伪码与全文读：F更新临时indices缓存，S复用，主attention/FFN仍算。无额外显存仅指可复用当前indices buffer，不代表主KV可省75%。GLM5至少1.3倍在后p8指四分之一保留，与图1半保留1.2分开。densewarmup冻结主模型，sparse期索引蒸馏detach/mainLM分别优化。',
4:'定义与3.1全读。Topk按query选前序位置，第一层必须F；复用最近先前F，非未来层、非共享所有层权重。改变pattern会改变下游hiddenstate，不能独立按每层overlap决定质量。',
5:'算法1、全文及小曲线实际看。固定相同B校准batch降低数据方差，不保证eval无随机误差；每轮在当前pattern上试所有候选，贪心无全局最优保证。N(N-1)/2指把除首层外全转S，首层仍F。PP每块首层固定且顺序提交，对可搜索空间有约束，粗略P倍不是免费全局最优。校准稳定/LM相关仅本实验观察。',
6:'三式、证明及训练全读原图看。mean KL(p_j||q)与KL(mean p_j||q)在teacher stopgrad、相同归一化支持与固定权重下梯度一致，loss值差常数不必相等；反向KL不沿用该均值结论。warmup仅索引、sparse对selectedtopk蒸馏并用LM训其余；topk支撑归一化细节未给完整源码。',
7:'表1全部36数值与设置核图。底座GLM4.7Flash30B-A3B47层；free用SFT校准batch768/context200K，未给batch数B。aware1000dense+4000sparse但不能把校准batch直接当训练batch算token。H100 node SGLang dp_attention8；单GPU单请求解码与满KV约800K/GPU总吞吐都按每GPU，prefill秒不是同单位。',
8:'图3三panel与表2全看，表1比值核可算。200K19.5/10.7=1.8224、86/58=1.4828、297/197=1.5076；不是75%索引减少=>4倍系统速度。训练free均匀1/4 Long43对搜索49.9/原50.2；1/8搜索46.1仍明显下降。超过200K加速是作者外推，非本篇实测。',
9:'表3全文核图，baseline为短训练pipeline51.0/74.2，不是表2的50.2/74.6；1/2aware均匀51.6/74.5、searched50.6/73.6、w/o跨层49.8/74.5；1/4为50.6/74.1，0.4应读百分点而非相对0.4%。局部小升无误差条，不能证明inference regularization因果或完全消除层敏感性。',
10:'表4全看：GLM5原Long78.4；半均匀78.1/搜索78.7；四分之一均匀72.7/搜索78.0。三月生产规模只training-free，training-aware仍未来计划；不能把六月GLM5.2训练方法倒填为三月结果。相关工作只按本篇范围，不给引用文献通读信用。',
11:'跨层indices与KV共享相关工作分开；总结without any degradation过强于表中具体下降，应写本实验平均接近。MoBA/NSA扩展是潜在方向不是已跑。参考文献前4条读，不追全部下游链接。',
12:'参考文献全文读，仅书目范围；Kascade/HySparse/GLM4.7底座等引用不等于本批全文已读。',
13:'参考文献全文读，GraphWalks/MRCR数据链接是入口未下载新数据。',
14:'参考文献全文读，MiniCPM/LongCat/DeepSeek/GLM等与全书既有台账后续对账，零自动新增全文信用。',
15:'参考文献末尾全读，仅书目记录，不称全部作品验证。',
16:'附录A/图4全看：47×47热图，交集/k不是Jaccard，768个200K样本平均；红框搜索块不总重合高overlap簇。颜色只能读大体结构，未逐格数字化2209值；重合率忽略具体漏掉哪个重要token。',
17:'附录B全部5个pattern串及C全文/式4读原像看；字符串长度47/47/47/78/78，F24/12/7/40/22，标签1/2/1/4/1/8为粗口径不能直接当精确比例；不是六月5.2 21full结构。余弦局部目标与LM端到端不同，DP全局最优只对该相似度目标。',
18:'表5/式5/剩余C与D全读看：DP相似度半保留Avg49.8差于均匀50.7/原54（仅3任务均分，非前表5任务Long）。DP递推若最后F不在末层，还需尾S得分与初始条件，原文未细写终端聚合，不能擅判上游实际漏算。temp1/top_p.95/top_k40；context200K留32K输出=>168K输入，MRCR/GW超长排除，LB2/RULER/LCR中截断，G&R输出64K。'}
seen=list(range(1,11))+[16,17,18];rows=[]
for n in range(1,19):
 p=C/f'page-{n:02d}.txt';png=C/f'view-{n:02d}.png'
 rows.append({'page':n,'source':'https://arxiv.org/abs/2603.12201v1','path':p.relative_to(R).as_posix(),
 'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'read_date':'2026-10-22','status':'full_printed_page_text_read',
 'notes':notes[n],'original_png_viewed':n in seen,'png_sha256':hashlib.sha256(png.read_bytes()).hexdigest() if n in seen else None})
(R/'research/reading/indexcache-v1-pages.jsonl').write_bytes(('\n'.join(json.dumps(x,ensure_ascii=False) for x in rows)+'\n').encode())
t=(C/'page-17.txt').read_text(encoding='utf-8').split('C Similarity-based')[0];chunks=re.findall(r'Keep (1/[248]).*?: ([FS]+(?:\n   [FS]+)?)',t)
patterns=[{'label':ratio,'pattern':re.sub(r'\s','',s),'length':len(re.sub(r'\s','',s)),'F':s.count('F'),'S':s.count('S')} for ratio,s in chunks]
assert [(x['length'],x['F']) for x in patterns]==[(47,24),(47,12),(47,7),(78,40),(78,22)]
summary={'pages_read':18,'original_page_pngs_viewed':seen,'numbered_figures':4,'additional_unnumbered_charts':2,'tables':5,'numbered_algorithms':1,
 'patterns':patterns,'performance_ratios':{'prefill_200k':19.5/10.7,'decode_single':86/58,'decode_full':297/197},
 'license':'arXiv non-exclusive distribution; not CC-BY','license_url':'https://arxiv.org/licenses/nonexclusive-distrib/1.0/license.html',
 'no_upstream_execution':True,'paper_scope_complete':True,'linked_sources_not_credited':True}
(D/'indexcache-reading-summary.json').write_bytes((json.dumps(summary,ensure_ascii=False,indent=2)+'\n').encode());print(json.dumps({'pages':18,'viewed':len(seen),'patterns':[(x['length'],x['F']) for x in patterns]}))
