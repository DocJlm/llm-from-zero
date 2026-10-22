from pathlib import Path
from html.parser import HTMLParser
import hashlib,json,re
R=Path(__file__).resolve().parents[2];C=R/'.references/sao-primary-v1';D=Path(__file__).resolve().parent
class Tags(HTMLParser):
 def __init__(self):super().__init__();self.bibs=0;self.license=[]
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if 'ltx_bibitem' in a.get('class','').split():self.bibs+=1
  if tag=='a' and 'creativecommons.org/licenses/' in a.get('href',''):self.license.append(a['href'])
h=Tags();h.feed((C/'paper.html').read_text(encoding='utf-8'));h.feed((C/'abstract.html').read_text(encoding='utf-8'));assert h.license and 'by/4.0' in h.license[0]
notes={
1:['摘要和图1：数学四项基线为工具SFT，编码基线为原30B；编码中间27在表2实为GRPO+DIS，不能统称同一vanilla对照。','arXiv提交为2026-07-08，页脚Under review Feb 2026保留为模板日期冲突；不据此改提交日。'],
2:['组内相对奖励等待最慢成员；单rollout与每优化步batch1不同。','单条轨迹可能跨版本，状态分布偏移不能只靠一个token比例彻底校正。'],
3:['图2按生成顺序画就绪队列/双侧比例带；全局batch等待仍可存在。','PPO与GAE预备式的索引上界需明确零/一基约定；按字面t=|y|求和为空，不能照搬成末动作无TD项。','pdftotext含隐藏latexit和巨大空白，已直接看整页PNG；HTML出现PDF未打印的hide/GRPO段，不混作同一页正式文字。'],
4:['DIS直接当前/行为logprob；正文闭区间但Eq3开区间；Eq1未写停止权重求导。','K2 critic更新、冻结attention并优化MoE是本组实验设计；没有保证任意任务有效。','token权重乘logp的计算图差异沿Lab131，不重复运行/授予新实验信用。'],
5:['表1中原Qwen w/python远低于w/o，SFT w/o的14.6/17.3也确实印在PDF；不擅自修数。','SAO与相应Qwen基线更好，但表中闭源/GLM4.7部分更高，不能扩成胜过每个模型。','Eq4/5跨观察连接动作状态；观察仍参与下一状态，环境随机性没有被数学消灭。','价值预训练强调扩大规模，但具体规模/消融不足以复刻。'],
6:['表2编码23→27→29.8，后两者差2.8个百分点。','math先TIR三epoch，coding直接Qwen3-30B-A3B-Thinking-2507；初始化不同。','batch128：G1覆盖128 prompt，G8覆盖16；critic K2与额外计算并非等算力对照。','epsilon math .3/5按Eq3为(.7,6)，coding .8/3为(.2,4)；接口若用端点需转换，不将另一读法冒充作者实际代码。','评测top-p1/temp1/max128k；数学50轮、编码300轮，16/4次评测平均pass@1不是pass@k。'],
7:['消融criticK1/全参数/running mean/VAPO；每prompt最近8个奖励仅这一基线。','EV分母Var(R)，常数偏差可被隐藏；冻结前后梯度范数差有参数集合差异。','图4(c)SAO裁剪比可峰至约.006，VAPO接近0；不能把不同损失的裁剪事件直接当统一计量。'],
8:['表3的69.75/90.62与表4的69.8/90.6为精度差，不算两次独立实验。','在线模拟奖励是质量与风格两个二元判断的乘积；候选集合最后阶段Academic换Classical，不止奖励偏好变化。'],
9:['在线running-mean窗口128最近奖励，与前面每prompt8不同。','图5阶段边界后SAO也下跌，早期running mean更高；最终恢复优势不能说全程每时刻更高。','受控模型裁判风格偏好实验不是现实用户在线适应的验证。'],
10:['相关工作/结论区分系统吞吐与学习效果，论文方法侧重后者。','参考文献1段实际读条目；未因引文列表授外部论文全文信用。'],
11:['参考文献第二页实际读；PPO/RLOO/异步系统/评测基准是方法锚点，当前不新增这些原文阅读。','书目OpenAI产品文章是引用资料，不触发安装/配置/调用授权。'],
12:['参考文献末页实际读；VAPO、SPO、GSPO等各有入口，不能从本书目推定其复现已完成。'],
13:['附录step平均与末token两种估值；前者全token训练，后者只末token训练，优势同一步广播。','lambda改按step数1-1/(alpha*nsteps)，不是原token长度；表5统一400步，不能与主实验最终表相减解释。','图6与表5显示所选token方案更好；时间粒度改变也改变监督，不能当任意环境普遍定理。'],
14:['SPO提及没有本页单独数字，不补造消融；局限明确30B/长任务，不能外推小模型/短轨迹/密集奖励。','依赖真实行为概率与训练critic；真实在线用户场景未验证。']
}
rows=[]
pdfsha=hashlib.sha256((C/'paper.pdf').read_bytes()).hexdigest()
for p in range(1,15):
 t=C/f'page-{p:02d}.txt';png=C/f'view-{p:02d}.png'
 rows.append({'source':'Single-Rollout Asynchronous Optimization','version':'2607.07508v1','url':'https://arxiv.org/abs/2607.07508v1','pdf_sha256':pdfsha,'page':p,'status':'printed_page_text_and_rendered_page_read','text_sha256':hashlib.sha256(t.read_bytes()).hexdigest(),'image_sha256':hashlib.sha256(png.read_bytes()).hexdigest(),'read_date':'2026-10-22','observations':notes[p]})
path=R/'research/reading/sao-v1-pages.jsonl';assert not path.exists();path.write_bytes((''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rows)).encode())
old=R/'labs/131-glm5-async-credit/cpu-run-v1/results.json'
if not old.exists():
 candidates=list((R/'labs/131-glm5-async-credit').glob('*/results.json'));assert len(candidates)==1;old=candidates[0]
oldsha=hashlib.sha256(old.read_bytes()).hexdigest();assert oldsha=='98883f1bb898d686d24e2d49d555be5ea59bca9ae2ecc04f72eca6905c906092'
summary={'pages_text_read':14,'pages_png_actually_viewed':list(range(1,15)),'figures':6,'tables':5,'numbered_equations':5,'bibliography_items':h.bibs,'license':'CC BY 4.0','license_url':h.license[0],'paper_pdf_sha256':pdfsha,
 'compaction_occurrences_in_HTML':len(re.findall('compaction',(C/'paper.html').read_text(encoding='utf-8'),re.I)),
 'old_lab131_result_sha256_verified':oldsha,'old_lab131_new_runs':0,'unofficial_reimplementations_used_as_author_evidence':False,
 'new_Datawhale_full_read_credit':0,'new_upstream_code_execution':False,'all_source_objects_http200':True}
(D/'reading-summary.json').write_bytes((json.dumps(summary,ensure_ascii=False,indent=2)+'\n').encode())
cache=[{'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted(C.rglob('*')) if p.is_file()]
(D/'cache-inventory.json').write_bytes((json.dumps(cache,ensure_ascii=False,indent=2)+'\n').encode())
print(json.dumps(summary,ensure_ascii=False));print('cache_files',len(cache))
