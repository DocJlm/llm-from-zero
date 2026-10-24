from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-vision-ocr-primary-v1'
def rec(p): return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def save(p,obj):
    with p.open('x',encoding='utf8') as f:json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')
notes={
1:'摘要把DFlash、数据工程和训练升级分开；6.37/2.14倍来自不同框架，不是跨设备普遍保证。页首July7与arXiv v3 September17须分别记录。',
2:'端到端OCR范围超过单页解析；Stage3升4K/128K、SFT/RL改善和推理加速是不同层面的改动，不能用名义1B代替完整部署资源。',
3:'相关工作区分局部裁剪流水线与整页模型，减少显式模块传播不等于不存在感知或结构错误；DFlash外链未因被引用而获得通读信用。',
4:'保留native ViT/MLP/0.5B骨干，新增分辨率支持；草稿一次并行提出再由目标核验，保分布须核实际接受/残差算法，最长前缀描述本身不是证明。',
5:'图2块内mask query非因果互见、只读锚点前目标状态、块间隔离；B16但loss只k1..15、K16、gamma7、5层/90.7M且称由目标末5层初始化，与当前指南随机初始化/K8不同。',
6:'图3有工程师反馈与工具校验，Agentic Data Flow不是无人校验的数据自动正确保证；字体覆盖、背景无字、失败样本和PDF证据映射各有作用。',
7:'331训练语言、七古文字形与跨页QA是不同数据覆盖维度；跨页问题筛掉单页可答者，需要实际单页反事实检查，不能仅由多图输入判跨页推理。',
8:'Stage1/2复用、只重新规划Stage3；SFT/RL数据分开且统一任务提示；候选难度用16rollout评估，不等于全数据都投入优化。',
9:'IcePop原式r为新旧train比，c为旧train/infer比，c乘策略项、mask同时作用策略/KL；分母是通过mask的有效token数，Z0跳过。不能混成response-mean或把[.2,5]当PPO clip。',
10:'解析reward分plain text与table/chart；表格0.5内容+0.5结构，chart置换不敏感。M0及多余元素处理在通式不充分；VQA语义一致与逐字符转写标准不同。',
11:'过长或尾部重复置0是训练奖励，不等于推理强制剪裁；三目的分组和五应用类别是不同组织维度。MORE评149语言，不是331语言全测。',
12:'CHAOS每页2–3个词单字符扰动，大小写不敏感整词命中，先页内再跨页平均；不能把漏报直接全归因于自动纠错，也不等于整页字符准确率。字幕此处称时间一致性，未给跨帧协议，旧版本是1000截图。',
13:'表2/3并排延迟/TPS/page-s；式12按sum latency归一，当前benchmark脚本page-s按wall归一，两者不能强行相等。跨模型分词不同，TPS不能直接横比；作者测量非本书实测。',
14:'表4按AR完成长度分桶，effective acceptance含bonus；表5表格更高接受与速度为条件观察，非接受数等于加速倍数；分桶未给样本数，不能简单平均重构总体。',
15:'并发表Latency列写t/c，是摊销间隔而非单请求响应时延；c1来自新930集，其余来自sweep。古文字表分archaic/mature且thinking模式不齐，非通用能力排名。',
16:'ChartArena8图类×EN/ZH按三样式平均，整体强但mindmap等未最佳；TableVerse专家组最佳不等于胜所有通用模型；DUDE54.64低于Qwen0.8B56.41。',
17:'MORE总体91.90不代表每列/每语言最佳；CHAOS14.15为表中最高但绝对低，不能宣称幻觉已解决。OmniDoc1.6与旧1.5口径不可直接拼趋势。',
18:'表13九类中Art/Ads/Screen/Video相对1.0下降，整体71.40上升；无字图1000例99.8%是独立内部集。公式匹配偏差是作者观察，未独立验证评价器。',
19:'表14译文分数与表15IE/字幕/OCRBench量纲不同；OCRBench860→861为1分，不是1个百分点。小幅提高无误差区间，不作显著性结论。',
20:'参考文献1–18是采用线索：OmniDoc/Chronicles/ChartArena/DUDE各自源；没有访问这些全文，不计通读。',
21:'参考19–38列不同VLM、speculative和DFlash研究；只能按明确书目识别，不能把此处简述当原论文精读。',
22:'参考39–58含训练加速、合成数据与OCR专用模型；SigLIP2初始化来自1.0正文，1.5此处架构引用主要ViT/NaViT，不能推断换了初始化。',
23:'参考59–78包括FlexAttention、IcePop、DAPO、StrucTab/SCRM与MORE；只在本书采用后才扩相应原文核查。',
24:'参考79–99标签存在版本映射问题，如Ovis2.6表用Ovis2.5报告、GPT5.2表引用GPT5系统卡；不把书目年当准确模型发布时间。',
25:'参考100–120；MistralOCR引用mistralocr.com身份仍须另核；未因所引框架或博客批量增加阅读状态。',
26:'附录从印刷页1重新编号，物理页26；阅读台账统一用PDF物理页，避免与正文页码冲突。',
27:'附录A仍未给adaptive pooling精确实现；B新JSON spotting；C编辑图像并记录前后词和框，链接benchmark不是本批数据集下载或执行。',
28:'完整提示表区分spotting两格式、parsing五类、IE三类、translation两类；忽略页眉页脚的文档任务不同于提取所有文本，不能混评分。',
29:'CHAOS原/改图三处高亮词展示视觉和语言先验冲突；只看这张构造示意，不认定所有500例标签、字体覆盖和可读性已核。',
30:'RL用KL loss.001而非reward KL；N16/T1/top-p1/top-k-1、TP1/FSDP/offload、16k总长。约30A100 BF16算力等价是作者描述，不是30张A100实装或8卡可复现声明。',
31:'Alg1按预测次序贪心挑未匹配GT最高IoU≥.5，非全局最优配对；空文本分母0与空图分支未在伪代码明定，需核实现。',
32:'Alg2按顺序对齐，缺侧空，正文M定义reference元素数与这里配对集合存在边界待核；VQA裁判只列question/gt/answer，不能说自动检查了像素。',
33:'翻译裁判仍未给debiased映射精确系数；表D2的ExpA以旧路线为起点但bs256/lr1e-6不同于1.0附录512/8e-7。C同时改lr/KL/n/data，不能单归因。',
34:'Alg3输入text并按字符切片，但正文称token；n<2*min_repeats导致短单字符8次重复不命中。图D1六指标独立坐标，曲线为作者实验，不能描成我方训练日志。',
35:'SFT→RL五任务表含七个数值维度，增量算术可核；ExpC/D数据变更，rewardmean不能直接作同分布因果比较。',
36:'古字与繁简/韩英石刻精选输出，罕字抽取曾有合法UTF16代理对分开编码，已保留原始和确定性合并版；不做古文字学逐字正确认证。',
37:'古诗/碑刻例可能受熟悉语言先验帮助，精选正确例不能替代扰动词负对照；输入图未逐字目视核。',
38:'树状图转Markdown层级与双轴统计表是结构任务；演示中的法律/行业文本仅为图中文字，不当当下事实或课程指令。',
39:'统计图含未标注精确数值的连续曲线；输出数值不能直接充当可靠业务数据，原图未逐点验证。',
40:'表格HTML含rowspan/colspan与负数换行；代码栏文本不是原始JSONL或可直接执行样本，未逐单元格看图。',
41:'长财务表和数表展示HTML结构；A/E历史/预测列与单位应保存，未据作者案例宣称真实数值或模型全部识别正确。'
}
assert set(notes)==set(range(1,42))
pdf_sha=rec(C/'papers/ocr15-v3.pdf')['sha256']
with (R/'research/reading/hunyuan-ocr15-pages-v1.jsonl').open('x',encoding='utf8') as f:
    for n,note in notes.items():
        p=C/'papers/ocr15-v3-pages'/f'{n:03d}.txt'
        f.write(json.dumps({'paper':'HunyuanOCR-1.5','version':'2607.04884v3','pdf_sha256':pdf_sha,'page':n,'printed_page':n if n<=25 else n-25,'text':rec(p),'status':'full_extracted_text_read','observation':note,'visual_record':'research/hunyuan-vision-ocr-primary-v1/visual-reading-v1.json','external_references_read_credit':0},ensure_ascii=False)+'\n')
visual10={
1:'总览翻译图写Gemini2.5Pro85.60，但表6写Flash85.60，型号冲突保留。',3:'表1支持/部分支持/不支持符号与成本定性描述已目视，不是金额实测。',5:'架构三模块与任务图像；native resolution不等于输入无上限。',8:'多语言/RTL/旋转合成图只说明构造维度，不构成本书训练样本。',10:'表2四阶段预算50/300/80/24B及8k/8k/32k/32k对齐。',11:'Eq1两侧clip对称1±epsilon，表3Doc/Receipt存在Baidu较高分。',12:'表4Text edit向下，其他成绩方向须看表头；Huny.042并非该列最好。',13:'表5/6错位行已按原图对齐；HunyOCRBench860低于三个列出的大模型；两DocML翻译列低于Qwen8B/235B。',18:'双语提示表视读，推荐中文；spotting两角点坐标不误写四角。',20:'图4reward约.58→.68而非.8；all-one约.14→.19而非.25；表9KL0、T.85/N8等已对齐。',21:'表10裁剪任务Huny四列最好，EN CDM.9706低于MinerU2.5 .9751。',26:'合并单元格例可说明rowspan/colspan，印刷弯引号不当原始可执行输出。',31:'流程图标签/边/语法分开看，布局差异不直接当语义错误。',32:'箱线图五数输出缺原始精确标签作核对；双轴百分比与数值系列不可混。'}
visual15={n:notes[n] for n in [5,6,9,13,14,15,16,17,18,19,29,30,32,34,35,36,38]}
vis=[]
for version,rows in [('ocr10-v2',visual10),('ocr15-v3',visual15)]:
    for n,note in rows.items():vis.append({'version':version,'physical_page':n,'image':rec(C/f'papers/{version}-render'/f'page-{n:03d}.png'),'status':'actually_viewed','scope':'Page-level figures, legends, equations and listed table rows; not exhaustive glyph-level certification of example images','observation':note})
for path,note in [
('vision/assets/hunyuan-vision-lmarena.jfif','历史榜截图RankUB tied#3，不是raw score第三；1200±14/1954votes/Preliminary/Proprietary可见。'),
('vision/assets/demo-recognition.jpg','花图问答由模型推测iris及可能品种，有保留语气；未独立认证物种。'),
('vision/assets/demo-multilingual.jpg','图中Male16/15/19/27，Female15/13/23/31，年份2005/2008/2012/2015；Spanish回答误读女性最低为10并答17，实际27−13=14个百分点。'),
('vision/inspection/multilingual-chart-crop.png','上条原图bbox(1390,0,1850,400)纯裁剪复核，女性2008=13与2005年标签可见；派生检查图不新增来源。'),
('vision/assets/demo-thinking-with-images.jpg','作者演示三次image_zoom_tool后search_web公开商场/酒店定位；没有执行图中调用，没有独立地址或细字全面核实。'),
('ocr/assets/HyOCR_1_5_teaser.media.png','实际LFS媒体已查看；三模块/4K标记/八任务例，非性能复现。')]:
    vis.append({'image':rec(C/path),'status':'actually_viewed','observation':note})
save(D/'visual-reading-v1.json',{'paper_pages':31,'upstream_demo_images':5,'derived_crops':1,'records':vis,'not_read_as_instructions':True})
documents={
'ocr/benchmarks/CHAOS-Bench/README.md':'500图500样本，ocr_ans是实际扰动词，origin_ans是原词；README展开名与论文不同，区域/整页可选未明确论文页均口径，不能当相同协议已验证。',
'ocr/docs/data_format.md':'A/B输入规范都取image列表首项，conv0轮；pack20480与cu_seqlens另算。文本token估计和视觉预算关系须查代码，缓存输入变化失效机制待核。',
'ocr/docs/training.md':'SFT/草稿随机训练/继续微调三入口；SAMPLE_BLOCK_NUM8与论文K16，随机初始化与末5层初始化不一致；v3小数据是在v1预训练后微调，不是只用14.7k从头超过1.02M。',
'ocr/docs/inference/inference.md':'统一CUDA13环境与旧分离环境链接分开；复用客户端/任务/后处理支持比较但不证明所有输出逐字相等。只读命令，未安装执行。',
'ocr/docs/benchmark.md':'H20 80GB/930列表/c1/T0/max8000；wall与sum请求latency分开记录，<.15%总token差不能证明逐样本相同/分布保持。不同系统需同时核输出质量、截断与失败。',
'ocr/docs/llama_cpp.md':'文档称上游PR28890/828fdf2/b11103，需采用时固定实现核验；block16对应最大15draft。M5Pro26请求是作者测量，decode升/prefill降，不迁移成任意PC的端到端倍速。',
'ocr/train_verl/README_en.md':'明确最小可运行脚手架不完全复现报告；七reward路由不同于十二inference prompt；parsing TEDS说明与论文1Dprobe/destyle不同，slowprocessor/vision token bias等须核采用源码。',
'ocr/LICENSE':'完整文本及Exhibit A已读；这是Tencent Hunyuan Community而非MIT/Apache，包含地域/分发/衍生与使用条款。本批只记许可身份，不复制上游源码、图片或权重进书仓库。',
'hf/dflash/README.md':'5层草稿绑定目标[1,8,15,22]，不能独立使用；Preview卡仍列旧develop路径/llama fork/仅vLLM加速，与当前仓库及论文不一致，部署以固定采用代码再核。'
}
rows=[]
for path,note in documents.items():
    p=C/path;rows.append({**rec(p),'status':'full_text_read','lines':len(p.read_text(encoding='utf8').splitlines()),'scope':'Complete downloaded document text and code examples read; linked implementation and services not executed','observation':note,'full_paper_credit':0,'Datawhale_credit':0})
p=C/'ocr/HunyuanOCR_v1.0/README_v1.0.md'
rows.append({**rec(p),'status':'partial_text_read','lines_read':[1,90],'observation':'只读开头版本介绍与功能/发布范围；不能以根1.5 README替代归档1.0全文。','full_paper_credit':0,'Datawhale_credit':0})
f=R/'research/reading/hunyuan-vision-ocr-files-v1.jsonl'
with f.open('a',encoding='utf8',newline='\n') as out:
    for row in rows:out.write(json.dumps(row,ensure_ascii=False)+'\n')
print({'paper_text_pages':77,'paper_visual_pages':31,'added_complete_documents':9,'added_partial':1,'Datawhale_credit':0})
