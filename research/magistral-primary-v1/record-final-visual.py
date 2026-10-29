from pathlib import Path
import hashlib,json
D=Path(__file__).resolve().parent;R=D.parents[1]
def rec(p):
 b=p.read_bytes();return {'path':p.relative_to(R).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
notes={
8:'图4原页三栏清晰，提取文本里散落的字母不是图像缺字。Medium3只接RL，Small3先接自有Medium轨迹SFT再RL；右栏把性能平台对应更难数据、长度平台对应提高上限，不能画成两学生互为教师。',
9:'表2完整视觉核对，基座AIME24明确26.8/43.4，Magistral73.6/90.0；DeepSeek三列区分v3/R1-Zero/R1，缺失项为横线不是0。AIME64次平均与maj64、LCB16次平均的图注保留；HLE仅文本。',
10:'表3/4/5均实际看图。Small的maj64从SFT90.0到组合83.3是下降；GPQA组合68.2低于RL-only68.8，AIME25多数票76.7持平。六翻译语言确比英文低4.3–9.9百分点；跨域15.6/17.5是各自相对起点的提升。',
11:'图5四任务柱的打印标签与表3对应，GPQA的纯RL68.8高于组合68.2；图注概括best不能读成全项目最好。纵轴从40开始，柱面积不能当从零起算的效果比例；没有误差条，不自行补显著性。',
12:'图6左横轴为已处理prompts而非steps；右固定batch8192，mini2048对应四次更新，低于mini4096/8192，不能把一次或两次一概称相同。图7按steps比较三种归一，代码/数学/长度曲线不完全相同；作者没有给出正式统计检验或原始曲线点，不捏造逐点数据。',
13:'图8两张同PCA坐标图分别为reward和输出长度，黑点是实际扰动checkpoint，色面由三角网格插值；箭头是训练轨迹投影。图9横轴呈log刻度，拟合仅1500–8000，8k以后趋于平台，不能外推成普遍无限log增长或固定权重延长输出必然更准。',
14:'图10图例明确Mistral Small3.1，比正文Small3称呼更具体；仍需实际卡片核身份。Small在MMMU-Pro Vision从42.4降39.2，故不是所有多模态项目都保持；Medium对应39.7→52.1是12.4百分点。表6内部工具/改版IFEval两行与文字一致，不能与公开IFEval直接比。',
15:'图11无精确柱标签，不从像素编造数值；比例奖励的AIME24柱略高，但LCB较低，保持作者250步/24B局部结论。图12左数学与右混合数据纵轴量级不同，同7×10^-4 entropy bonus一边下降、一边剧烈增大；epsilon0.2/0.28比较须连同数据设置读。',
16:'图13原图打印数值核清：AIME24 73.7→79.7，AIME25 59.2→71.5，MATH95.3→97.3，GPQA72.9→71.0，LCB60.6→66.0。组合并非全项提升；纵轴从40起。这个1.3M外部R1轨迹实验与主Medium纯RL结果分开。',
21:'图14实际看见两条平行界面，第三段与共同法线夹角大于第一段，可由Snell关系支持v3>v1>v2；模型文字只用两条相对v2不等式便推出v3>v1，理由不足。最终选A与显示解释的充分性需要分别评价，不把未印出的角度估成实测数值。',
22:'图15水分子图中c指向分子之间的虚线相互作用，示例最终c有图像依据；显示文字的普遍性概括仍不由此自动成立。只是这张图的判断，不能用一个示例推整体视觉可靠性或内部推理忠实性。',
23:'图16原图确有卷曲叶脉及所列五选项，B是显式不确定选项。生成文字因任务要求判断而排除B，没有独立依据；论文页未给真实病因标注，不从这张图片替作者确认E，也不另猜诊断。',
}
path=R/'research/reading/magistral-primary-v1-visual.jsonl';old=[json.loads(x) for x in path.read_text('utf8').splitlines()];assert [x['page'] for x in old]==[5,6,7]
rows=[]
for page,note in notes.items():rows.append({'id':f'magistral-v1-visual-{page:02d}',**rec(R/f'.references/magistral-primary-v1/pages/p-{page:02d}.png'),'source_pdf':'.references/magistral-primary-v1/magistral-v1.pdf','page':page,'state':'original_page_pixels_viewed','observation':note,'full_report_credit':0})
rows.append({'id':'magistral-v1-figure1-detail',**rec(R/'.references/magistral-primary-v1/figure1-detail.png'),'page':2,'state':'high_resolution_original_crop_viewed','observation':'图例明确maj@4与maj@64；基座AIME24为26.8/34.4/43.3，Medium73.6/81.3/90.0。图1的43.3与表2的43.4差异已确认，保留两来源，不静默改数。','full_report_credit':0})
rows.append({'id':'magistral-release-static-plot',**rec(R/'.references/magistral-primary-v1/magistral-blog-plot.webp'),'state':'original_static_image_viewed','observation':'博客图与报告图1为同主题同打印数据，包括43.3和maj4/maj64；它不是第二次独立实验。三个嵌入视频未看；博客10x为产品吞吐披露，不由静态质量图证明。','full_report_credit':0})
rows.append({'id':'magistral-release-visible-body',**rec(R/'.references/magistral-primary-v1/web-initial-response.txt'),'state':'visible_blog_body_and_abstract_metadata_read','observation':'可见博客正文范围19–97行已读，双版本、单答/多数票、多语与产品Flash Answers说明分开；可见解释不自动证明忠实或满足高风险合规。摘要页只用于确认v1与提交日期，未阅读任何嵌入视频。','full_report_credit':0})
rows.append({'id':'magistral-report-v1-completion',**rec(R/'.references/magistral-primary-v1/magistral-v1.pdf'),'state':'full_text_and_material_original_pages_read','text_pages':23,'material_original_pages_viewed':list(range(2,17))+[21,22,23],'figures':16,'tables':6,'observation':'23页文字含作者/参考文献/附例已读，18个含公式/图表/示例的原页已实际查看，另补图1高分辨率；版本/数值差异和示例理由边界保留，不声称链接论文或模型代码已读。','new_full_report_credit':1,'Datawhale_read_credit':0})
with path.open('a',encoding='utf8',newline='\n') as f:
 for row in rows:f.write(json.dumps(row,ensure_ascii=False)+'\n')
summary={'text_pages_read':23,'material_original_pages_viewed':list(range(2,17))+[21,22,23],'figures_viewed':16,'tables_viewed':6,'figure1_detail_checked':True,'figure1_table2_discrepancy_retained':{'figure1':43.3,'table2':43.4},'blog_visible_text_read':True,'blog_static_images_viewed':1,'embedded_videos_viewed':0,'new_full_report_credit':1,'Datawhale_read_credit':0,'new_code_read_credit':0,'formal_adoption':False,'finite_numeric_checks_pending':True,'later_versions_and_implementation_pending':True}
with (D/'reading-progress-full-report.json').open('x',encoding='utf8',newline='\n') as f:json.dump(summary,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'full_report_credit':1,'material_original_pages':18,'figures':16,'tables':6,'new_visual_journal_rows':len(rows),'formal_adoption':False}))
