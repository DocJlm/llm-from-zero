from pathlib import Path
import json,hashlib,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-dense-a13b-intake-v1'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)}
def write(p,value):
 with p.open('x',encoding='utf8',newline='\n') as f:json.dump(value,f,ensure_ascii=False,indent=2);f.write('\n')
def jsonl(p,rows):
 with p.open('x',encoding='utf8',newline='\n') as f:
  for row in rows:f.write(json.dumps(row,ensure_ascii=False)+'\n')
acquisitions=[]
for p in sorted(D.glob('acquisition-*.json')):
 v=read(p);rows=v['sources'] if isinstance(v,dict) else v
 for row in rows:
  assert row['status']==200 and sha(R/row['path'])==row['sha256'],row
  acquisitions.append({'acquisition_record':p.name,**row})
unique={}
for row in acquisitions:
 k=row['path']
 if k in unique:assert unique[k]['sha256']==row['sha256']
 else:unique[k]=row
cache=[rec(p) for p in sorted(C.rglob('*')) if p.is_file()];write(D/'cache-file-index.json',cache)
full={
 'Tencent-Hunyuan-7B-0124/README_CN.md':(104,'首发预训练/指令两表、语料和部署入口；7B名字不能替代历史版本。'),
 'Tencent-Hunyuan-7B-0124/README.md':(108,'英文指令表也含全部11行及MMLU，不能把检索截断当作缺行。'),
 'Hunyuan-7B/README_CN.md':(749,'尺寸与量化成绩不全单调；Transformers例子缺逗号并误用text；完整解码首个answer可能取到输入。'),
 'Hunyuan-A13B/README.md':(364,'模型80B/13B与快慢模式、Transformers/vLLM/SGLang/量化部署分开；命令和硬件描述不是本批执行结果。')}
differences={x['repository']:x for x in read(D/'dense-readme-differences.json')};groups=read(D/'template-groups.json');groupmap={p:g for g in groups for p in g['snapshots']}
installed={x['path']:x for x in read(D/'installed-source-scope.json')}
files=[]
for pstr,src in sorted(unique.items()):
 p=R/pstr;rel=p.relative_to(C).as_posix();row={**rec(p),'source_url':src['url'],'status':'downloaded_not_read','new_full_read_credit':False,'note':'固定与下载不构成通读；采用源码/训练/许可/其余文档按后续实际范围继续。'}
 if rel in full:
  n,note=full[rel];assert len(p.read_text(encoding='utf8').splitlines())==n;row.update(status='full_text_read',actual_lines=[1,n],new_full_read_credit=True,note=note)
 elif rel.split('/')[0] in differences and p.name=='README_CN.md':
  diff=differences[rel.split('/')[0]];row.update(status='mapped_to_read_central_with_substantive_differences_read',base='Hunyuan-7B/README_CN.md',difference_blocks=len(diff['edits']),identical_small_variant_sha256=diff['other_sha256'],note='三个小模型README同字节；49块对齐差异的实质新增内容读一次，空白差异程序识别。部署段仍指向A13B，不能当小模型硬件下限。')
 elif p.name=='config.json' and rel.startswith(('hf/','hf-historical/')):
  row.update(status='selected_fields_inspected',scope='architecture/model_type, hidden/layers/Q/KV/head_dim, vocab, position/RoPE, CLA, MoE/shared/topk, token IDs; structured all-fields matrix retained, not all14JSON full-text-read credit',note='历史0124与现版配置分开；0.5B/4B显式头维128且Q投影宽不等于隐藏宽；14份均未启用CLA。')
 elif p.name=='tokenizer_config.json' and p.parent.relative_to(R).as_posix() in groupmap:
  g=groupmap[p.parent.relative_to(R).as_posix()];row.update(status='chat_template_full_text_read_other_fields_selected',template_sha256=g['sha256'],template_group_snapshots=g['snapshots'],note='14份按4种完整模板文本去重；长度/特殊标记字段为局部核对。模板216组合与8原创字符串夹具，无Tokenizer实例/词表ID核验/模型。')
 elif p.name=='generation_config.json' and rel.startswith('hf/'):
  row.update(status='selected_fields_inspected',scope='BOS/EOS/PAD, temperature, top_p, top_k',note='小Dense生成BOS120000与模型config的1不同；7B/A13B多EOS；实际停止行为待代码与分词检查。')
 elif rel=='hf-historical/Hunyuan-7B-Instruct-0124/tokenization_hy.py':
  row.update(status='partial_text_read',actual_lines=[1,155],note='旧HYTokenizer初始特殊ID127957、5个基础和205扩展token；未读余下定义，未实例化。')
 elif rel=='Hunyuan-A13B/report-github.pdf':
  row.update(status='full_extracted_text_read_with_selected_original_pages',text_pages=list(range(1,15)),original_pages_viewed=[3,7,8,9,10,11],new_full_read_credit=True,note='含参考文献12–14页；7表与1图原页查看。字段/表格的限制与正文矛盾分别记录，不声称全部引用论文已读。')
 elif rel=='Hunyuan-A13B/report-arxiv-v1.pdf':
  row.update(status='deduplicated_all_page_comparison_and_all_changed_blocks_read',compared_pages=14,changed_blocks_read=10,original_pages_viewed=[1,2],note='7页词序一致、7页10差异块全读；日期/措辞/引用版面，不再计一份独立全文。')
 elif p.suffix=='.json' and p.name in {'head.json','tree.json','history.json','release-tree.json','current-tree.json','metadata.json','repo.json'}:
  row.update(status='identity_metadata_selected_fields',note='仅用于版本/日期/路径/文件大小与LFS对象身份；不是正文通读或权重张量比较。')
 files.append(row)
for pstr,scope in installed.items():
 files.append({**rec(R/pstr),'status':'partial_text_read','actual_lines':scope['actual_read_lines'],'source':'installed transformers4.57.3','new_full_read_credit':False,'note':'Dense注意力147–236核显式head_dim/QK归一/cache接口；模板工具393–465核ImmutableSandboxedEnvironment；仅相应片段，不计整文件。'})
jsonl(R/'research/reading/hunyuan-dense-a13b-files-v1.jsonl',files)
notes=[
 '摘要80B总/13B激活、20T材料及256K；页眉2025-06-26不是arXiv提交日期。',
 '引言扩展预训练、快慢CoT与推理优化；数据按STEM/通用过滤、抽取和难度分级，250B池不等于恒定采样比例。',
 '表1为32层/32Q/8KV、1共享+64路由Top8/FFN3072；4K基础20T、8K退火300B、32K/256K扩展，长文token量未知。',
 '推理SFT数学/代码/逻辑/科学分域构造；RL150K按2:2:1:1且10%与SFT重合，删除选择/判断/证明不等于模型不能处理这些题。',
 '推理奖励的答案模型与代码沙箱分开；GRPO长度24K到32K、移除KL，通用SFT扩展情景；原训练服务未复现。',
 '通用任务环境、30多种agent指令及奖励设计；生成式裁判与规则服务不能混为客观无误的判分器。',
 '快模式印成两个think起始标签，原页no_think下划线存在；后训练图四阶段。不能用提取文本自动纠正原文。',
 '表2实际对Large11/14而文字称12/14；CMATH加粗不为最大；对Qwen3共同12项赢7项，缺值不是0。',
 '表3/4二十共同任务，快模式ComplexFuncBench和C3较高；ArtifactsBench/McEval不可硬配；不具备匹配token/延迟逐题证据。',
 '表5三长文任务不能任意平均成总能力；RULER说明与优化段分开；没有硬件参数就不能从后端宣传推出设备速度。',
 '表6四档QA至128K，A13B等权76.475与原Avg76.7聚合口径未知；表7batch/长度不同，缺硬件/卡数/后端。',
 '参考文献AIME、GQA、评测与门控等条目读过；阅读书目不等于阅读全文，BFCL作者条目与arXiv差异另存。',
 '参考文献RULER/PenguinScrolls与训练/推理相关条目读过；引用链接只用于来源定位，不增加论文通读信用。',
 '参考文献Large、BBH/评测和GLU等条目；GLU页间流动参与版本对齐，不是新架构结论。']
pages=[]
for i,note in enumerate(notes,1):
 p=C/f'Hunyuan-A13B/github/page-{i:02d}.txt';pages.append({**rec(p),'page':i,'status':'full_extracted_page_text_read','note':note,'original_page_viewed':i in [3,7,8,9,10,11]})
jsonl(R/'research/reading/hunyuan-a13b-pages-v1.jsonl',pages)
old=read(R/'research/hunyuan-intake-v1/existing-reading-reconciliation.json')['records'];assert len(old)==17
for row in old:assert hashlib.sha256((R/row['record_file']).read_bytes().splitlines()[row['line']-1]).hexdigest()==row['row_sha256']
a13b=[row for row in old if 'A13B' in row['existing'].get('path','')];assert len(a13b)==8
write(D/'existing-reading-reconciliation.json',{'all_17_prior_row_hashes_unchanged':True,'A13B_5_articles_1_notebook_2_figures':a13b,'new_Datawhale_full_read_credit':0,'resolved_adopted_claim':'A13B architecture 64 routed/Top8+1shared from primary table and configurations, not16/Top1','remaining':'Tokenization/training and deployment exact paths, unviewed media and other tutorial issues remain; no wholesale unrelated product audit.'})
for row in read(D/'historical-artifact-comparison.json'):
 for label in ['release','current']:
  assert any(x['path'].endswith('.bin') for x in row['files'][label])
write(D/'lineage-observations.json',{'scope':'Selected config changes and repository file/LFS metadata inspected; no weights downloaded','observations':['Both Jan24 configurations HunYuanForCausalLM/vocab129024/maxposition4096; current0124Instruct DenseV1/vocab128167/maxposition32768.','Current0124Instruct lists same original bin LFS object and an additional single named model-00001-of-00004 safetensors entry; complete shard availability/loading not established.','Pretrain original bin LFS OID unchanged across the selected tree metadata. This checks metadata identity, not local tensor equality or current config compatibility.','12distinct current model IDs plus2historical revisions; old IDs are not automatic redirects to the newer family.'],'historical_revisions':read(D/'historical-selection.json'),'weight_tensor_equivalence_checked':False})
write(R/'research/manifests/hunyuan-dense-a13b-intake-v1.json',{'date_started':'2026-10-23','date_finished':'2026-10-24','repositories':read(D/'acquisition-primary.json')['repositories']|{name:row['revision'] for name,row in differences.items()},'current_HF':read(D/'hf-model-index.json')+read(D/'extra-hf-model-index.json'),'historical_HF':read(D/'historical-selection.json'),'unique_downloaded_sources':len(unique),'acquisition_records_including_duplicates':len(acquisitions),'cache_files':len(cache),'cache_index':rec(D/'cache-file-index.json'),'files':list(unique.values()),'final_reading_ledger':'research/reading/hunyuan-dense-a13b-files-v1.jsonl','acquisition_not_read_fields_are_historical':True,'weights_downloaded':False,'upstream_cache_committed':False})
oldgroups=read(R/'research/expert-cache-lab-v1/preservation-check.json')['old_cache'];n=0
for group in oldgroups:
 rows=read(R/'research'/group['batch']/'cache-file-index.json')
 for row in rows:assert sha(R/row['path'])==row['sha256']
 n+=len(rows)
assert n==1420
for index,expected in [('research/expert-cache-lab-v1/lab-file-index.json',72),('research/hunyuan-large-formal-v1/final-source-lock.json',84)]:
 rows=read(R/index);assert len(rows)==expected
 for row in rows:assert sha(R/row['path'])==row['sha256']
for name in ['hunyuan-intake-v1','hunyuan-code-v1','expert-cache-lab-v1']:
 for row in read(R/'research'/name/'final-draft-source-lock.json'):assert sha(R/row['path'])==row['sha256']
assert not subprocess.check_output(['git','diff','--name-only','HEAD','--','docs','labs'],cwd=R).strip()
write(D/'preservation-check.json',{'passed':True,'old_cache_files':n,'old_cache':oldgroups,'Lab145_files':72,'latest_formal_source_files':84,'three_prior_draft_source_locks_unchanged':True,'old_reading_rows':17,'docs_labs_unchanged':True})
write(D/'reading-final.json',{'status':'bounded_reading_phase_complete_full_family_incomplete','GitHub_report_text_pages':14,'GitHub_original_pages_viewed':[3,7,8,9,10,11],'arxiv_original_pages_viewed':[1,2],'arxiv_dedup_changed_blocks_read':10,'full_README_files':4,'small_README_mapped_files':3,'config_snapshots_selected_fields':14,'unique_template_texts_full_read':4,'template_snapshot_mappings':14,'partial_code_sources':3,'new_Datawhale_credit':0,'remaining':'Full adopted Dense/MoE/legacy code and actual tokenizer/tensor contracts; Lab146 implementation and formal pages; remaining Hunyuan and book.'})
print({'unique_downloads':len(unique),'acquisition_rows':len(acquisitions),'cache_files':len(cache),'file_ledger_rows':len(files),'page_ledger_rows':len(pages),'old_cache_unchanged':n,'old_A13B_reading_rows':len(a13b)})
