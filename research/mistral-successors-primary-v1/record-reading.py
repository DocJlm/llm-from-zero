from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;S=R/'.references'/D.name
def rec(p):
 b=p.read_bytes();return {'path':p.relative_to(R).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
rows=[json.loads(x) for x in (D/'report-reading.jsonl').read_text('utf8').splitlines()]
web_notes={
 'mixtral22-blog':'2024-04-17发布文字：141B/39B、64K、五语言与工具调用；速度/效率宣传不能替代硬件实测。基座图表与正文Instruct的90.8/44.6分开，maj/shot条件不可混用。',
 'nemo-blog':'2024-07-18与NVIDIA合作12B，128k、Tekken、FP8训练意识及base/instruct。30%更高压缩效率不直接写成30%更少token；FP8无损只按发布声明，不推广为任意量化实现。',
 'ministral2410-blog':'2024-10-16的Ministral3B/8B与Ministral3代不同：8B交错滑窗，发布时vLLM32k边界；8B权重research许可而3B商业入口，不概括全家族Apache。历史价格/API别名不是当前报价或权重可用性。',
 'mistral3-blog':'2025-12-02联合发布Large3与Ministral3九模型。Large3总675B/活跃41B、训练/系统与历史榜单仅为本博客披露，未读其完整实现。Ministral3效率图按输出token与GPQA比较，不是同硬件延迟测量；页面后附动态价格不用于课程采购结论。',
 '7b02-docs':'当前历史模型目录标v0.2/32k和2025-03-30 API退役；退役不等于公开权重撤回。显存估计未给本书实际运行条件，不能当测试结果。',
 '7b03-docs':'当前目录给2024-05-22/v0.3/32k与独立base/instruct权重入口，仍需固定文件核词表；替代模型建议只作目录现状。',
 'mixtral22-docs':'当前目录写v0.1-0.3、141B/39B和64k，不能认为所有具体HF文件都同词表；约GPU RAM列不是实测，本批只采用版本入口。'}
acquired=[json.loads(x) for x in (D/'acquired.jsonl').read_text('utf8').splitlines()]
for stem,note in web_notes.items():
 p=S/(stem+'-visible.txt');lines=len(p.read_text('utf8').splitlines());source=next(x for x in acquired if Path(x['path']).stem==stem)
 rows.append({'source':source['url'],'state':'full_extracted_visible_text_read','file':rec(p),'ranges':[[1,lines]],'lines':lines,
  'scope':'Visible extraction excluding script/style/nav/header/footer; images logged separately, not a source-HTML code audit.','observation':note})
rows.append({'source':'https://arxiv.org/abs/2601.08584','state':'metadata_fields_read','file':rec(S/'ministral3-abs.html'),
 'fields':['title','submission_history','version_link','PDF_link'],'observation':'当前只列v1，2026-01-13提交；先前摘要发现不重复计为全文。本批另完成14页固定v1全文。'})
card_notes={
 'Mistral-7B-Instruct-v0.2':'144行含示例完整读；32k、theta1e6、无SWA与v1不同。编码v1和INST多轮协议分别描述，示例未执行，列表/张量/设备路径不视为已复现。',
 'Mistral-7B-v0.3':'90行完整读；扩词表32768，base续写示例不等于指令微调。Limitations中沿用Instruct措辞，不能反向把base当Instruct；tokenizer文件身份待采用核对。',
 'Mistral-7B-Instruct-v0.3':'201行完整读；v3 tokenizer与函数调用，工具ID恰为9个字母数字。示例只生成调用、不含完整执行回填循环；代码未运行，不复制浮动安装指令。',
 'Mixtral-8x22B-v0.1':'59行完整读；说明HF格式/参数名不同于最初torrent，base没有指令协议保证。模型名称8x22不等于176B总参数，配置有32000词表。',
 'Mixtral-8x22B-Instruct-v0.1':'250行完整读；v3 tokenizer、工具特殊标记与9字符ID，包含tokenizer一致性示例但本批未运行。其32768词表与base32000不同，不能互换输入输出表；裸编码结果设备转换需核真实类型。',
 'Mistral-Nemo-Base-2407':'149行完整读；40层d5120、32头但head_dim128，不能用d/heads替代。README写FFN14436，config/params均14336；按字段记录冲突，不静默改原卡。列出的16项指标与Instruct卡相同，不据此推导后训练收益。',
 'Mistral-Nemo-Instruct-2407':'275行完整读；Tekken、工具示例和温度建议均有固定卡片身份，不推广为当前后端安装方案。FFN14336与配置一致；指标表与base重复，指令评价优先对应博客另表。',
 'Ministral-8B-Instruct-2410':'623行含嵌入MRL许可、示例与评测完整读。8,019,808,256参数、36层，pattern(128k,32k,32k,32k)。HF config max32768而params131072，卡解释旧vLLM限制；不宣称当前实现支持范围。博客与卡中四个base基线格不同。passkey示例不是本批实测，24/80GB声明保留原条件，不执行权重下载。'}
hf=[json.loads(x) for x in (D/'hf-acquired.jsonl').read_text('utf8').splitlines()];seen={};aliases=[]
for x in hf:
 p=R/x['path'];short=x['repository'].split('/')[-1]
 if x['kind']=='revision_and_file_inventory':
  m=json.loads(p.read_bytes());rows.append({'source':x['url'],'state':'metadata_fields_read','file':rec(p),'fields':['sha','siblings[].rfilename'],
    'revision':m['sha'],'observation':'固定该仓库当日文本revision及可选文件名；不把模型元数据检索计为权重/张量检查。'})
  continue
 if x['sha256'] in seen:
  canonical=seen[x['sha256']];rows.append({'source':x['url'],'state':'byte_identical_alias','file':rec(p),'canonical':canonical,'observation':'与已读完整文本逐字节相同，复用观察，不重复领取阅读行数。'});aliases.append({'path':x['path'],'canonical':canonical,'sha256':x['sha256']});continue
 seen[x['sha256']]=x['path']
 if p.name=='README.md':note=card_notes[short]
 elif p.name=='generation_config.json':note='仅含来源标记、BOS=1/EOS=2和保存时Transformers版本；没有给采样温度/回答预算，保存版本不等于本批运行环境。'
 elif short=='Ministral-8B-Instruct-2410':note='config展开36层的9全局+27局部，max_position_embeddings32768；params用[null,32768,32768,32768]循环与131072最大位置。二者限制与后端必须分开核，不只修改一个长度字段宣称支持。'
 elif short.startswith('Mistral-Nemo'):note='d5120但head_dim128、Q32/KV8，注意力投影内宽4096；FFN14336、40层、131072词表/上下文，无滑窗，非共享embedding。'
 elif short.startswith('Mixtral-8x22B'):note='56层、d6144、Q48/KV8、FFN16384、8选2、65536完整上下文；base词表32000/Instruct32768。aux系数0.001是配置字段，不是已公开训练配方证明。'
 else:note='7B32层、Q32/KV8、d4096、FFN14336、theta1e6、无滑窗；v0.2词表32000，v0.3词表32768。params显式head_dim128，base/instruct别名按内容去重。'
 rows.append({'source':x['url'],'state':'full_file_text_read','file':rec(p),'repository':x['repository'],'revision':x['revision'],'lines':x['lines'],'ranges':[[1,x['lines']]],'observation':note})
image_notes={
 'mixtral22-blog':[
 'MMLU横轴为active parameters/cost代理，没有实际延迟或硬件成本。图形阴影最优区域不等于所有部署最省钱。',
 '知识/推理原表：8x22的HellaS88.5仍低于CommandR+88.6，Wino84.7低于85.4；缺失格保留缺失，不能把加粗等同全列最佳。',
 '法德西意各ArcC/HellaS/MMLU共12格，8x22高于该表Llama2-70B；不与先前报告不同shot或harness拼接。',
 '代码/数学表的8x22基座GSM8K maj@8=88.4、MATH maj@4=41.8，正文Instruct90.8/44.6另记；maj@1/8的shot也不同。'],
 'nemo-blog':[
 '基座8列NeMo对Gemma2-9B为7高1低，MMLU68.0<71.5；对Llama3-8B该表8列都高。128k是长度列不是第九个能力分数。',
 '多语柱状图中德语ArcChallenge的NeMo低于Llama3；其他可见柱多数更高，不写所有语言任务全胜。不从无标签柱高伪造小数。',
 'Tekken图给16语言/代码压缩比，中文/代码/意大利语1.28、韩语2.22、阿拉伯语3.02；需先定义比率方向再换算token减少比例。',
 '指令表为MTBench和WildBench，NeMo7.84/42.57，Mistral7B6.48/25.55、Llama3-8B6.85/28.77；caption指定GPT4o judge，与卡片重复基座指标分开。'],
 'ministral2410-blog':[
 '基座原表10指标。与HF卡的Mistral7B GSM8K、Llama3.1 GSM8K、Llama3.2 HumanEval/GSM8K四格不同；该表3B对7B仅HumanEval更高，不能把末段综合宣传套到基座全表。',
 '预训练柱图用多语言/常识聚合项，未给完整聚合定义；不能只用旁边表三语言或五项简单平均重造柱值。',
 '指令原表明确GPT4o judge；8B在WildBench41.3低于Gemma2-9B43.8，内部工具bench的其他模型N/A不能视为0。',
 '3B指令柱图的MT-Bench Dev与表格0至10量表名称/尺度不同，图上用百分式纵轴；不能无说明拼成同尺度平均分。',
 '8B指令柱图保留WildBench劣势，MBPP仅略高Llama；未读到样本数或误差条，不推断显著性。'],
 'mistral3-blog':[
 'Large3基座图五项对DeepSeekV3.1为4高1低，对KimiK2为2高3低；这只是该联合发布图，不等于Large3报告或完整家族核读。',
 'Instruct图有general与multilingual两组pairwise胜负，脚注为第三方人评；无样本量/置信区间，53%不直接推断统计显著。',
 '历史LMArena1418±11与1421±4/1423±7等区间重叠；不将此发布时截图当当前排名或显著差异。',
 'GPQA-vs输出token图与报告Figure5同一内容，映射复用，不算第二次独立实验；可见标签均Instruct，未给同tokenizer/同硬件成本控制。']}
for x in json.loads((D/'images-acquired.json').read_bytes()):
 rows.append({'source':x['url'],'state':'original_image_viewed','file':rec(R/x['path']),'parent_page':x['page'],'image_number':x['image_number'],
  'observation':image_notes[x['page']][x['image_number']-1]})
target=R/f'research/reading/{D.name}.jsonl'
with target.open('x',encoding='utf8',newline='\n') as f:
 for row in rows:f.write(json.dumps(row,ensure_ascii=False)+'\n')
counts={'journal_records':len(rows),'report_text_pages':14,'report_original_pages_viewed':7,'blog_images_viewed':17,
 'report_figures':6,'report_tables':5,'report_algorithms':2,'full_web_visible_texts':len(web_notes),'web_visible_lines':sum(x['lines'] for x in rows if x['state']=='full_extracted_visible_text_read'),
 'HF_mapped_texts':29,'HF_unique_texts':len(seen),'HF_unique_lines':sum(x['lines'] for x in rows if x['state']=='full_file_text_read'),
 'HF_mapped_lines':sum(x.get('lines',0) for x in hf),'aliases':aliases,'metadata_scoped_records':9,'Datawhale_credit':0,
 'duplicate_figure_mapping':{'web_image':'mistral3-blog-04.webp','report':'Ministral3 v1 Figure5 on page9','new_independent_experiment':False}}
assert len(rows)==76 and len(seen)==23 and len(aliases)==6 and counts['HF_unique_lines']==2034 and counts['web_visible_lines']==460
with (D/'reading-counts.json').open('x',encoding='utf8') as f:json.dump(counts,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({k:v for k,v in counts.items() if k not in ['aliases','duplicate_figure_mapping']}))
