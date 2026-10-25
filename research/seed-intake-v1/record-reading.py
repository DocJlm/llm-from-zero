from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;C=R/'.references/seed-intake-v1'
def lock(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def save(p,x):
 with p.open('x',encoding='utf8',newline='\n') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
paper_notes=[
 '主模型200B总/20B激活；摘要的Codeforces55.0须回表确认pass@8，不能直接称单次成绩。图1各基准采样协议不同。',
 '介绍区分训练数据、算法和系统；32B代理/150B消融不能当200B最终模型。Codeforces近期12场协议与Elo不同。',
 'STEM清理后100k；最差样本仍对的题视为过易；疑似错参考由人工核验，模型一致只是复核触发。',
 '逻辑22类生成约10k；偏好数据按方差/难度筛；BeyondAIME100题与训练材料分开，结构改造说明非完整去重证明。',
 '表1的456条特选不稳定难例，82.7与99.3不能外推总体；2^19与524288需要数学等价判定，推理验证器仍非绝对保证。',
 'SFT400k实例，300k可验证/100k非可验证，32k截断、两轮、学习率2e-5到2e-6；不是400k唯一题。',
 '价值预训练、双GAE、长度lambda、动态采样、非对称裁剪、token归约、正例NLL及在线分布调整；需明确最大化/最小化符号与未公开超参。',
 'HybridFlow/Ray角色、SRS部分续生成/版本、FP8与并行分工；SRS alpha与长度GAE alpha不是同一配置。报告无完整重建调度与校正源码。',
 '表2抽取发生错行，已看原图；数学32响应、GPQA8响应、Codeforces avg@8/pass@8分列；SWE-bench星号为内部沙箱范围。',
 '图2两行整数标签各合97；8%胜率定义模糊不换算。RFT58到54为有限对照，150B-MoE限步数，算法排序不可普适外推。',
 '结论重复主报告成绩与未来奖励方向，没有补充独立验证或完整公开权重证据。',
 '贡献人员名录已读，不用名单数量推断模型训练资源或能力；与仓库PDF名录局部不同。',
 '参考1至20提供VAPO/DAPO/HybridFlow/ByteCheckpoint等接续线索；引用出现不构成这些论文已读，参考年份不直接作版本发布时间。',
 '参考21至23为GPT3/GPT4/CoT，既有研究可按原记录复用；本页不新增这些论文通读信用。',
 '附录A/B说明验证器案例及创作展示；精选案例不是独立总体评测。',
 '表5闭式与递推在n>=1成立；整数代数对和长度1至10枚举交叉核验；n=0不能外推为真实空序列数量。',
 '表6为虚构公司模型对话，答案注明篇幅截断；不可把模型角色自述当真实公司内部方法或产品事实。',
 '表7为创作拟碑，含仿真考古/收藏叙述；不作真实文物、历史或宗教事实证据。',
 '表8为历史人物创作独白，不是历史真实性验收或代表性创作质量评测。'
]
rows=[{'source':'Seed1.5-Thinking','version':'arXiv:2504.13914v3','url':'https://arxiv.org/abs/2504.13914v3','read_date':'2026-10-26',
 'status':'full_text_read','file':lock(C/'papers/2504.13914v3.pdf'),'read_scope':'19/19页文字逐页读完；实际查看原页1,5,7,9,10,16,17,18,19，共9页，覆盖2图和表1至8。其余页未另看PNG，不称19页图像全看。',
 'page_observations':[{'page':i+1,'note':note} for i,note in enumerate(paper_notes)],'execution':'42项原创标量/整数/有限枚举检查；0模型前向/反向/更新；不复现Seed/VAPO/DAPO训练'}]
rows += [{'source':'Seed repository PDF identity comparison','version':'7faa16ca6a169b8a1e221e7fb5b0f5e1705415f0','status':'partial_read','file':lock(C/'repos/Seed-Thinking-v1.5/seed-thinking-v1.5.pdf'),
 'read_scope':'首面标题摘要片段与第16页原图；机械文本差异映射全部19页，不等于重新通读。',
 'knowledge_points':['仓库文件名保留旧名，但PDF正文已经是Seed1.5-Thinking；不能凭文件名断言旧内容。','与arXiv v3字节不等；移除侧栏、命名/空白归一后17页文本相等，第12页名录局部不同，第16页为抽取/布局差异；两版第16页公式实际看图一致。'],
 'duplicate_policy':'本批只给v3一份报告全文信用，不给仓库副本第二份信用'},
 {'source':'Seed-Thinking-v1.5 README','status':'text_read_visual_pending','file':lock(C/'repos/Seed-Thinking-v1.5/README.md'),
 'read_scope':'完整README文字/表格与链接，独立performance.png未另检查；仓库树只作文件发现。','knowledge_points':['README旧名称与PDF正文新名并存。','Codeforces avg@8与pass@8分列；仅介绍/PDF/图片不能证明完整训练代码或权重已开放。']},
 {'source':'Seed-OSS README','status':'partial_read','file':lock(C/'repos/seed-oss/README.md'),'read_scope':'物理行1–180，至Base基准表coding开头；其余表格、推理/预算代码和LICENSE正文未读。',
 'knowledge_points':['README给36B、64层、80/8/8头、head128、hidden5120及512K声明，HF配置与实现尚未核，不能默认head_dim=hidden/num_heads。','woSyn描述针对合成指令数据，不可推成完全无任何合成数据；部分基准更好不代表所有指标更好。','2025/08/20仓库News与2025/08/21官方博客目录日期分别保留。']},
 {'source':'Doubao1.5-pro official article','status':'text_read_visual_and_audio_pending','file':lock(C/'pages/doubao-1.5-pro.html'),'read_scope':'网页正文：web文本起始至动态分辨率、派生正文后续至结尾；图片/视频/音频演示未核。',
 'knowledge_points':['9T同分布稠密/MoE阶段对比与Llama3.1的15T最终结果不是同一控制；所谓7倍是作者所述等效性能杠杆，不是本文推理时延实测。','prefill/decode的Attention/FFN瓶颈分开；W4A8、TP/EP是作者设计说明，不能从网页重建全部系统。','主文未给完整总/激活参数，不能借用Thinking的200B/20B补齐；视觉2.4B编码器也不能套到后续Seed1.5-VL的532M。']},
 {'source':'Seed official portfolio and blog indexes','status':'index_text_read','files':[lock(C/'pages'/name) for name in ['portfolio.html','research.html','blog-foundation.html','blog-visual.html','blog-audio.html']],
 'read_scope':'当前呈现的目录条目和日期，不宣称翻页后的全部历史，未因目录出现而记报告已读。',
 'knowledge_points':['区分1.5/1.6/1.8/2.0/2.1、开放模型、代码扩散、视觉生成、声音与空间分支。','Seed1.8组合页为12月17日、博客目录为12月18日，分列；Seed2.0发布2月14日而研究目录卡片6月30日，不混成同一时间。','Recycler/系统/机器人/生物条目仅是线索，后续按本书教学需求判断采用范围。']},
 {'source':'Seed1.6/1.8 historical landing pages','status':'page_shell_only','files':[lock(C/'pages'/name) for name in ['seed1.6.html','seed1.8.html']],
 'read_scope':'返回的页面仅导航/页脚，无模型技术正文；不算对应版本已读。','knowledge_points':['改用官方博客/模型卡接续，不能拿通用页脚的最新型号替代旧版内容。']},
 {'source':'Seed1.8/2.0/2.1 model cards','status':'cached_not_read','files':[lock(C/'papers'/name) for name in ['seed1.8-card.pdf','seed2.0-card.pdf','seed2.1-card.pdf']],
 'read_scope':'仅公开URL、PDF文件头和SHA；正文/图表未读。','knowledge_points':['web工具分别遇超时/13MB长度限制，直接下载同一官方公开URL成功；不是模型权重，也没有由缓存赋予阅读信用。']}
]
with (R/'research/reading/seed-intake-v1.jsonl').open('x',encoding='utf8',newline='\n') as f:
 for row in rows:f.write(json.dumps(row,ensure_ascii=False)+'\n')
save(D/'reading-summary.json',{'records':len(rows),'new_full_paper_reading_credit':1,'text_pages':19,'arxiv_original_page_images_viewed':[1,5,7,9,10,16,17,18,19],
 'repository_original_page_images_viewed':[16],'figures_inspected':2,'tables_inspected':8,'new_Datawhale_reading_credit':0,'other_reports_cached_unread':3})
print(json.dumps({'records':len(rows),'paper_text_pages':19,'arxiv_images':9,'extra_repository_image':1,'new_full_paper_credit':1}))
