"""Record only actually read paper pages, README text and selected source ranges."""
from pathlib import Path
import hashlib,json,re
R=Path(__file__).resolve().parents[1];P=R/'research/manifests/glm-primary-intake-v1.json';m=json.loads(P.read_bytes())
observations=[
('三类预训练框架与统一目标；图1用缺词后自回归说明方法。','题目general是跨当时NLU/条件/非条件生成的研究框架，不是通用聊天能力证明。'),
('式1对片段排列求期望，式2片段内部仍左到右；Part A双向且不可见B，B见A与先前B。','打乱的是片段顺序，不是把片段内token也打乱；论文自称同预算的范围需后续实验条件限定。'),
('图2完整核两空排列、START输入/END标签、二维位置；Poisson均值3、约15%短空与文档50%—100%/整句15%目标。','提取文字含重叠图层，原PNG补读；图中位置从1起，代码从0起。掩码按拼接位置而非第一维位置排序。'),
('式3标签verbalizer条件概率归一化；自然语言cloze适配；比较BERT、XLNet、T5/UniLM。','latexit隐藏元数据清除只用于阅读副本；图3与式3原图核回。作者对其他架构局限和效率的解释是当时设置下论述，不是永恒能力限制。'),
('BERT语料/WordPiece、110M/340M基线；410M/515M和GLM-RoBERTa训练设置；混合目标同batch等机会。','GLM修改了归一化与输出等结构，不能将同尺寸说成所有组件相同；大语料模型训练步数不同。'),
('表1与表2逐行按原图读：70.7对66.1、77.0对72.0；GLM-RoBERTa CNN三项低于BART、XSum两项更高一项相同。','4.6与5.0是分值差；任务聚合不是同一正确率，不能说所有指标占优。多目标与单目标存在取舍。'),
('表3—5、图4完整查看；Yahoo是恢复全文BLEU，GLM-Large短空预训练的LM困惑度大于100，Doc目标与容量/双向上下文改变表现。','图4只读条形相对位置与基线，不像素取精确值；GLM410M并非所有生成指标最好，UniLM的SQuAD RG-L仍更高。'),
('表6按原图核：cloze移除70.0、shuffle移除68.5、加sentinel76.0，对照77.0；BERT重实现71.2、cloze73.2。','T5近似注释不表示真实训练对象相同；作者明说数据/参数不同不能直接比较。消融支持该运行范围，不证明唯一机制。'),
('相关工作、结论、致谢与参考条目开头完整读。','引用PET/GPT等文献出现不新增这些文献的全文阅读信用。'),
('参考书目续页完整读，涵盖评测、数据、结构、系统与生成来源。','只记录书目阅读，不推断外部链接内容已经取得或复查。'),
('参考末尾及附录A：移除Stories、OpenWebText替为OWT2、使用CC-News-en，合158GB；Large64V100约2.5天为作者报告。','语料体积相近不等于同一语料；不能把历史64卡时间外推为本机或当前硬件成本。'),
('表7全部超参原图核回，Adam epsilon1e-6；B.1单token取logit，多token取verbalizer logprob之和再做标签CE。','标签数、词表分布与序列长度分母不同；没有把one-pass teacher forcing等同于自由生成。'),
('表8八项任务模板/答案；摘要beam5/禁重复trigram/开发集调长惩罚；Yahoo10万/1万/1万、动态mask5epochs、BLEU恢复全文。','模板/处理/数据条件随任务变化，不能将多列数混成统一性能。未下载这些外部数据。'),
('式4、滑窗步幅256和只计末256token；LAMBADA teacher forcing且各subword正确才计对；附录D开始k40生成样本。','原PNG确认式4求和项印为p而非log p，与交叉熵描述不符；按定义修正讲解，不据此认定实际曲线算错。'),
('表9 GLUE与表10 SQuAD开发集；D2—D4生成续文完整读。','D4同段职业拦截数先62后5，自相矛盾足以说明流畅样本不等于事实可靠；不把生成的人物/州法描述作为现实资料。'),
('D4最后一段续文读完；PDF到此16页结束。','四份随机上下文展示不是系统质量测量；原文指出部分文本被截短，不补造停止原因。')]
viewed={1,2,3,4,6,7,8,12,13,14,15}
pdf=next(x for x in m['sources'] if x['path'].endswith('paper.pdf'))
rows=[]
for item,(knowledge,caveat) in zip(m['pages'],observations,strict=True):
    item['reading_state']='full_visible_page_text_read'
    item['image']['actually_viewed']=item['page'] in viewed
    rows.append({'source':'GLM original paper','version':'2103.10360v2','page':item['page'],'url':pdf['url'],'sha256':pdf['sha256'],
       'status':'full_text_read','read_scope':'visible page text including footnotes, appendices and references; raw extraction plus cleaned reading copy; figure/equation page inspected where marked',
       'knowledge_points':[knowledge],'technical_caveats':[caveat],'writing_observations':['先以具体缺词、可见信息和标签位置解释，再给训练目标；作者结果与本书计算分开。'],
       'image_actually_viewed':item['page'] in viewed})
(R/'research/reading/glm2021-v2-pages.jsonl').write_bytes(''.join(json.dumps(row,ensure_ascii=False)+'\n' for row in rows).encode('utf-8'))
scope={
 'glm2021/README.md':('full_text_read',None,'434行完整正文与代码示例；不执行下载/remote code/容器；未访问所有外链。发布表Large为335M，和论文340M保持版本口径。'),
 'glm5/README.md':('full_text_read',None,'136行正文/链接/配置提示及引用完整读；7张性能图片和logo未读；不将README当GLM-5技术报告全文。'),
 'glm2021/blocklm_utils.py':('selected_ranges_read',[[1,75],[172,281]],'默认构造字段与make_block_data/generate_blank_data；拼接A、sop+span输入、span+eop标签、A loss为0和二维位置；不执行上游。'),
 'glm2021/mpu/transformer.py':('selected_ranges_read',[[742,800]],'forward的sep→三角+全A键掩码、可选memory及两张位置表相加；未读其余层实现或实际构建模型。'),
 'glm2021/pretrain_glm.py':('selected_ranges_read',[[258,271]],'局部有效loss_mask加权CE与局部分母；未核完整跨rank缩放链，不宣称全局逐token等价。'),
 'glm2021/config/ds_block_large.sh':('full_text_read',[[1,37]],'原24层/1024宽/16头、BERT概率1、512、20万更新、16万衰减、warmup.05/FP16/NCCL；只读，不将原root路径和旧依赖推荐给读者。'),
 'glm2021/config/config_block_large.json':('full_text_read',None,'micro_batch16/accum1、FP16动态loss scale、Adam2e-4/beta.9,.98/eps1e-6、权重衰减.1与clip1；全局batch仍依DP而非总卡数。'),
 'glm2021/LICENSE':('full_text_read',[[1,21]],'固定旧仓库MIT软件许可；不自动赋予数据集、其他家族或新版权重同一许可。'),
 'glm5/GLM-5.3-api.json':('selected_metadata_fields_read',None,'公开非gated仓库revision ba32f8c19c8738e2c57c71798c601d477a7bf844；声明141片safetensors，首尾身份已查看，权重0下载。'),
 'glm5/GLM-5.3-Flash-api.json':('selected_metadata_fields_read',None,'公开非gated仓库revision 46a050bec13002ad29ee795c16e61cf4fa3c4a9c；声明62片safetensors，首尾身份已查看，权重0下载。'),
 'glm5-author-models.json':('metadata_model_ids_read',None,'12个搜索命中含10个GLM-5系列ID和2个glm-edge-v-5b结果；不可把搜索命中直接当同一家族独立权重数。')}
source_rows=[]
for source in m['sources']:
    rel=source['path'].split('.references/glm-primary-intake-v1/')[-1]
    if rel in scope:
        status,ranges,note=scope[rel];source.update(reading_state=status,read_scope=note)
        if ranges:source['actual_line_ranges']=ranges
        source_rows.append({'path':rel,'sha256':source['sha256'],'url':source['url'],'status':status,'read_scope':note,'actual_line_ranges':ranges})
    elif rel.endswith('paper.pdf'):source['reading_state']='full_16_page_text_and_all_numbered_figures_tables_read'
m['actual_reading']={'new_full_papers':1,'paper_pages':16,'figures':[1,2,3,4],'tables':list(range(1,11)),
 'png_pages_actually_viewed':sorted(viewed),'readme_texts':2,'upstream_implementation_full_files':0,'source_notes':'research/reading/glm-primary-files-v1.jsonl',
 'render_scope':'required symbols and table row grouping visually checked; two font warnings preserved; dense bar heights not digitized'}
P.write_bytes((json.dumps(m,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
(R/'research/reading/glm-primary-files-v1.jsonl').write_bytes(''.join(json.dumps(row,ensure_ascii=False)+'\n' for row in source_rows).encode('utf-8'))

# Reconcile prior project records only. This is not a fresh read of those upstream files.
hits=[]
for p in sorted((R/'research/reading').glob('*.jsonl')):
    if not re.fullmatch(r'(language|systems)-batch[\w-]+\.jsonl',p.name):continue
    for i,line in enumerate(p.read_text(encoding='utf-8').splitlines(),1):
        row=json.loads(line);name=str(row.get('path',''))
        if re.search(r'chatglm|glm-4|glm-130|/glm',name,re.I):
            hits.append({'ledger':p.relative_to(R).as_posix(),'line':i,'repository':row.get('repository'),'commit':row.get('commit'),'path':name,
                         'status':row.get('status'),'read_scope':row.get('read_scope'),'sha256':row.get('sha256')})
report={'scope':'prior ledger metadata reconciliation only; no new upstream reading credit; derived inventories excluded',
        'records':hits,'record_count':len(hits),'unique_source_keys':len({(x['repository'],x['commit'],x['path']) for x in hits}),
        'status_counts':{status:sum(x['status']==status for x in hits) for status in sorted({x['status'] for x in hits})}}
(R/'research/glm-primary-intake-v1/historical-reading-reconciliation.json').write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
print(json.dumps({'full_papers':1,'paper_pages':16,'figure_pages_viewed':len(viewed),'figures':4,'tables':10,'readme_texts':2,'source_notes':len(source_rows),'prior_records':report['record_count'],'prior_status_counts':report['status_counts']},ensure_ascii=False))
