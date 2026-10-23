from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/maxproof-primary-v1'
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def write(p,x):assert not p.exists();p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
notes={
1:'摘要和图1区分三专家训练、合并和发布模型搜索；35/36为作者报告，不是本书实测。',
2:'目录页：主体生成/验证/修补与搜索位于4–21页；目录不提供具体方法通读信用。',
3:'目录续页：A为轨迹，B提示模板，C奖励投机，D完整输出；本批D只读到引言。',
4:'三个能力的训练目标不同；生成高best@K不保证验证和修补正确，相关工作引述未代替追溯各一手。',
5:'四角色可用同一合并模型；四层验证和四种投机模式是方法主线，不能当私有实现代码。',
6:'冻结生成式验证器给整条证明奖励；训练曲线图是作者材料，非本书运行，0–7正文与0–1图量纲需保留。',
7:'规则拒绝、格式归一、三判断与min；两路带rubric一路找错，归一可能改变逻辑需独立核语义。',
8:'原页确认std根号、总体分母G、clip权重停梯度及全组token分母；提取失真保留标记，阈值不能混用量纲。',
9:'M2.7难度过滤、领域/技巧频次平衡与按来源去污属作者说明；饼图不代表公开原始数据集。',
10:'四类投机叙述与静态成绩局限；长文和模板相关性不是错误的充分判据。',
11:'实际图6左上为阈值联合事件比例；正文与图注说法不完全一致，长度颜色也应以实际图例为准。',
12:'四类verdict与具体错误；min分对应同一原批评；按题划分而非按候选，65%只是合计分布。',
13:'错误定位/描述等权及0.7/0.3奖励；邻档0.5。模型对齐到教师不保证数学真值对齐。',
14:'论文修补RFT只接收no_errors，与博客允许minor_gaps不同；数据复用不等于无需生成和评分成本。',
15:'四角色接口及best@K到pass@1搜索动机；自然语言离散候选无直接可用的修补梯度。',
16:'算法N32、Kverify4、R10、M4、Kranker3；原页核档案索引与早停，两份应按文字要求不同候选。',
17:'前缀词法距离只是去近重复手段，阈值未公开；图7最终候选条件与正文始终topK有差异。',
18:'PATCH/REWRITE、兄弟摘要、早停和锦标赛；相关错误削弱冗余效用，最终选择仍可有损失。',
19:'表1两基准使用不同judge，表2总分27/26到35/36；没有相同总预算纯采样对照，不能组件归因。',
20:'表3USAMOP2的6到2选择损失4；正文R4九题满分与表4冲突，完整证明未独立评分。',
21:'图8左右两比赛与上下图注冲突；曲线是题目间四分位带，不是随机种子置信区间。',
22:'结论和参考文献前段实际阅读；文献条目不计其原作通读，不采用未经核实的旁支历史结论。',
23:'参考文献续页含数据集、过程监督、自反馈和M1/M2；只有书目信息阅读。',
24:'参考文献续页含笼统博客/报告条目；不把这些不精确条目当新来源核验。',
25:'参考文献结尾Qwen数学、树搜索和STaR条目；不重复计既有阅读或新增原作通读。',
26:'表4逐行原页核：R4八题满分，IMO-P4首次7在R9与同页说明R10冲突。',
27:'USAMOP6说明首7在R4与表4R0冲突；B.1含参考解答，真实搜索输入合同尚不明；示例/格式细节省略。',
28:'PATCH/REWRITE模板是高层结构；30份高分rollout的交叉判断为作者样本描述，不能推广为全体FPR。',
29:'原页C.1专家点评中的2^5同余和递增权重不变量错误，已给两个合法操作反例；不判定巨大目标可达性。',
30:'C.2缺题图却猜2x2方块，说明条件缺失不能凭预期答案补齐；未独立解原铺砖题。',
31:'原页C.3写9=(25−1)/(4−1)实际为8；精确因子检查9不可表示，225才是原全称分类的有效反例。',
32:'C.4策略证明漏对所有对手路径的量词；未完整验证原比赛博弈解。',
33:'C.5四层防御解释以及D完整输出引言；不包含D中任何完整解答的通读信用。'}
viewed={1,6,7,8,9,11,16,17,19,20,21,26,27,29,31};assert len(viewed)==15 and len(notes)==33
rows=[]
for i in range(1,72):
 p=C/'paper/pages'/f'{i:02}.txt';rows.append({**rec(p),'source_url':'https://arxiv.org/pdf/2606.13473v1','page':i,'text_state':'read' if i in notes else 'not_read','line_ranges':[[1,len(p.read_text(encoding='utf8').splitlines())]] if i in notes else [],'observation':notes.get(i,'已提取和归档，完整模型输出尚未阅读；不提供通读信用。'),'new_Datawhale_credit':False})
for i in range(1,72):
 p=C/'paper/rendered'/f'page-{i:02}.png';rows.append({**rec(p),'page':i,'image_state':'viewed' if i in viewed else 'rendered_not_viewed','observation':notes.get(i,'未看原页图。') if i in viewed else '仅渲染归档，未计图像阅读。','new_Datawhale_credit':False})
blognotes=['三阶段训练图是专家产生与数据回用关系，不能当权重合并算法。','三框示意归一和min，图形投影是类比，不是真实几何空间测量。','两前沿模型、三配置：两rubric一路analyse，min不证明独立误判。','四图面板：联合阈值比例、字符长度、模板率、开场句分布；没有公开逐步日志。','完整初始化/两子代/摘要/早停/锦标赛图，早停仅perfect与论文topK描述不同。','左右各6题和各自均值；USAMOP2池6选2；轮次与表4冲突，星号和池内首次达分要区分。']
for i,n in enumerate(blognotes,1):rows.append({**rec(C/'blog/images'/f'{i:02}.png'),'image_state':'viewed','observation':n,'new_Datawhale_credit':False})
rows.append({**rec(C/'blog/body.txt'),'source_url':'https://www.minimax.io/blog/minimax-maxproof-math-proof-evolution','text_state':'full_article_body_read','line_ranges':[[1,155]],'observation':'完整方法正文/表/伪代码已读；连续区间membership错误、奖励尺度、RFT接收与早停最终候选差异已逐项记录。网页导航脚本不计阅读。','new_Datawhale_credit':False})
write(D/'reading-records.json',rows)
index=[rec(p) for p in sorted(C.rglob('*')) if p.is_file()];write(D/'cache-file-index.json',index)
ex=json.loads((D/'extraction.json').read_bytes());assert ex['blog']['same_as_previous_body']
write(D/'previous-reading-reconciliation.json',{'previous_ledger':'research/reading/minimax-h3-files-v1.jsonl','previous_state':'acquired_not_read','new_body_ranges':[[1,155]],'same_body_sha256':ex['blog']['sha256'],'new_full_report_read':False,'paper_text_pages_read':list(range(1,34)),'paper_text_pages_pending':list(range(34,72)),'paper_images_viewed':sorted(viewed),'blog_images_viewed':6,'old_records_not_rewritten':True,'new_Datawhale_credit':0,'other_sources':{'abs':'version/title/date/license metadata inspected','arxiv_html':'acquired only; not read','github_search':'org MiniMax-AI query MaxProof returned zero; not proof no implementation exists elsewhere'}})
print(json.dumps({'paper_pages':71,'paper_text_pages_read':33,'paper_images_viewed':15,'blog_body_lines_read':155,'blog_images_viewed':6,'cache_files':len(index),'full_report_read':False}))
