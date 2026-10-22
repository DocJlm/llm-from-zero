from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/minimax01-primary-v1'
notes={
22:('5B激活/60B总参数旧模型为语料打分；保留低分内容多样性，重模板可能减格式多样性；200K byte-BPE。','按模型奖励筛选不是独立质量真值；未给完整语料/混配权重，不能声称复现数据。'),
23:('数据小试以1B激活/8B总参数、40B tokens比较，强调重复率与最终训练匹配；MDE/95%/80%是设定。','p(c)/bytes(c)被称为概率却再softmax，若p指概率与若p指loglikelihood实现不同，原文不足以唯一确定；两/四epoch结论只限该数据实验。'),
24:('初始8192，batch16M逐增128M；7.2T/3.2T/1T三段lr；图13拟合批量与loss；长窗混QA。','批量单位是token，不是序列；warmup/阶段总量需保留边界。4M是vanilla NIAH外推结果，不证明4M通用推理。'),
25:('图14单针热图；表6三阶段128K/512K/1M，RoPE5M/10M/10M，tokens300B/32B/26B。','RoPE差异可由训练阶段解释，不能把p4初始10000与发布10000000直接判矛盾。NIAH早饱和，需更难评价。'),
26:('prompt按任务/知识/难度分层；正确/真实/有用/无害四奖励；专家采样与n-gram/语义去重。','答题一致性或模型裁判不等于真值；详细奖励权重、专家和数据未公开，不能自行填造。'),
27:('DPO用SFT已见prompt，在线RL用未见且中等成功率prompt；负优势大ratio补裁剪，KL系数stopgrad，正负平衡。','普通clip区间有上下界但按优势符号只保护一侧；新阈值/平衡细节未给。SG(p-pref)logp是梯度构造，不能当标准非负KL数值；Et采样口径需明确。'),
28:('安全数据/奖励同时约束过度拒绝；后训练RoPE固定10M，短SFT→长SFT→短DPO→长DPO。','1032192是该阶段序列长度，长SFT50%长prompt，长DPO全长；不能与模型最大输出或4M外推混同。'),
29:('表7五阶段epoch2/2/1/1/1，最后短在线RL；核心评测greedy、零样本CoT并注明外部已报告结果例外。','阶段batch128/80/64/64/512是表中批量口径，不能直接当token预算；对比并非所有任务重新统一测量。'),
30:('表8保留具体版本和指标：IFEval89.1、MATH77.4、MBPP+71.7；MR-NIAH构造多轮引用旧回答。','图1 IFEval89.0与表8 89.1存在0.1差异，采用时注明表格口径；不是所有代码/数学指标领先。'),
31:('图15中英MR-NIAH随长度曲线，正确3组件召回；RULER13任务和LongBench v2 CoT/非CoT分开。','LongBench短中长在此按words，不是token；曲线不是各长度都单调或每点领先，3组件规则待核官方score。'),
32:('表9 RULER在1M为0.910；表10 CoT56.5与非CoT52.9；图16展示长训练中MTOB变化。','上下文学习不是更新权重。关于竞争模型训练过Kalamang是作者推测，不是可核事实；图16有回落，不写逐步单调提升。'),
33:('表11MTOB同时给绝对分与增量；MiniMax英译Kalamang无书6.0/半书51.74/全书51.60。','最大增量不等于最大终分：全书51.60低于57.90。表中45.7/45.6有舍入，不能据此声称所有翻译能力第一。'),
34:('表12内部中文用户集含八维度；复杂指令是弱项。搜索决策训练控制对话长度等混杂。','内部集主要中文/文化场景，不能推广全球通用排名；编码90.2与指令46.3并非表中最高。'),
35:('搜索内部评价58%→71.5%，作者未与不明工具配置竞争系统强比较；VL的694M唯一图文对、180M精修caption和100M描述图。','13.5是百分点；检索工具收益与底模权重能力分开。唯一图片数、训练呈现量与token量不可互换。'),
36:('HTML补读清除布局拥挤：1M样本约50K标签，2817高频标签归14类；ViT303M+两层MLP+Text01，336网格和缩略图。','图17为模型标注抽样分布，不能视为完整人工真值分布。336切图与ViT14像素patch是不同层级，视觉token应按代码核。'),
37:('ViT从224升336，37B/1.2B训练对呈现，caption76；VL冻结语言底座对齐后全参指令训练，第三阶段用户体验。','694M唯一对与37B呈现不可混同；本页80B+420B+44.8B与摘要512B不同，保留不一致而不擅自更正或补训练数。'),
38:('40K视觉DPO对来自多温度、图像弱化/故意错误等对照；早于一epoch停止；长文档跨页与复杂数学仍弱。','合成错误不保证负例标签可靠，仍需独立核；评估指向附录D，不能只读主表就认定评测协议已核。'),
39:('表13区分OCRBench865与图1缩成86.5；VL内部集524样本90任务、去重并用win-rate。','宏平均/准确率/点数/胜率口径不混用；部分视觉任务弱于闭源与开放模型。内部win-rate参考模型未充分具体化。'),
40:('结论承认人工长窗任务、保留1/8softmax和复杂编程弱项；参考文献开始Phi4/Many-shot/GQA等。','移除softmax与无限上下文是未来探索，不当成已实现无开销/无限信息容量。参考条目阅读不等于被引论文通读。'),
41:('书目包括RLHF/CAI、LongBench2、Longformer、PIQA、去重、GPT3、MEGA/HumanEval/MindSearch及路由缩放。','本页仅核书目身份和研究方向；外链正文不由本条计已读，也不执行外链代码。')
}
viewed={23,24,25,27,29,30,31,32,33,34,36}
out=R/'research/reading/minimax01-v1-pages.jsonl';old=out.read_bytes();existing=[json.loads(x) for x in old.splitlines()]
assert [x['printed_page'] for x in existing]==list(range(1,22))
rows=[]
for page,(point,caveat) in notes.items():
 row={'source':'MiniMax-01','version':'2501.08313v1','url':'https://arxiv.org/pdf/2501.08313v1','printed_page':page,'status':'full_page_text_read',
 'read_scope':'本页正文/公式/表格文字已读；书目只核条目，图像另记。第36页抽取布局紊乱处另对照原HTML段落。','knowledge_points':[point],'technical_caveats':[caveat],
 'text_sha256':hashlib.sha256((C/f'page-{page:02d}.txt').read_bytes()).hexdigest(),'page_png_actually_viewed':page in viewed}
 if page in viewed:row['png_sha256']=hashlib.sha256((C/f'view-{page:02d}.png').read_bytes()).hexdigest()
 if page==36:row['figure17_detail_review']='Whole-page PNG and 400dpi PDF-rendered crop viewed; original sparse outer labels overlap in small categories, not claimed all legible.'
 rows.append(row)
out.write_bytes(old+(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rows)).encode());assert out.read_bytes().startswith(old)
all_rows=existing+rows;progress={'paper_pages':68,'text_pages_read':[x['printed_page'] for x in all_rows],'page_pngs_actually_viewed':[x['printed_page'] for x in all_rows if x['page_png_actually_viewed']],'next_printed_page':42,'whole_paper_full_read':False,'figure17_outer_micro_labels_all_legible':False,'upstream_code_executed':False}
(D/'reading-progress.json').write_bytes((json.dumps(progress,ensure_ascii=False,indent=2)+'\n').encode())
print(json.dumps({'text_pages':len(all_rows),'page_pngs_viewed':len(progress['page_pngs_actually_viewed']),'whole_paper_full_read':False}))
