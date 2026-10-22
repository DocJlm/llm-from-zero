from pathlib import Path
from html.parser import HTMLParser
import hashlib,json
R=Path(__file__).resolve().parents[2];C=R/'.references/mhc-primary-v1';D=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
class Tags(HTMLParser):
 def __init__(self):super().__init__();self.bibs=0;self.licenses=[]
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if 'ltx_bibitem' in a.get('class','').split():self.bibs+=1
  if tag=='a' and '/licenses/nonexclusive-distrib/' in a.get('href',''):self.licenses.append(a['href'])
h=Tags();h.feed((C/'paper.html').read_text(encoding='utf-8'));h.feed((C/'abstract.html').read_text(encoding='utf-8'))
assert h.bibs>0 and h.licenses
notes={
1:['v2作者20名含Kuai Yu，日期2026-01-05；不混用搜索返回v1的19名作者。','摘要/图1区分普通残差、HC、多路受约束mHC；6.7%伴随特定系统优化。'],
2:['完整读目录页，章节/附录定位；目录本身不当作正文或引文全文阅读。'],
3:['Eq1/2恒等跳连与Eq3/4多路组合分开；长程A连乘之外仍有各层F注入项。','旧pdftotext把数学L的代理码元拆开；已看PNG中的组合上下标，未猜补文本。'],
4:['双随机混合保持路均值、乘积封闭，不等于恢复任意原信号；连接拓扑与子层微结构不同。','n4下6.7%为作者训练系统结果，不能外推任意框架。'],
5:['HC的动态/静态系数、tanh映射与旧归一化对象逐式阅读；不要把HC公式当mHC。','mHC后文是把nC展平归一化，不能与每一路各自归一化混同。'],
6:['表1是HC各映射消融：0/-0.022/-0.025/-0.027，并非mHC消融。','27B失稳在约12k步附近；后文增益定义的max abs row/column sums需留意带符号HC项，未据此断定所有图都报告诱导范数。','Hres索引的提取异常通过PNG核对。'],
7:['图2看训练损失与梯度，图3看单层/组合增益；约3000来自所选序列和训练模型。','横轴可展开注意力与FFN两处残差，不等于Transformer块数；更宽激活也增加内存/流水线通信。'],
8:['表2仅残差维护I/O：普通读2C写C；HC总(8n+2)C+2n²+4n，排除F。','Eq6非负及行列和1；固定DS矩阵谱范数1、均值保持、乘积封闭，不是能量恒定或恒等。','n1只使Hres=1，pre/post还不自动等于1；L代理码元像素核对。'],
9:['Eq7展平nC与RMSNorm投影；Eq8 pre sigmoid/post2sigmoid并非和1。','Eq9指数后先列后行、20轮为近似；不能和Flash先行softmax+epsilon再列归一化逐位等同。'],
10:['Eq10–19中TF32/BF16/FP32路径与归一化权重吸收；实数等价不保证浮点逐位相同。','融合后相关读(3n+1)C到(n+1)C、写3nC到nC，是算子局部访问量。'],
11:['表3重算廉价混合部分，F输出另存；块边界nCceil(L/Lr)，临时(n+2)CLr。','Eq20优化省略与块长无关的F输出CL；连续最优还要考虑整数及阶段边界。'],
12:['图4为DualPipe示意块，不是按像素可量的实际时间。','3B/9B/27B与另一个3B1T设置分开；图5末损失差约0.021为绝对损失单位。'],
13:['表4MATH从HC26.4到mHC26.0，不能称每项胜出；BBH+2.1/DROP+2.3是百分点。','指标EM/F1/准确率及shot不同，未给多种子CI；图6有限规模趋势不是普适扩展定律。'],
14:['图7明确有限20轮组合增益约1.6而非严格1；不能把近似误差包装成新发现漏洞。','图8已读矩阵结构/若干元素与行列边值，包括约0.41/1.50/1.50/0.60；未把192单元全数抄成原始数据。','Hres的L上下标再次看PNG，文本保留无法映射标记。'],
15:['结论重申架构和基础设施一起作用；开始阅读参考条目，未因此给被引论文通读信用。','分发许可为arXiv nonexclusive，不是CC BY。'],
16:['完整读本页书目；DeepSeek、训练/推理系统等是后续研究入口，不替代这些原文。'],
17:['完整读本页书目；HC、归一化和连接拓扑文献应区分作者工作的具体依赖。'],
18:['完整读最后书目页；Sinkhorn/Knopp、TileLang等仅本次参考条目阅读，未新增原文执行/通读信用。'],
19:['表5布局文字错位，通过整页PNG核数：12/18/30/12块，n4、SK20、alpha0.01。','seq4096、batch320/512/1280/2560与步数30k/50k/50k/100k对应39.3216B/104.8576B/262.144B/1048.576B训练位置，表中取整。','RMSNorm与AdamW epsilon均印作1e-20，不擅自改成常见默认；超参并不等于完整可复现训练实现。']
}
viewed=[1,3,4,5,6,7,8,9,10,11,12,13,14,19];rows=[]
for p in range(1,20):
 rows.append({'source':'mHC: Manifold-Constrained Hyper-Connections','version':'2512.24880v2',
  'url':'https://arxiv.org/abs/2512.24880v2','pdf_sha256':sha(C/'paper.pdf'),'page':p,
  'status':'printed_page_text_read','text_sha256':sha(C/f'page-{p:02d}.txt'),
  'rendered':True,'rendered_image_actually_viewed':p in viewed,'image_sha256':sha(C/f'view-{p:02d}.png'),
  'read_date':'2026-10-22','observations':notes[p]})
p=R/'research/reading/mhc-v2-pages.jsonl';assert not p.exists()
p.write_bytes((''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rows)).encode())
normal=json.loads((D/'extraction-normalization.json').read_bytes())
assert normal['surrogate_code_units']==950 and len(normal['unresolved_code_units'])==18
summary={'pages_text_read':19,'pages_rendered':19,'pages_png_actually_viewed':viewed,
 'figures':8,'tables':5,'numbered_equations':20,'bibliography_items':h.bibs,
 'license':'arXiv nonexclusive distribution','license_url':h.licenses[0],'paper_pdf_sha256':sha(C/'paper.pdf'),
 'surrogate_pairs_joined':466,'unmatched_code_units_marked':18,'replacement_characters_added':0,
 'new_source_ranges_read':[{'path':'.references/glm53-primary-v1/transformers/modeling_glm5_next.py','start':209,'end':217}],
 'reread_source_ranges':[[218,331],[1279,1352]],'full_model_source_read':False,'v1_full_read_credit':False,
 'new_Datawhale_full_read_credit':0,'bibliography_linked_papers_new_full_read_credit':0,
 'author_training_reproduction':False,'fixed_Flash_two_class_execution_record':'flash-mhc-checks.json'}
(D/'reading-summary.json').write_bytes((json.dumps(summary,ensure_ascii=False,indent=2)+'\n').encode())
cache=[{'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(C.rglob('*')) if p.is_file()]
(D/'cache-inventory.json').write_bytes((json.dumps(cache,ensure_ascii=False,indent=2)+'\n').encode())
print(json.dumps(summary,ensure_ascii=False));print('cache_files',len(cache))
