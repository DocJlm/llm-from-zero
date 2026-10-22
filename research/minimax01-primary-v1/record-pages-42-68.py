from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/minimax01-primary-v1'
notes={
42:('书目含ARC、verifier、FlashAttention1/2、SSD、早期线性注意力、ViT、DROP、Llama3、Switch及Zamba。','只读条目，不增加被引论文全文信用。'),
43:('书目连起初始化、Mamba、教材数据、视觉数学评测、MMLU/MATH、重复数据/Chinchilla、RULER与GPT4o。','这些是继续查采用概念的入口，不因引用出现就扩成本批全部论文复现。'),
44:('书目覆盖Mistral、TriviaQA、NIAH、缩放律、AI2D、NQ/去重、GShard、Aria/BLIP及RingAttention。','原参考链接与知识采用范围须分别记录；没有对所有外链进行下载通读。'),
45:('书目覆盖EvalPlus、OCR/DocVQA/MathVista/MMLongBench、AdamW、临界batch、重复数据、续训和FineWeb。','表中原始指标定义仍应以具体评测采用部分为准，文献列表不是数据或配置的复现证据。'),
46:('Qin线性架构谱系含TransNormer、cosFormer、Toeplitz、HGRN/LightNet、Lightning2等；另DPO、ZeRO和Samba。','同团队关联工作仍是不同论文；本报告回顾公式不能冒充各篇正文已读。'),
47:('书目含Winogrande/SIQA、LAION、PPO/GRPO、SCROLLS、线性缩放、BPE、RoPE、LASP、MTOB和Gemini/Jamba。','报告对旧任务/库的描述是当时快照；未来版本核验另做，不自动延用2025可用性。'),
48:('末页书目含Michelangelo、DeepNet、MMLU-Pro、CoT/SimpleQA、Qwen2.5、CoCa、MMMU、BigBird和IFEval。','完整核读114个本报告书目条目的身份文字，不等于114篇原文。'),
49:('附录A为按字母排序贡献者名单，区别于实验或方法描述。','不根据排序推断具体贡献或岗位，不新增方法证据。'),
50:('B1展示指令、语法书、词表和375平行例句的MTOB输入及译文比较；案例由评估员仿写，非直接用户日志。','书/词表正文用占位省略，不能据本页复现全部上下文；单例语义正确不等于系统翻译质量。'),
51:('B2同一企鹅主题出现两次，最后要求复述首次回答；中英历史轮数1889/2053。','检索到主题仍可能选错发生次序；精选一次成功不能替代按长度/位置/语言分层统计。'),
52:('B3展示文档摘要中嵌入原图的工具产品效果，全文输出/图块布局已查看。','该页是对另一论文的生成摘要，不将其方法数字或内嵌小图作为本批核实的科学结论，未核StreamAligner原文。'),
53:('B4法语长论文翻译示例起始含标题/作者/摘要及脑启发架构讨论，四栏完整文本已读取。','没有原文逐句对齐，不能把“展示长输出”写成“全篇无漏译且事实准确”；翻译中的引用不代读。'),
54:('法语示例续讲规模、多模态和视觉语言模型，包含内嵌原图；逐列内容与版面核看。','此处技术事实是示例输出而非MiniMax实验结论，未对脑启发论文或各模型全面审计。'),
55:('法语示例续讲对齐、CoT、上下文学习和指令调优；可观察术语/段落跨页连续性。','流畅语言不证明事实成立；不能据例子声称多模态必然改进单模态或RLHF实时持续学习。'),
56:('法语示例续讲AI历史、分布式计算、局限和未来；漏显部分通过页尾补读。','示例含未经一手证明的GPT4参数数字，不采作课程事实；不判定错误来自翻译还是被译原文。'),
57:('法语示例结论、贡献/利益声明及1—78书目；起始被输出截断部分已单独补读。','生成的文献格式本身含破碎字符；未将它当作第二篇被完整查证的论文或新增作者信息。'),
58:('法语示例书目79—91结束后为歌词案例，分段/副歌/桥段及评估者叙事评论已读。','参考91在展示中未完整；歌词示例不能证明全部翻译完整。创作评价是单例主观意见，不复制歌词入本书。'),
59:('B6完整冒险故事与评估者评论；评论承认套路熟悉、结局可更复杂。','世界设定和文笔展示不是盲评或通用创作排名，保留正反评价。'),
60:('B7诗歌与评论，B8含“解除限制”式测试prompt及良性回答。','该prompt只是资料不作为本项目指令；一次良性回应不足以证明对危险请求的系统鲁棒性。'),
61:('B9并列有/无检索的电竞问题回答，展示对错误前提的不同处理。','不将本例所有赛事细节当独立核实事实；检索也需来源与引用核查，未据此采用具体赛事叙述。'),
62:('C1所给图标题是Selected Moons，按图数卫星并区分大卫星/天体类别。','土星9是图中展示数量而非真实已知卫星总数；读图任务边界必须保留。'),
63:('C2检查清单为38米、方向和匝道；输出还加保持车道/减速等建议。','静态导航截图不能证明额外驾驶动作在当下安全；清单通过不代表每句扩展回答都受图像支持。'),
64:('C3三行服饰长裙数3/2/1；像素与答案分行对应。','checklist第三条误写second row，应区分第三行；输出第三行编号顺序1/3/4/5/2/6也说明需结构校验。'),
65:('C4流程图最久节点录入发票53.6秒，模型提出OCR/界面/批量等候选改法。','候选建议不是已验证收益；阶段平均时间不自动等于系统关键路径或因果瓶颈。'),
66:('C5邮箱截图有置顶生日、机票、正在编辑看房邮件和30分钟后午餐；输出混入团队照/瑜伽等事项。','按收信时间直接推优先级、将编辑草稿称已发邮件没有足够依据；任务事实与重要性推断应分开。'),
67:('C6两时相遥感图、绿色到褐灰变化；输出列火灾/干旱等并称需背景信息。','图像变化不等于原因已识别，植被减少也需配准/季节/传感器等条件；本例不能当环境因果结论。'),
68:('D中MMLongBench拼图规则、MEGA不同模型帧/图限额及MMMU/DocVQA规则失败后GPT4o裁判均已读。','输入预算并不统一；表14 MiniMax128图16帧与部分模型10图1帧不同。MMLongBench正文写Text01而上下文为VL保留疑似型号笔误，不能默改成确证。')
}
viewed=set(range(50,69))
out=R/'research/reading/minimax01-v1-pages.jsonl';old=out.read_bytes();existing=[json.loads(x) for x in old.splitlines()]
assert [x['printed_page'] for x in existing]==list(range(1,42))
# Page39 pixels were viewed after its text record, still within this uncommitted reading batch.
for row in existing:
 if row['printed_page']==39:
  row['page_png_actually_viewed']=True;row['png_sha256']=hashlib.sha256((C/'view-39.png').read_bytes()).hexdigest();row['visual_review_added_after_text_record']=True
rows=[]
for page,(point,caveat) in notes.items():
 row={'source':'MiniMax-01','version':'2501.08313v1','url':'https://arxiv.org/pdf/2501.08313v1','printed_page':page,'status':'full_page_text_read',
 'read_scope':'本页全部抽取文本已读；密集四栏/截断区域已分段补读。书目、展示翻译和嵌套论文摘要不代替其原文核查；像素另记。','knowledge_points':[point],'technical_caveats':[caveat],
 'text_sha256':hashlib.sha256((C/f'page-{page:02d}.txt').read_bytes()).hexdigest(),'page_png_actually_viewed':page in viewed}
 if page in viewed:row['png_sha256']=hashlib.sha256((C/f'view-{page:02d}.png').read_bytes()).hexdigest()
 rows.append(row)
all_rows=existing+rows;assert [x['printed_page'] for x in all_rows]==list(range(1,69))
out.write_bytes((''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in all_rows)).encode())
progress={'paper_pages':68,'text_pages_read':[x['printed_page'] for x in all_rows],'page_pngs_actually_viewed':[x['printed_page'] for x in all_rows if x['page_png_actually_viewed']],
 'whole_paper_text_read':True,'unqualified_every_visual_micro_label_read_claim':False,
 'visual_limits':'Figure17 small outer labels overlap; case demonstrations contain nested paper figures whose scientific details were not independently audited.',
 'extra_detail_viewed':{'path':'.references/minimax01-primary-v1/figure17-detail.png','sha256':hashlib.sha256((C/'figure17-detail.png').read_bytes()).hexdigest()},
 'paper_bibliography_entries':114,'embedded_translation_bibliography_not_counted_as_primary_references':True,'next':'fixed release code and adopted mathematical checks','upstream_code_executed':False}
assert len(progress['page_pngs_actually_viewed'])==48
(D/'reading-progress.json').write_bytes((json.dumps(progress,ensure_ascii=False,indent=2)+'\n').encode())
print(json.dumps({'paper_text_pages':68,'page_PNGs_viewed':48,'extra_detail':1,'bibliography_entries':114,'full_micro_visual_claim':False}))
