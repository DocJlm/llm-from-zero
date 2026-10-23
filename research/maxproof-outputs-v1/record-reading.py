from pathlib import Path
import hashlib,json,re
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/maxproof-primary-v1'
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def write(p,x):assert not p.exists();p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
notes={
34:'IMO1三种构造0/1/3 sunny；平移后的六点和三条非轴平行线，已做n3–30精确覆盖检查。',
35:'边界3n−3与至少一边线；n3细分。三共线只在斜边的句子过强，横/竖边也有三点，但无sunny三点。',
36:'删非sunny边线并平移保持方向，归纳降到n−1；n3有限关联类别复核，不把有限构造当一般上界证明。',
37:'IMO2中心间距规范到1，圆交点与P坐标，AP二次方程求第二交点；非退化条件依相交/半径不等。',
38:'AE/AF和X/Y/T/U记号；原页确有编辑残句，但关键等式可核，避免读串下标。',
39:'与AP对齐坐标、H垂心和法向分量；独立有理几何检查采用全局坐标避免重复同一化简。',
40:'BEF外心、半径及K定义；原图括号完整，文字抽取缺括号不算原文算错。',
41:'最后切线条件化为多项式等式；16有理配置通过，但不声称机器验证所有实数参数。',
42:'IMO3 bonza函数素数行为、无限素数集合与Dirichlet调用；检查定义中的指数，不能读成乘法。',
43:'有限集合退到2，奇/偶参数分析与LTE给2进上界；命名定理未在本批从头证明。',
44:'给出达到比4的函数并按奇偶验证；4096对精确模幂检查，b1的零差须理解为可整除。',
45:'逆向构造和n为2幂时比4；这里只核指定构造与所读推导，不独立认证所有函数分类。',
46:'IMO4最大真因子与最小大于1因子成对；非6倍数的严格下降分奇偶情况。',
47:'模3保不被6整除；6倍数三分支13/12、31/30与固定点；直接真因子实现作独立比较。',
48:'2进指数每步减2、3进减1，固定点条件和6·12^k·m等价；原图确认13不等于0模5。',
49:'分类结尾；有限1…2048起点遍历匹配，运行到终态/固定点不代替无限证明。',
50:'IMO5先零后用尽预算策略与Cauchy上界；原图确认旧Unicode损坏处为x_n²。',
51:'Alice最终压垮平方预算；Bazza补足二次预算并下界总和，正负阈值不同方向。',
52:'临界值两位各有不败策略；必须分别对任意对手说明，不能用一条和局对局证明无人能必胜。',
53:'胜负/和局分类结尾；本批只读推导，无另行数值博弈实验。',
54:'IMO6任意行列重排不保矩形连续性；后续仅适用于对角空格情况，已构造小棋盘反例。',
55:'上下三角下界给2n−2只在特殊对角情形；n4非对角5块直接否定推广，未解2025问题。',
56:'USAMO1取小数部分、每格向左端降维与余数表达式；原图恢复求和前负号/括号。',
57:'余数排序与取等区间；n2…16对所有取整断点与中点核精确最大及整数平移。',
58:'USAMO2最小较大值相邻合并；声称任意平局可，原和给2次幂上界，归纳需要查真实每步。',
59:'错误不等式连接；实际[1,4,1,8,1]合法策略路径最终64，另一路32；否定任意平局保证而非存在性。',
60:'USAMO3单位圆与等边弦；线性代入的Q符号错，后续u表达式与直接交点一致。',
61:'AYZ外心线性方程与三倍角分母；原图核括号，有理配置独立计算中心匹配。',
62:'两圆半径及外心距多项式判据；符号半径/绝对值必须区分，不能直接删去绝对值。',
63:'四条代数恒等式和切圆结尾；中间一处少系数2，最终正确恒等式在14组严格条件下精确核。',
64:'USAMO4两数避数字1的进位NFA；20状态/数字转移由实际数字对重算，进位入项不可漏。',
65:'子集DFA、末状态B与9*1(0+2)*、计数2^L−1；L1–4全整数和集与自动机一致。',
66:'USAMO5直接相似与Miquel点、复数乘法及各外心映射；本批无独立数值构造。',
67:'利用alpha到1与lambda等距得到OM=ON；完整读但未另行审核所有退化排除，保留阅读与验证边界。',
68:'USAMO6 phi偶性/2进赋值逼素数幂；特例d2先分开；数值检查使用筛法phi。',
69:'互整除下降、(1,1)/(1,2)基例与Fibonacci逆递推；12次整数逆推独立检查。',
70:'合数情形二次剩余/模3及3^e分支；中间等号少−1而最终−3式正确，未把书写问题当整体结论否定。',
71:'模9六对都余3与最终分类；16384有界输入全部满足结论，不能因此宣称无界定理已机器证明。'}
viewed={35,38,40,41,42,44,48,50,54,56,59,60,63,64,65,68,61,62,66,69,70,71};assert len(viewed)==22 and len(notes)==38
rows=[]
for i in range(34,72):
 p=C/'paper/pages'/f'{i:02}.txt';rows.append({**rec(p),'page':i,'state':'text_read','lines':[1,len(p.read_text(encoding='utf8').splitlines())],'observation':notes[i],'new_Datawhale_credit':False})
for i in sorted(viewed):rows.append({**rec(C/'paper/rendered'/f'page-{i:02}.png'),'page':i,'state':'original_page_viewed','observation':notes[i],'new_Datawhale_credit':False})
write(D/'reading-records.json',rows)
ranges=[('IMO-P1',34,36),('IMO-P2',37,41),('IMO-P3',42,45),('IMO-P4',46,49),('IMO-P5',50,53),('IMO-P6',54,55),('USAMO-P1',56,57),('USAMO-P2',58,59),('USAMO-P3',60,63),('USAMO-P4',64,65),('USAMO-P5',66,67),('USAMO-P6',68,71)]
cases=[]
for name,start,end in ranges:
 s=(C/'paper/pages'/f'{start:02}.txt').read_text(encoding='utf8');m=re.search(r'Cand\s+(\d+)\s*\|\s*Round\s+(\d+)',s);score=re.search(r'Self-Pick:\s*(\d)/7',s);assert m and score
 cases.append({'problem':name,'pages':[start,end],'candidate_id':int(m[1]),'round':int(m[2]),'author_score':int(score[1]),'text_read':True,'independent_full_score':None,'bounded_computation':name not in ['IMO-P5','USAMO-P5']})
write(D/'output-index.json',cases)
previous=json.loads((R/'research/maxproof-primary-v1/previous-reading-reconciliation.json').read_bytes());assert previous['paper_text_pages_read']==list(range(1,34))
write(D/'reading-reconciliation.json',{'paper_version':'2606.13473v1','previous_text_pages':list(range(1,34)),'new_text_pages':list(range(34,72)),'all71_text_pages_read':True,'previous_viewed_pages':previous['paper_images_viewed'],'new_viewed_pages':sorted(viewed),'unique_original_pages_viewed':37,'unviewed_rendered_pages':sorted(set(range(1,72))-viewed-set(previous['paper_images_viewed'])),'previous_records_preserved':True,'full_independent_contest_regrade':False,'unmapped_p50_visual_resolution':'x_n squared in Q_n; raw8-marker text kept unchanged','new_upstream_downloads':0,'new_Datawhale_credit':0})
print(json.dumps({'new_text_pages':38,'new_original_pages_viewed':22,'cumulative_text_pages':71,'cumulative_original_pages_viewed':37,'complete_outputs_read':12,'full_independent_contest_regrade':False}))
