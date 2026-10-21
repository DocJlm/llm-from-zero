"""Save bounded primary-reading progress and leave the full family/edition goal open."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[1];O=R/'research/glm-primary-intake-v1'
read=lambda p:json.loads(p.read_text(encoding='utf-8'))
write=lambda p,v:p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
sha=lambda b:hashlib.sha256(b).hexdigest()
verification=read(O/'verification-v1/report.json');static=read(O/'static-v1/report.json')
assert verification['passed'] and static['passed']
history=read(O/'historical-reading-reconciliation.json')
manifest=read(R/'research/manifests/glm-primary-intake-v1.json')
assert manifest['actual_reading']['paper_pages']==16
note='''# GLM原始方法接读、带读稿与Lab126

2026-10-21，父提交`aaf7b9d74ce5ea78f0a1b088b8edf2ff8ff3afc6`。上一轮TinyStories三页已完成本批验收，本轮开始GLM家族覆盖；不把旧Datawhale教程、文件清单或现代版本README当作原报告全文。

## 既有记录与本次新阅读

原始ledger元数据核到48条GLM相关路径记录，47条full_text_read、1条duplicate；保留repository/commit/path、原ledger行号与范围，见`../glm-primary-intake-v1/historical-reading-reconciliation.json`。这只确认旧台账存在，不是重新阅读48个上游文件。教学ChatGLM3的配置、实现、分词器、量化和Notebook/部署等已在旧记录中，旧图片或富输出未审的边界没有因此消失。

本次新读原论文`2103.10360v2`（2022-03-17修订，原工作2021）：16页可见正文、脚注、参考与附录全文，新增1篇论文信用；参考书目不自动增加其他论文信用。PDF856226B，SHA `ee1e1c7994f5d29030626f950a93de0cc120cd1b7d7eb2bceb957e7ccf1a37c6`。11页PNG实际查看：1、2、3、4、6、7、8、12、13、14、15，覆盖全部4图10表和式1—4。图4条形只读趋势/分组，不逐像素取高度。

原提取p3有重叠图层文字，p4有latexit元数据及大量排版空格，初次4—6页合并输出截断。保存raw文本，另清除latexit隐藏载荷、压缩连续空格得到阅读副本；4—6重新完整读取，p3/p4原图补齐。公式/表格按原PNG确认，不按错位文本猜单元格。Poppler退出0，但保留Symbol和ArialUnicode两条字体警告；采用符号可见，不称零渲染警告。

首次获取在pdfinfo本地化输出的UTF-8解码失败后退出1，PDF/页文本已取得，抓取状态和redirect元数据未落盘。恢复程序只使用已有字节、保留pdfinfo原始输出并记录缺失元数据，没有编造HTTP200或重新算全文次数。原脚本和失败原因在`acquire-glm-primary-failed-v1.py`、`acquisition-failure-v1.json`。后续源码/API获取有实际URL/status/SHA。所有上游资产留ignored `.references/glm-primary-intake-v1/`。

## 论文中采用的解释与关键限定

- §2/图2：A是被破坏的上下文；A双向但不见B，B读取A与已经生成的B。随机排列片段，片段内部仍左到右。SOP+span是输入，span+EOP是标签；位置第一维指向压缩后的空，第二维记录当前片段进度。原图第一维从1起，固定源码从0起。
- §3：短空、整句和文档级目标有不同取舍。表1差4.6/5.0是分值点，不能泛化成所有能力提高相同比例；WiC、CNN/DailyMail、SQuAD RG-L等列有反例。表6默认77.0、无cloze70.0、无shuffle68.5、加sentinel76.0，支持有限消融，不自动证明作者对容量利用的解释。
- 附录A：GLM-RoBERTa移除Stories、替换OWT为OWT2，并采用CC-News-en，158GB不能说成与RoBERTa160GB逐条同源。历史64V100约2.5天是作者报告，不是本书实测或当前机器成本。表7、旧仓库shell/JSON与论文原运行不是自动同一合同。
- 附录B：单token候选用logit，多token候选用条件logprob之和；摘要beam5、禁重复trigram与开发集调长度惩罚；Yahoo按恢复全文算BLEU，不能跨遮罩比例直接当相同难度。原版式4原图确实缺少log，和前文交叉熵定义冲突；按定义纠正讲解，没有认定实际评测程序或图4因此算错。
- 附录D：k40/最大512、部分截短，四段生成均读完。D4同一段职业拦截数62与5自相矛盾；文本中的人物与州法描述是模型输出，不作真实知识材料。主文与所有参考条目、附录范围详见`glm2021-v2-pages.jsonl`。

## 官方源码及现代入口

THUDM/GLM固定`4f61ed7237a3b0187f4d62062429348276a78c84`（2023-03-14）：README434行完整文本/示例，shell37行、optimizer JSON及MIT软件许可全文。README将Large写为335M、论文340M，保留来源口径，不凭名称反算精确参数；2B/10B等后续条目也不混回原论文。README中的CUDA、旧PyTorch/apex、remote-code与容器示例均未执行。

只选读`blocklm_utils.py` L1—75、172—281；`mpu/transformer.py` L742—800；`pretrain_glm.py` L258—271。实际核到sop/span/eop、A loss=0、位置拼接、sep构造三角+全A可见矩阵、两位置表相加、有效目标局部CE平均。没有导入上游文件、构造模型或读其余训练/分布式链路；局部loss均值不自动证明跨rank全局逐token等价。

现代入口zai-org/GLM-5固定`83c03d317378f86f0a012f7c4cd48b6243c7e69b`（2026-10-15）：README136行全文文字/链接/引用已读，7张性能图与logo未看；不计GLM-5技术报告全文。README区分5.3沿5.2基座继续后训练与Flash新基座/混合注意力等作者描述，后续需核报告与实现，不把这些描述等同于本书验证。

作者模型搜索12个命中含10个GLM-5系列ID及2个glm-edge-v-5b结果，已区分。实时公开API显示GLM-5.3 revision `ba32f8c19c8738e2c57c71798c601d477a7bf844`有声明141片safetensors，5.3-Flash revision `46a050bec13002ad29ee795c16e61cf4fa3c4a9c`有62片。只读仓库public/gated、revision、文件名计数及首尾大小/LFS字段；0权重下载，不验证实际张量/全部分片字节。不能继续仅凭8月发布博客的“两周后开放”文字描述当前状态。博客本批只看检索/选定文字，未计全文；现代许可与详细架构仍待独立覆盖。

## 原创产物及实际检查

`../glm-primary-intake-v1/paper-candidate.md`为8节6完整答案带读稿，尚未正式接站。`../../labs/126-glm-blank-infilling/`含原创符号输入、标准库程序、六节README与六节CPU→单卡/四卡研究设计。核心例为6原符号、2空、10输入、5监督、65可见边；第一维0/1/2/3/4/4/4/4/2/2，第二维0/0/0/0/0/1/2/3/1/2。

错误对照让A看到B，B行仍保持因果；均值网络在第一层输出0、第二层出现1/12，而正确布局保持0。它是图可达性和原创均值反例，不是Transformer前向、实测注意力或模型作弊率。概率0.5/0.25也是原创教学输入；正确PPL为√8，缺log印刷式字面计算约0.6873，不当作原模型成绩。

CPU v1实际运行后补上数组类型合同，v1程序/输入/结果原件留存，v2再跑；两版数值字段相同，来源摘要不同。当前v2按手工布局、120种单空、三空6排列、同A不同隐含长度一对、7个非法输入与计划算术检查通过。仓库外中文路径2成功CPU/2预期拒绝，真实结果/脚本留存，临时目录校界后清理。63缓存文件SHA核回。三Markdown/3严格公式/2本地链接、现有先修/related静态通过；未做本批站点构建或浏览器。

后续设计明确沿用Lab121固定公开材料而不是原GLM语料；自定义字节262词表、两位置表、4层128宽共867840参数，16P=13885440B仅元素账。两顺序×3初始化，共6训练运行；2000更新×64段形成128000次样本出现，有效目标D由冻结准备计算，不能按256满长冒算。确认生成3072条是计划，尚无执行器、权重、生成或评分。默认无GPU或收费调用。

## 接续

下一步把原始GLM带读与Lab126做成正式页面、可操作A/B可见关系与两层路径互动、可迁移包，再做站点验收。GLM家族专题继续读GLM-130B、官方ChatGLM、GLM-4和现代GLM-5原报告/发布配置，整理关键演进；现有README与API入口不替代这些原文。Datawhale逐篇阅读与视觉缺口、其余家族和整书文案/许可/资源/性能/公开验收继续，Goal active。

本批新增1论文全文、2README文字全文及明确的小配置/许可阅读；0上游代码执行/模型构造/分词/前向/训练/GPU/权重/依赖安装/收费/新代理。B音频沿用用户整片听核。当前正式269内容+7导航不变，稿件与私有备份不等同于首版验收。
'''
(R/'research/reading/glm-primary-intake-v1.md').write_bytes(note.encode('utf-8'))

inbox_path=R/'research/model-source-inbox.json';old_inbox=(O/'before/research/model-source-inbox.json').read_bytes();assert inbox_path.read_bytes()==old_inbox
inbox=read(inbox_path)
def find(obj):
    if isinstance(obj,dict):
        if obj.get('family')=='GLM':return obj
        for value in obj.values():
            found=find(value)
            if found is not None:return found
    elif isinstance(obj,list):
        for value in obj:
            found=find(value)
            if found is not None:return found
family=find(inbox);assert family is not None and family['entries']==[]
family['state']='original_glm_paper_read_selected_source_and_lab126_cpu_design_drafted_pending_formal_and_family_extension'
family['entries']=[
 {'name':'GLM original 2021/2022','url':'https://arxiv.org/abs/2103.10360v2','state':'full_16_pages_4_figures_10_tables_read','paper_draft':'research/glm-primary-intake-v1/paper-candidate.md','lab':'labs/126-glm-blank-infilling'},
 {'name':'THUDM/GLM','revision':'4f61ed7237a3b0187f4d62062429348276a78c84','state':'README_config_license_text_and_selected_code_ranges_read_not_full_repository'},
 {'name':'GLM-5 series primary entry','repository':'zai-org/GLM-5','revision':'83c03d317378f86f0a012f7c4cd48b6243c7e69b','state':'README_text_and_selected_API_metadata_only_benchmark_images_unread',
  'technical_report_identified_not_read':'https://arxiv.org/abs/2602.15763','blogs_identified_not_fully_read':['https://z.ai/blog/glm-5.3','https://z.ai/blog/glm-5.3-flash']}]
family['reading_records']=['reading/glm-primary-intake-v1.md','reading/glm2021-v2-pages.jsonl','reading/glm-primary-files-v1.jsonl']
family['next']='原始GLM八节六题带读稿、Lab126 CPU机制与完整单多卡设计已落盘；先接正式带读/实验页、可见关系/两层路径互动与包并验收，再继续GLM-130B、官方ChatGLM、GLM-4及现代GLM-5原报告/发布物和家族演进。现代README/API不等于技术报告通读，权重0下载。'
family['last_checked']='2026-10-21'
serialized=(json.dumps(inbox,ensure_ascii=False,indent=2)+'\n').encode('utf-8')
if old_inbox.count(b'\r\n')==old_inbox.count(b'\n'):serialized=serialized.replace(b'\n',b'\r\n')
inbox_path.write_bytes(serialized)

h=R/'HANDOFF.md';before=(O/'before/HANDOFF.md').read_bytes();assert h.read_bytes()==before
tail=before[-12558:];assert sha(tail)=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
insert='''

> **最新续作定位（原始GLM全文与Lab126制作稿）**：2026-10-21，Goal active，父aaf7b9d7。原论文2103.10360v2的16页/4图10表全文已读，11页PNG实看；原仓库434行与GLM-5仓库136行README文字全读，后者性能图未读。八节六题带读稿、Lab126 CPU布局/路径/困惑度反例与完整单四卡设计落盘，尚未接站。见research/reading/glm-primary-intake-v1.md、research/glm-primary-acceptance-v1.json。
>
> **实际检查**：63缓存SHA；固定旧源码仅拼接/位置/掩码/loss指定范围，未执行。CPU主例6符号→10输入/5监督/65边；错误A读B导致第二层均值1/12，正确为0。120单空、3空6排列、同A异隐长、7非法输入、仓库外2成功/2拒绝通过。v1源/结果保留，补数组合同后v2数值同一；三Markdown3公式2链接静态通过。6训练/3072生成仅计划，0模型/GPU。
>
> **原文关键限定**：GLM-RoBERTa语料实际替换，不能说逐条相同；式4原图缺log，按交叉熵定义纠正讲解，不判原曲线错误；任务表并非每列领先，D4生成内部62/5矛盾不是现实人物事实。pdfinfo本地化解码首失败保留，恢复未编造丢失的HTTP状态；原图补p3/p4提取错位，两个字体警告保留。历史48条GLM账目仅元数据对账（47全文/1重复），不新增上游阅读信用。
>
> **直接下一步**：research/glm-primary-intake-v1/paper-candidate.md与labs/126-glm-blank-infilling接正式带读/实验页、A/B可见关系和两层路径互动、可迁移包，再必要build/browser。之后GLM-130B→官方ChatGLM/GLM-4→现代GLM-5原报告/发布配置及家族专题；目前现代仅README文字/API，5.3/Flash公开metadata声明141/62片，权重0下载，不把它们算技术报告已读。当前正式269+7不变。
>
> **边界与收尾**：无新模型构造/分词/前向/训练/GPU/依赖安装/收费/新代理；无本批站点build/browser，无预览或待poll。B整片听核沿用，既有Inter/大chunk/TTS词窗再分发等终审余项继续。原缓存ignored不提交，历史12558B/首LF/日志追加保持，私有持续同步，完整目标与公开验收未完成，Goal不可complete。
>
'''.encode('utf-8')
i=before.index(b'\n')+1;h.write_bytes(before[:i]+insert+before[i:]);assert h.read_bytes().endswith(tail)
log=R/'research/implementation-log.md';original=(O/'before/research/implementation-log.md').read_bytes();assert log.read_bytes()==original
log.write_bytes(original+('''

## 2026-10-21：原始GLM全文、固定源码与Lab126制作稿

父aaf7b9d74ce5ea78f0a1b088b8edf2ff8ff3afc6。原论文2103.10360v2完整16页/4图10表，11页PNG实际查看，1篇新增全文；原GLM README434行、现代GLM-5 README136行文字全读，现代7图/logo未读。旧GLM固定4f61ed7构造/拼接/位置/可见矩阵/loss只选范围，两配置/许可全文，不执行上游；现代仓库83c03d3与5.3/Flash公开API只做入口与字段核，声明141/62片，权重未下。旧48阅读记录仅元数据对账，未重计全文。

PDF856226B SHA ee1e1c7994f5d29030626f950a93de0cc120cd1b7d7eb2bceb957e7ccf1a37c6；pdfinfo UTF8解本地化输出失败后恢复既有字节，丢失HTTP状态不编造。p3/p4提取图层/latexit异常用清洁副本与PNG补读，4—6截断后补全；两字体警告留存。附录语料替换、PPL式4缺log、非全列优势/消融、生成D4内部62/5矛盾分别记录，不扩成未经核实的程序/人物事实。

八节六题带读稿与Lab126原创符号程序、六节README、六节完整CPU至单/四卡设计完成；未正式接站，仍269内容+7导航。CPU主例10输入5监督65边，两层错误均值1/12；v1留源结果，补数组合同后v2数值保持。63缓存身份、120单空/3空6排列/同A异长度/7非法输入、仓库外2成功2拒绝及协议867840参数/16P/128000样本出现/3072计划生成核回。3Markdown3公式2链接静态通过，无本批build/browser或独立代理。

来源reading/glm-primary-intake-v1.md与glm-primary-acceptance-v1.json；队列更新，下一先将原GLM带读/Lab126及可见路径互动/包正式接站，再扩GLM-130B、ChatGLM、4/5家族一手覆盖。无权重/模型构造/分词/前向/训练/GPU/新依赖/收费；6训练3072生成仍仅设计。无预览待poll，B听核沿用；首LF/历史12558B/日志原前缀保持，Goal active并持续私有commit/push。
''').encode('utf-8'))
acceptance={'passed':True,'date':'2026-10-21','parent_commit':'aaf7b9d74ce5ea78f0a1b088b8edf2ff8ff3afc6','scope':'original GLM primary reading, draft and original CPU mechanics/full training design intake; not formal-site or full-family completion',
 'new_full_papers':1,'paper_pages':16,'numbered_figures':4,'tables':10,'viewed_png_pages':11,'readme_texts':2,'implementation_full_files':0,
 'old_ledger_reconciliation':{'records':history['record_count'],'unique_source_keys':history['unique_source_keys'],'status_counts':history['status_counts'],'new_reading_credit':0},
 'verification':verification,'static':static,'retained_acquisition_failure':'research/glm-primary-intake-v1/acquisition-failure-v1.json',
 'formal_content':269,'navigation':7,'draft_site_integrated':False,'model_forwards':0,'training_updates':0,'gpu_runs':0,'weights_downloaded':0,'new_agents':0,'site_builds':0,'browser_checks':0,
 'historical_tail_bytes':12558,'historical_tail_sha256':sha(tail),'implementation_log_original_prefix':True,
 'next':'Integrate original GLM paper and Lab126 pages, visibility/path interaction and portable package; continue GLM-130B/ChatGLM/GLM-4/5 primary family coverage.',
 'goal_status':'active','required_visibility':'PRIVATE'}
write(R/'research/glm-primary-acceptance-v1.json',acceptance)
print(json.dumps({'recorded':True,'paper_read':16,'new_full_papers':1,'draft':True,'formal_content':269,'goal':'active'},ensure_ascii=False))
