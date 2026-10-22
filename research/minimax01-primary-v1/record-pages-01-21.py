from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/minimax01-primary-v1'
notes={
1:('Text/VL和图1三组指标、1M训练与4M外推分开；已核图中IFEval89.0。','图1不是全部任务逐项领先证明；README89.1与图中89.0待对照后表。'),
2:('7个Lightning后1个softmax、456B/45.9B与8卡640GB量化预算构成设计约束。','8卡单节点不是一张消费GPU；训练和推理预算不可混用。'),
3:('图2比较预填充；自家和Llama用8卡H800/W8A16，其余走官方API，且去离群再二次拟合。','不能把混合服务/本地条件的曲线写为控制变量充分的架构加速比。'),
4:('图3是80层、64头128维、GQA组8、32选2与门控/归一化/DeepNorm；正文RoPE基数10000。','发布README所写10000000与这里不同，须查长上下文阶段和固定配置，暂不直接判笔误。'),
5:('图4比较7B dense与激活2B/总24B MoE；式1先TopK掩分数再softmax；token-drop受容量限制，全局路由跨EP同步。','总参数、激活参数、相同FLOPs三口径分开；辅助loss写1/E需沿原定义，不套别处系数。'),
6:('图5及式2/3通过矩阵结合律解释状态K转置V；因果场景需要前缀状态。','去掉softmax才可交换括号。原文单步softmax复杂度O(nd²)待独立按矩阵维数核算，不能照抄成一般公式。'),
7:('式4—9分离块内因果左积和块间旧状态；复杂度保留B项。已回看公式像素。','式9求和下标j但被加项印成km/vm，矩阵K1转置V1对应逐j求和；基础推导明确省略激活/门/归一化，不等于完整模型。直接串行递推不等于数学上不能并行scan。'),
8:('算法1先用旧KV算块间输出再更新；表1是忽略embedding等项的缩放实验计算口径；70M到7B、8192上下文。','整除n/B只是伪代码假设，原创实现应覆盖末块；不能以表1参数式替代真实发布配置计数。'),
9:('表2与图6给特定实验下的loss/模型规模/token幂律；固定学习率3e-4和4M-token batch。','拟合省掉不可约loss项，指数及预算单位须保留，不能作为任意规模精确预算或普适最优配比。'),
10:('图7显示纯线性在NIAH明显落后，混合补回；图8是3B/H800训练TGS随长度的比较。','原文将纯线性概括为不适合LLM范围过大；只能支持所测架构/任务；图8不是生产decode速度。'),
11:('表3、4核混合替代架构与窗口；混合Lightning的NIAH和吞吐具有优势。','并非每指标领先：表3 hgrn2 CSR49.87>49.55；表4窗口PIQA/WG等有更高项。正文all metrics须改为具体任务结论。'),
12:('式11固定一个query逐个扫描历史，式12跨token保留KV；消融规模28B/激活5B和后续60B不同。','softmax扫描工作向量O(d)不等于全部可访问历史或KV cache只O(d)，不能用这两个工作状态大小直接证明信息容量/检索优劣。像素核清错序码元。'),
13:('表5前两行比较注意力，后两行比较归一化；式13同时约束总参数与计算预算。','PostNorm并非all metrics：WG65.4<65.5；两组不同规模，不能横向当同一训练对照。'),
14:('式14像素为d+aPact^alpha+bT^beta+c(PactT)^gamma；从小规模到9.3B拟合失准后加交互项。','这组系数未全部给出，不能复现最优456B选择；1500—2500 H800是作者动态集群，不是本项目实测。'),
15:('图9重叠token分组计算与通信；EP/ETP/EDP为专家独立划分，两种world_size分解需一致。','PP不减少激活的措辞依调度/活跃microbatch条件，教学应说明本方案瓶颈，不能当任何PP的普遍定律。'),
16:('图10少分组会空闲，过细会调度/CPU瓶颈；作者称MoE纯通信开销降低50%。','50%不是全模型速度翻倍。后续packing须保持样本间隔离，拼接本身不保证语义正确。'),
17:('图11在整段packed序列上按各样本offset切varlen因果/非因果区域；LASP串行跨rank传状态。','2025报告描述的框架缺口不能冒充当前库状态；打包不能跨样本累计状态。'),
18:('图12对照send-recv链和本地前缀/AllGather/全局前缀；带衰减和末块padding。','AllGather改变通信与临时存储；局部和必须按rank顺序及衰减合成，不是任意求总和。'),
19:('LASP+三步续文及256分块varlen；推理另列融合、拆prefill/decode、多级padding等。','speed达到1/N的措辞易混时间与速度；保留作者有界结果，不能直接许诺任意卡数线性加速。'),
20:('两CUDA流分派长度1和较长输入；新增32/64/128块减少缓存后短增量padding。','100→50ms是作者特定混合batch例，不是本书实测；最少padding也未必最低真实延迟。'),
21:('StridedBatchedMatmul、Hopper WGMMA/TMA及H20推理MFU；进入预训练语料说明。','“正在实现/目标”与已完成报告分开；95%和<12%的注意力延迟比例口径含FFN比较，不能当同一整网组成简单相加。')
}
viewed={1,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18}
out=R/'research/reading/minimax01-v1-pages.jsonl';assert not out.exists()
rows=[]
for page,(point,caveat) in notes.items():
 text=C/f'page-{page:02d}.txt';png=C/f'view-{page:02d}.png'
 row={'source':'MiniMax-01','version':'2501.08313v1','url':'https://arxiv.org/pdf/2501.08313v1','printed_page':page,'status':'full_page_text_read',
 'read_scope':'本页全部抽取正文、公式及图表文字已读；像素范围另记，不等于全论文已完成。','knowledge_points':[point],'technical_caveats':[caveat],
 'text_sha256':hashlib.sha256(text.read_bytes()).hexdigest(),'page_png_actually_viewed':page in viewed}
 if page in viewed:row['png_sha256']=hashlib.sha256(png.read_bytes()).hexdigest()
 rows.append(row)
out.write_bytes((''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rows)).encode())
(D/'reading-progress.json').write_bytes((json.dumps({'paper_pages':68,'text_pages_read':list(notes),'page_pngs_actually_viewed':sorted(viewed),'next_printed_page':22,'whole_paper_full_read':False,'upstream_code_executed':False},ensure_ascii=False,indent=2)+'\n').encode())
print(json.dumps({'text_pages':len(rows),'page_pngs_viewed':len(viewed),'whole_paper_full_read':False}))
