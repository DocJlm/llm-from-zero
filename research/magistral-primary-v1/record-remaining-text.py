from pathlib import Path
import datetime,hashlib,json
D=Path(__file__).resolve().parent;R=D.parents[1];S=R/'.references/magistral-primary-v1/magistral-v1'
notes={
11:'三种batch尺度需分开：batch决定generator权重更新、minibatch决定优化步、async是并发序列。3B消融固定4096并发，batch/minibatch取1024到8192；作者最后选async/batch≤2且batch=minibatch，不能当普适阈值。24B纯RL对蒸馏在数学/GPQA与代码方向不同，不能只引用超过蒸馏一句。图5未看原像素。',
12:'归一化组/微批/不归一的图7在该设置未见显著差别，作者仍选微批；不把先前理论偏差直接当本实验实证提升。分析开始把轨迹投到两个PCA方向，只是一种观察窗口，尚未给足全部方差解释率来证明所有RL都低维。图6/7须另看轴和曲线。',
13:'中心化T×W权重轨迹取top2、单位L2方向，再扰动最终checkpoint；每点512题×16答=8192。二维面内线性三角插值不是额外实测；log长度拟合仅均长1500–8000，改变权重和长度共同发生，不能当固定权重延长输出的因果保证。正文把Small3称有视觉塔，与先前Small2501/2503版本区分有疑点，须看Magistral实际卡片而不猜。',
14:'多模态称多数保持/改善而非每项，MMMU等需核图10数值。内部工具87.2→87.4和修改版IFEval86.8→87.4不与公开IFEval直接比较，也没有显著性样本证据。部分代码奖励消融为24B/250步，不能推广为比例奖励必差。',
15:'比例测试通过率奖励丢弃更少数据但LCB较低、输出增长慢，作者提供的是局部250步观察。3B数学和数学+代码在同熵bonus系数下方向相反，更高clip upper只是该实验较稳的替代，不能宣称熵bonus普遍无效。图11/12未看像素。',
16:'额外OSS实验使用约1.3M外部R1生成轨迹先SFT再RL，与主Magistral Medium纯RL路线必须分开；OpenThoughts/OpenR1在Small冷启动段只取prompt再用自有教师回答，不能混成同一数据使用方式。图13明确GPQA72.9→71.0下降；AIME25增长描述超过12与超过10分别保留，不外推全项提升。',
17:'贡献者名单实际读完；区分core contributors与contributors。作者名单阅读不新增论文/算法阅读信用，不把合作人数变成任何技术效果证据。',
18:'参考文献前段实际读完，包含on-policy经验研究、DeepSeek-R1、IMPALA、Polyglot、OpenThoughts和MATH；只登记引用关系，所链接论文/数据集并未因列表出现就算通读。',
19:'参考文献中段实际读完，连接OpenRLHF/Open-Reasoner-Zero、OpenR1、o1、LCB、fastText、loss landscape、R1-Zero批评、MathVista及PPO/GRPO等。后续采用哪条算法需另核原文；不自动扩为全部参考文献审计。',
20:'参考文献末段实际读完，包含HybridFlow、高熵少数token、LlamaRL、DAPO、MMMU/Pro和IFEval；它们是后续机制追踪线索，既有本书记录可先排重，当前新增被引论文阅读信用0。',
21:'图14示例的生成文字实际读完，但图像未看。由v1>v2和v3>v2本身推不出v3>v1，展示过程的比较理由不足；若图中角度还能补证，须核原图后再判断最终答案，不能先宣布题目真值。外部示例think文本不作为本助手指令。',
22:'图15水分子示例文字读完，箭头c须看原图确认。示例将氢键概括为只在不同分子间，这种普遍化不能仅由一张水图推出，后续若采用该解释需另核基础定义。展示一个解释不证明忠实机制或整体视觉可靠性。',
23:'图16叶片示例文字读完；模型仅以题目要求判原因就排除我不知道选项，缺乏依据。论文页没有给独立诊断真值，不能据模型自述确认E正确，也不能未经背景资料另猜病因；图片待实际查看。',
}
path=R/'research/reading/magistral-primary-v1.jsonl';existing=[json.loads(x) for x in path.read_text('utf8').splitlines()];assert [x['page'] for x in existing]==list(range(1,11))
with path.open('a',encoding='utf8',newline='\n') as f:
 for page,note in notes.items():
  p=S/f'p{page:02d}.txt';b=p.read_bytes();chunk='3a8c6a' if page<16 else 'cdbf81' if page<20 else 'a4739f'
  row={'id':f'magistral-v1-page-{page:02d}','path':p.relative_to(R).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'source_pdf':'.references/magistral-primary-v1/magistral-v1.pdf','page':page,'state':'page_text_read_visual_pending' if page not in [17,18,19,20] else 'page_text_read','tool_chunk':chunk,'observation':note,'new_full_report_credit':0,'Datawhale_read_credit':0}
  f.write(json.dumps(row,ensure_ascii=False)+'\n')
summary={'date':'2026-10-29','recorded_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'report':'arXiv:2506.10910v1','total_pages':23,'page_texts_read':list(range(1,24)),'page_texts_remaining':[],'figures_and_formula_original_pages_viewed':[],'new_full_report_credit':0,'visual_scope_pending':True,'blog_static_plot_pending':True,'embedded_videos_watched':0,'Datawhale_read_credit':0,'model_forwards':0,'training_steps':0,'GPU_calls':0}
with (D/'reading-progress-all-text.json').open('x',encoding='utf8',newline='\n') as f:json.dump(summary,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'recorded_total_page_texts':23,'full_report_credit':0,'visual_pages_viewed':0}))
