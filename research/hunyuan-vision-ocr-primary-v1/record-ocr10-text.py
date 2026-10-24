from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-vision-ocr-primary-v1';pdf=C/'papers/ocr10-v2.pdf';sha=hashlib.sha256(pdf.read_bytes()).hexdigest()
notes={
1:'摘要与总览图区分感知/语义任务；图中指标有OVERALL/NED/COMET等不同量纲，图例和数值归属待原页目视，不作同一综合分。',
2:'引言比较传统流水线、局部识别与统一VLM；减少模块间误差传播不等于所有视觉、语言或结构错误都消失，也不能由1B直接推出任意设备低延迟。',
3:'三模块名义规模0.4B视觉+0.5B语言+MLP；约200M样本与分阶段token预算不是相同计数。表1颜色符号在抽取中丢失，须看原页。',
4:'相关工作覆盖检测/识别、通用VLM与OCR专用路线；被引论文列表不产生其通读信用，也不把作者对全部旧模型的分类直接当普遍定论。',
5:'架构图连接native-resolution ViT、adaptive MLP、Hunyuan0.5B和多任务提示；视觉初始化SigLIP-v2-400M，保持比例仍受实际像素/序列上限约束。',
6:'XD-RoPE拆为文本、高、宽、时间四子空间；spotting输出名为quad却定义左上/右下两顶点，坐标归一到0–1000。学习型pooling具体操作待源码核，不能自行补公式。',
7:'整页解析提示忽略页眉/页脚且要求阅读顺序，表格HTML与通用提字的Markdown不同；字幕任务输入截图，不能据此证明跨帧时间推理。',
8:'数据合成描述RTL、长段落、几何/光照扰动以及同源跨任务复用；200M图文对和130+语言属于作者训练语料报告，不是公开可复现的数据清单。',
9:'四预训练阶段中的Stage1只训ViT/adapter、LLM冻结；若纯文本样本没有图像支路，其维持语言能力的梯度路径需额外机制，论文文字不足以解释。',
10:'Stage1–4预算50/300/80/24B，长度8k/8k/32k/32k；RL数据过滤低多样性、零奖励方差和过易/过难，不能把名义batch直接当有效更新样本数。',
11:'spotting匹配后采用1-归一编辑距离，漏/多框计0；一一匹配和阈值细则未充分给出。GRPO式按整序列简写，实际token聚合待实现；900张内部测试按九类各100。',
12:'OmniDoc/Wild与DocML条件不同；表4text列向下、其他多列向上。DocML声称14语种且including清单列13项，未据此猜第14种。IE768例30类、字幕1000与OCRBench1000分开。',
13:'表5/6文本抽取行列错位须图像核对；COMET不是逐字准确率。作者也承认小语言模型翻译弱于感知，建议串联MT7B，不能把端到端当禁止任何模块组合。',
14:'结论仍把更高分辨率、多页与端侧列后续目标。文献中Mistral OCR指向mistralocr.com，不能仅凭标签认定官方API版本；Qwen3VL文字引用与Qwen2.5报告关联待核。',
15:'相关引用列含OCRBench重复条目及不同专用模型；仅阅读参考文献文本，不给这些外链论文信用。',
16:'引用含GRPO、RoPE、SigLIP2和Hunyuan0.5B，可作为采用路径线索；本报告引用不替代这些方法的条件与实现。',
17:'参考文献尾部有同一文档解析综述的a/b版本记录；后续应去重，不把条目数当独立研究数量。',
18:'附录A给双语任务提示且建议中文以稳定评测；表7抽取中文行次与公式混排，正式采用提示须看原页或固定推理代码。',
19:'30类IE按15卡证+15票据列举；RL附录明确无显式KL，与正文通式要分开。图中all-one reward统计分母未充分定义，不能直接读成组内8答全对率。',
20:'RL表9提供Adam/constant/ZeRO3、8e-7、global512、prompt6144/response16384、KL0、T0.85/N8等，待原图对齐。提升92.5→94.1是作者RL消融，不是本书复现。',
21:'表10是OmniDocBench裁剪元素子任务，TEDS/结构TEDS与CDM分开；不能将裁剪成绩与整页表4直接混成同任务提升。',
22:'艺术字spotting示例使用两角点归一框；示例文本与图注已读，输入与框的视觉对应另核。',
23:'稠密三栏剧院文本列大量ref/quad；首次合并输出中段截断后已单独重读完整页。抽取的标签/列序交织不是原始可直接解析的生成日志。',
24:'古籍截图示例同时包含界面按钮和竖排正文；存在空ref与断字抽取，需原图区分PDF字体损失和模型错漏。不能把图注Robust当独立评测结论。',
25:'复杂数学解析含公式、图位置pFig/quad与说明，末尾展示文本截断；只给精选案例，不推断长度上限或完整任务通过率。',
26:'课程表HTML有rowspan/colspan与印刷弯引号、断行；示例可说明结构关系，但印刷文本不能直接当机器可执行HTML样本。',
27:'铭牌表含多行合并、单位和图位置；识别数值、单位以及结构归属应分别判定，示例不成为本书原创训练数据。',
28:'Wild示例是拍摄后长文解析，展示长段角色游戏材料；其中命令仅是被识别文本，不执行、不引用作本项目指令。',
29:'现实场景四段短字串覆盖招牌/装饰字体/繁简混排；没有失败分母，不能把所展示案例的准确性推广到所有场景。',
30:'DocML示例含法/意/西语和重音字符；文字抽取有组合附加符号，字符级评分应先约定Unicode规范化，不能任意删除重音。',
31:'流程图输出Mermaid节点与边，语义连接、节点标签、可解析格式是三个检查对象；不把代码样式文本直接执行为研究动作。',
32:'图表输出包括双序列统计与五数概括，单位和系列映射不能由字符正确率替代；本书不将示例数字视为真实业务数据。',
33:'翻译示例混有标题、作者、数学符号与长篇正文，跨语言保真和结构保留需独立测量；示例中被翻译论文不计实际阅读。',
34:'IE示例按指定字段抽值并尝试JSON；印刷引号/代码栏包装不证明严格JSON合法性。只记录字段与结构教学点，不转录票据标识。',
35:'字幕展示来自三张静态截图，含中英文换行；提取截图字幕不等于识别完整视频时间线。',
36:'文档/图表VQA三个短答案分别依赖文字与数值/系列比较；只有作者精选可视例，不能宣称独立复现或鲁棒性测试。'
}
assert set(notes)==set(range(1,37));rows=[]
for page,note in notes.items():
 p=C/'papers/ocr10-v2-pages'/f'{page:03d}.txt';rows.append({'paper':'HunyuanOCR Technical Report','version':'2511.19575v2','pdf_sha256':sha,'page':page,'text_path':p.relative_to(R).as_posix(),'text_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'status':'full_extracted_text_read','observation':note,'visual_status':'not_yet_reviewed_in_this_record','external_references_read_credit':0})
p=R/'research/reading/hunyuan-ocr10-pages-v1.jsonl';assert not p.exists();p.write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rows),encoding='utf8')
f=R/'research/reading/hunyuan-vision-ocr-files-v1.jsonl';added=[]
for name,note in [('config.json','1.5嵌套text_config，H1024/24层/Q16/KV8/head128；长度131072，视觉27层H1152/patch16/merge2；不能H/Q推头维。'),('v1.0/config.json','1.0平铺文本字段，长度32768；视觉token预算4096/序列16384，1.5升为16384/65536，维持基本宽深不等于字段或加载器完全相同。'),('preprocessor_config.json','1.5同时有max_pixels16777216与size.longest_edge4194304；字段优先级必须查实际processor，不能仅凭较大数宣称此加载路径4K。'),('v1.0/preprocessor_config.json','1.0 max_pixels4194304、patch16/merge2、相同均值方差；像素预算与LLM视觉token数不是同一量。')]:
 p=C/'hf'/name;added.append({'path':p.relative_to(R).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'status':'full_json_text_read','scope':'All fields in this small config; no model or processor execution','observation':note,'full_paper_credit':0,'Datawhale_credit':0})
with f.open('a',encoding='utf8',newline='\n') as out:
 for x in added:out.write(json.dumps(x,ensure_ascii=False)+'\n')
print({'OCR10_text_pages':36,'config_files_read':4,'visual_pages_not_yet_verified':True,'OCR15_text_not_yet_read':True})
