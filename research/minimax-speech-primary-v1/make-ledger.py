from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/minimax-speech-primary-v1'
def read(p):return json.loads(p.read_bytes())
def pack(x):return json.dumps(x,ensure_ascii=False,indent=2)+'\n'
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
notes={
1:'摘要与引言把AR/NAR时长建模取舍作为动机；32语言为作者声明，不能从摘要获得训练规模或当前产品内部配置。',
2:'说话人编码器联合训练与冻结验证模型目标不同；Flow-VAE用于表示分布，随后还有生成潜在的Flow Matching；宣传性质量总结不能替代表格。',
3:'图1链为speaker条件+文字→AR→FM→Flow-VAE decoder；语音token25Hz、CTC监督、文字BPE；参考音频应不同于目标。',
4:'作者严格定义zero为未转写参考音频且无说话人微调；one额外有配对示例。其他论文命名可能不同，不用标签直接排序。',
5:'图2比较仅提示/条件/条件加提示；FM建模连续latent，训练随机使用句首prompt；Flow-VAE中的可逆映射不能混同后续FM。',
6:'图3与四公式实际对照：图中encoder z一支进decoder一支进flow/KL；式1缺显式期望，式2变换方向需自行明确。本书用声明u=az+b的原创算例核密度，不猜私有实现。',
7:'训练32语言、双ASR/VAD标点核查、保留稳态噪声。表1zero中文WER.83与one.99、SIM.783/.799；WER基于识别器，真实音频WER也非0。',
8:'自然度结论属于作者主观评测；脚注明确论文对应Speech-02-HD，02-Turbo不同架构，T2A-01-HD为更早模型。',
9:'图4日期2025-05-12；1153±24和1151(-14,+12)区间重叠，不能仅点估计判显著或当前排名；多语种段声称24×100、两声音各50。',
10:'表2逐24行核：MiniMax WER更低11语言、更高13语言，SIM24行更高；粤语WER34.111仍高，不能概括所有语言都无错。',
11:'表3以中文声音作参考到7目标语言；zero七项WER均低、one七项SIM均高；该方向不能推成全部32×32语言对。',
12:'表4OnlyPrompt WER最低1.207，固定SpkEmbed zero SIM.746高于学习encoder zero .730；原文警告同一目标参考泄漏。',
13:'表5STOI均.993；表6one中文Flow-VAE WER.901高于VAE.873，图表行归属经原版核。情绪LoRA参考情绪匹配会弱化控制。',
14:'同文本多情绪、随机/中性参考是解耦设计；T2V融合结构化属性和自然描述，PCA128只是声音表示压缩维度，0可表示未知。',
15:'PVC冻结AR底座只优化目标音色条件嵌入，推理替代编码器输出；有额外说话人优化，不等于zero-shot。未公开具体优化预算。',
16:'结论结束并开始参考文献；结论支持32语言的作者陈述，不等于24语数据集以外均已评价。阅读参考条目不授予被引论文通读信用。',
17:'参考文献包括NICE/RealNVP、CosyVoice、F5/E2/FireRed、LoRA等；本批只读条目，不把这些论文计为新增通读。',
18:'参考文献连接VITS/Glow/MelGAN/BASE-TTS与prefix/P-tuning、PCA、FM；具体架构超参数不能从标题外推。',
19:'参考条目含VALL-E、CAM++、Spark-TTS等，说明说话人验证与语音生成来源不同；无这些被引物新增全文信用。',
20:'贡献者附录20姓名按字母顺序列，不据顺序推断具体贡献或责任。'
}
visual={3:'图1文字与说话人条件到AR/FM/decoder方向已核',5:'图2三种prompt/condition路径与虚线示例已核',6:'图3及式1至4，包括绝对值Jacobian和缺期望问题已核',7:'表1五模型/模式的中文与英文四数值列已核',9:'图4历史日期、点估计、区间和样本出现数已核',10:'表2完整24行四数值列已核',11:'表3完整七语言WER/SIM取舍已核',12:'表4五行条件方式及非全面改善已核',13:'表5/6行归属、STOI持平与中文one WER例外已核'}
cache=[rec(p) for p in sorted(C.rglob('*')) if p.is_file()];sources=[]
for name in ['initial-acquisition','followup-acquisition','dataset-acquisition']:
 for x in read(D/(name+'.json')):sources.append({**x,'acquisition_batch':name})
assert len(sources)==39 and all(x['status']==200 for x in sources)
index={x['path']:x for x in cache};inspection=read(D/'source-inspection.json');ds={x['path']:x for x in inspection['dataset']['rows']};ledger=[]
for row in cache:
 rel=Path(row['path']).relative_to(C.relative_to(R)).as_posix();state='acquired_not_read';note='仅取得或派生文件，未授予全文阅读/试听信用。';ranges=[]
 if rel.startswith('paper/pages/'):
  n=int(Path(rel).stem);state='full_text_read';note=notes[n];ranges=[[1,len((R/row['path']).read_text(encoding='utf8').splitlines())]]
 elif rel.startswith('paper/rendered/'):
  n=int(Path(rel).stem.split('-')[-1]);state='image_fully_viewed' if n in visual else 'rendered_not_viewed';note=visual.get(n,'已渲染，未打开本页PNG；文字阅读另记。')
 elif rel=='paper/paper-v1.pdf':state='full_text_with_selected_visuals_read';note='20页文本逐页读；9页PNG含全部4图/6表/4式实际查看；其余11PNG不计实看。'
 elif rel in ['paper/layout.txt','paper/layout-utf8.txt']:state='extraction_diagnostic_only';note='保留失败提取原件：默认编码无法UTF8解码；显式UTF8含67对surrogate，已另生成无损合并版本。'
 elif rel=='paper/layout-normalized.txt':state='duplicate_text_mapping';note='与20个已读逐页文本同一提取流；67代理对合并、0未映射/替换字符，不双计阅读。'
 elif rel=='demo/body.txt':state='full_text_read';note='474行article讲解/表格文字已读；两例明确多次生成+后处理+音效，部分对照标非克隆声音；110音频URL未听，不能把表格描述当听感。';ranges=[[1,474]]
 elif rel=='speech26/body.txt':state='full_text_read';note='45行正文读：低延迟/格式处理/FluentLoRA/40+语言为发布陈述；缺测量口径和完整失败集，未听嵌入媒体。';ranges=[[1,45]]
 elif rel=='speech28/body.txt':state='deduplicated_full_text_read';note='42行与前批Speech2.8正文同字节；本轮复核版本/声音标签/克隆陈述，不新增全文信用，不转移旧Lab114试听确认。';ranges=[[1,42]]
 elif rel=='docs/body.txt':state='partial_text_read';note='已读320行渲染main：8版本枚举、2.8声音标签、quality仅指定非流式模型、无报错fallback、hex/url与流式字幕语义；折叠child attributes未展开，不称全部API审计。';ranges=[[1,320]]
 elif rel=='dataset/README.md':state='full_text_read';note='CC-BY-SA-4.0字段、24语/100句/两音频说明、speaker_key|text格式与prompt转写路径已读；实际文件分布另核，README不能替代计数。';ranges=[[1,len((R/row['path']).read_text(encoding='utf8').splitlines())]]
 elif row['path'] in ds:
  q=ds[row['path']];state='machine_structure_parsed_not_semantically_read';note=f"全文件结构解析：{q['records']}请求，{q['distinct_texts']}不同文本，声音计数{q['speaker_counts']}；不是该语逐句通读/翻译/听核。"
  if q['language'] in ['chinese','english']:state='partial_text_read_and_full_structure_parse';ranges=[[1,4]];note+='人工仅看首4行；英文包含影视等现成语句，不打包为本书原创素材。'
  if q['language']=='portuguese':state='partial_text_read_and_full_structure_parse';ranges=[[70,71]];note+='人工对照70/71行完全相同，保留原分母并另列去重敏感性。'
  if q['language']=='cantonese':state='partial_text_read_and_full_structure_parse';ranges=[[49,51],[61,64],[100,100]];note+='人工抽读所列行，并核全部连续ID段；62/38异于论文50/50。'
 elif rel=='dataset/speaker/prompt_text.txt':state='partial_text_read_and_full_structure_parse';ranges=[[1,4]];note='48条文件名/转写结构全解析，匹配48元数据音频basename；人工仅首4行，未听、未下载音频。'
 elif rel in ['dataset/meta.json','metadata/github-pages-repo.json','metadata/github-pages-head.json','metadata/github-pages-tree.json','metadata/hf-model-search.json']:
  state='metadata_inspected';note={'dataset/meta.json':'固定0721440、公有nongated、CC-BY-SA-4.0字段与文件表；音频文件表不是音频解码。','metadata/github-pages-repo.json':'核官方Pages仓库main和无repo license字段；不将此视作模型开源许可。','metadata/github-pages-head.json':'固定演示提交990c6fc；用于与线上HTML同字节对照。','metadata/github-pages-tree.json':'133个Speech子树条目，媒体/页面/PDF；窄子树没有Python实现，不推论全部组织仓库。','metadata/hf-model-search.json':'author=MiniMaxAI且search=Speech返回空；仅此查询范围，不证明任何渠道均无开放权重。'}[rel]
 elif rel in ['demo/index.html','demo/index-fixed.html']:state='html_extracted_dedup_verified';note='固定Git版本与线上HTML逐字节一致；只读派生article文本，不称HTML/CSS/JS逐行通读。'
 elif rel in ['speech26/release.html','speech28/release.html','docs/speech-intro.html']:state='html_extracted';note='仅派生main正文阅读及媒体URL提取；隐藏脚本和未展开子属性未通读。'
 elif rel=='paper/abs.html':state='metadata_inspected';note='通过arXiv公开页核唯一v1/2025-05-12及标题/作者，非正文替代品。'
 elif rel=='paper/html.html':state='acquired_not_read';note='备用HTML已取得，本批正文采用PDF逐页文本和原图；不额外计HTML通读。'
 ledger.append({'source_path':row['path'],'bytes':row['bytes'],'sha256':row['sha256'],'state':state,'line_ranges':ranges,'observation':note,'audio_listened':False})
assert len(ledger)==len(cache)
(D/'cache-file-index.json').write_text(pack(cache),encoding='utf8');(D/'source-manifest.json').write_text(pack(sources),encoding='utf8');(D/'source-reading.json').write_text(pack(ledger),encoding='utf8');(D/'paper-reading.json').write_text(pack([{'page':n,'text_path':f'.references/minimax-speech-primary-v1/paper/pages/{n:02}.txt','text_read':True,'PNG_actually_viewed':n in visual,'observation':notes[n],'visual_observation':visual.get(n)} for n in range(1,21)]),encoding='utf8')
(R/'research/reading/minimax-speech-files-v1.jsonl').write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in ledger),encoding='utf8')
print(json.dumps({'cache_files':len(cache),'acquired_sources':len(sources),'paper_text_pages':20,'paper_PNGs_viewed':len(visual),'new_audio_listened':0}))
