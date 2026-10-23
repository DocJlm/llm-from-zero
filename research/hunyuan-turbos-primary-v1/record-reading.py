from pathlib import Path
import json,hashlib,re
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-turbos-primary-v1'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def put(p,x):
 with p.open('x',encoding='utf8',newline='\n') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
notes=[
'摘要的560B/56B、16T、256K和图1先作作者报告值；图1Arena柱标1356而轴含百分位，不与其他百分比柱直接平均。',
'128按57Mamba+7Attention+64FFN分块计；32专家的简介含糊须用表1的32专用另加1共享限定。自适应输出不是用户指定模式的同义词。',
'50%生成词元与1.8倍解码速度来自不同比较；不能相乘当整体性能提升。fp32状态是独立精度选择。',
'URL去重、块剪裁、主题分类、抽取、语义去重分阶段；128是Attention/FFN/Mamba各算一层。AMF/MF均含相等M/F，无法直接还原57/64，保持未知。',
'表1明确1共享+32专用选2，H5120、Q64/KV8、Mamba64头/16组、d_state128/chunk128；未给SSM投影头维。退火300B、4K、约9M batchtokens，最低lr5e-6。',
'长文新增30B/20B、3:1短长混合、alpha50/1000；16T不能直接代替全部阶段总量。基准few-shot配置各异，正文称最大总参数但表中DeepSeek671B大于560B。',
'已看表2原页：25行基准，提取文本错位不能按前一行绑定数值。MGSM77.64低于三个对照；CRUX-O75.88低于79/77；不能把编码总体描述当逐行胜出。',
'图3把自适应教师与非推理数据共同送入Fusion SFT，再弱点迭代SFT、推理GRPO、通用GRPO；正文列模块的边界与图中四步需对应。',
'13类SFT素材共3M；推理样本统一problem/response而非必须system标签，长输出不保证正确；非推理数据直接进入SFT。',
'先短答试算，失败交T1续写，直到正确后串联失败与成功轨迹；原文未给最大重试数。自适应奖励、长度惩罚没给可复现完整公式。多裁判仍需人类校准。',
'20万偏好/93%以上一致性是作者标注指标；参考只作开放任务语义锚点。判答模型、代码沙箱、领域规则三者不能互换。36语言/千并发不等于本实验服务。',
'30万推理RL按代码:数学:逻辑科学2:2:1；16万通用指令阶段继续10%推理混合，保留比例分母未知。800K代码样本分配不是公开数据。GRPO英文展开误写，按原方法另核。',
'token级损失、K3裁到0..10、正优势BON、温度1、丢零优势样本均缺完整联合公式。相对归一化可让绝对坏答正优势，组调整细节未知。',
'表3日期2025-05-18，TurboS-20250416分1356、CI±7、4863票；表中Rank并非简单按分值排第几，须与附录UB/StyleCtrl两列对应。',
'表4为23基准，AlignmentBench/MTBench原量纲10须先转100再平均；MGSM等预训练表不能混入此表。HumanEval89低于全部六对照；保留反例。',
'6000题含30%STEM，每请求5次，表5平均输出1207.8/2283.5/2979.2只支持词元比；缺同任务质量、tokenizer、输入/延迟/价格匹配。图4顺序传状态与并行局部贡献归并需仿射推导。',
'Angel-RL/AngelPTM/AngelHCF是报告所述系统，当前三仓库未给完整实现；采样INT8与状态FP32可共存。35%-45%词元减少是另一精度对照，无充分统计不能当保证。',
'结论重复宣称性能/低成本；本书保留对应实验条件，公开资料不足以原样复现全模型、数据和系统。',
'作者名单第一部分实际读过；只用于版本对齐和来源署名，不增加技术方法信用。',
'作者名单续页实际读过；多栏抽取顺序会制造大量词序差异，不能当架构更改。',
'作者名单结尾实际读过；姓名出现两次或顺序变化不是模型版本证据。',
'参考文献首段含GQA、Mamba2、评测与DeepSeek；读到参考条目不等于通读被引论文。',
'参考续段定位Mamba、CRUXEval、GPQA、生成评测；保持阅读层次，不将引用列表算新原文已读。',
'参考中AngelPTM、WizardArena、DeepSeekMath和NTK链接是后续采用实现核查线索；本批未自动扩成全参考书目通读。',
'参考末页中Qwen3、Magicoder重复版本需去重；DAPO年份/URL断词不作为新方法差异。',
'已看附录图5：Rank*(UB)=7、StyleCtrl=13、score1356；20250226旧TurboS单列，勿合成同一checkpoint。图像不是239行全榜，画面只展示一部分。'
]
base=json.loads((D/'extraction.json').read_bytes())[0];assert len(notes)==len(base['page_texts'])==26;visual={1,4,5,7,8,14,15,16,17,26};rows=[]
for item,note in zip(base['page_texts'],notes):
 p=item['page'];row={'source':base['path'],'source_sha256':base['sha256'],'page':p,'text_sha256':item['sha256'],'status':'full_page_text_read','visual_checked':p in visual,'observation':note}
 if p in visual:row.update(visual_path=(C/'TurboS/report-github'/f'view-{p:02}.png').relative_to(R).as_posix(),visual_sha256=sha(C/'TurboS/report-github'/f'view-{p:02}.png'))
 rows.append(row)
with (R/'research/reading/hunyuan-turbos-pages-v1.jsonl').open('x',encoding='utf8',newline='\n') as f:
 for row in rows:f.write(json.dumps(row,ensure_ascii=False)+'\n')
files=[]
for rel,scope,note in [
 ('TurboS/README.md','full_text_and_three_linked_images','摘要top8与正文top7保留；三张图实际查看；与报告表3/4指标相符，不能直接拿排行作当前值。'),
 ('TurboS3/README.md','full_text_via_read_TurboS_base_and_all_unified_differences','同一TurboS标题和摘要；去掉引用段，PDF相对链接拼写和三Figures路径均不在固定两文件tree中。不能按仓库名登记新代架构。'),
 ('T1/README.md','full_text_and_three_linked_images','2月中型底座preview与正式TurboS底座分开；96.7%仅后训练算力；2倍速度与50%稳定性缺完整测量定义。'),
 ('T1/README_EN.md','full_text_and_same_linked_images','中英文技术描述一致，原有拼写/排版不作额外证据；图表对照来自官方结果与内部测评混用，版本/预算未统一。'),
 ('official/release-history.decoded.txt','partial_lines_24_160_and_416_505','核2026下线、HY2.0的2025-11-09/11-11发布、2025-03-21 T1与2025-02-26固定TurboS；其余产品未完整通读。'),
 ('official/retirement.decoded.txt','partial_lines_24_130','核2026-06-22所列语言API下线及09-30原平台停服；不是对所有腾讯服务一概断言。'),
 ('official/t1-release.decoded.txt','complete_short_announcement_body_lines_18_26','发布事件日期2025-03-21，正式T1依TurboS；不从新闻补参数、权重或完整RL公式。')]:
  p=C/rel;files.append({'path':p.relative_to(R).as_posix(),'sha256':sha(p),'scope':scope,'status':'read_with_explicit_scope','observation':note})
with (R/'research/reading/hunyuan-turbos-files-v1.jsonl').open('x',encoding='utf8',newline='\n') as f:
 for x in files:f.write(json.dumps(x,ensure_ascii=False)+'\n')
v=json.loads((D/'version-alignment.json').read_bytes());v2=json.loads((D/'v2-extraction.json').read_bytes());mapped=[]
for x in v+[{'other':v2['path'],'differences':v2['differences'],'ratio':v2['ratio']}]:
 mapped.append({'other':x['other'],'raw_difference_blocks':len(x['differences']),'all_difference_blocks_actually_read':True,'matched_text_reuses_read_base':True,'full_read_credit_added':False,'pixel_equality_claimed':False,'alignment_ratio':x['ratio']})
old1=json.loads((D/'extraction.json').read_bytes())[1];old2=json.loads((D/'extraction.json').read_bytes())[2];same_text=all((R/a['path']).read_bytes()==(R/b['path']).read_bytes() for a,b in zip(old1['page_texts'],old2['page_texts']));assert same_text and old1['sha256']!=old2['sha256']
put(D/'version-review.json',{'passed':True,'primary_full_text_pages':26,'primary_actual_visual_pages':sorted(visual),'variants':mapped,'S3_and_TurboS_Figures_PDF_bytes_differ_text_pages_equal':same_text,'S3_not_supported_as_separate_model_by_checked_files':True,'differences_observed':['Older25page version header2025-05-20/top8, lacks architecture heading and AppendixA, adds verifier rejection-sampling sentence, author/layout edits','arxivv1 header2025-05-23, numbering/author changes','arxivv2 header2025-06-12 plus arxiv watermark only','arxivv3 header2025-07-08 plus watermark and author Yang Zhen reordered'],'arxiv_submission_dates':{'v1':'2025-05-21','v2':'2025-05-22','v3':'2025-07-04'},'image_views':{'TurboS_readme':3,'T1_linked_images':3,'T1_logo_only':1},'new_paper_full_read_credit':1,'new_Datawhale_credit':0,'not_read':['all papers in bibliography','whole cloud release-history article','all old-model migration lists','model-events page outside discovered snippets','all upstream training/framework source code']})
print({'pages':26,'visual_pages':10,'scoped_file_rows':len(files),'mapped_variants':len(mapped),'new_paper_credit':1})
