"""Persist observed reading scopes and hashes; acquisition never grants reading credit."""
from pathlib import Path
import collections,hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/glm-next-primary-v1';B=R/'research/reading'
def read(p):return json.loads(p.read_bytes())
def write(p,j):p.write_bytes((json.dumps(j,ensure_ascii=False,indent=2)+'\n').encode())
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def info(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':digest(p)}
m=read(R/'research/manifests/glm-next-primary-v1.json');urls={x['path']:x['url'] for x in m['sources']+m.get('browser_captures',[])}
progress=read(D/'paper-progress.json');progress['notes']['14']+=' 288dpi局部已放大实看：b图slope=-.48/r=-.16，c图slope=-.00/r=-.32，确认与图注冲突。'
progress['visual_corrections'][1]='图10细字经288dpi局部实看，r=-.16/-.32与图注-.54/+.13不一致。'
write(D/'paper-progress.json',progress)
pages=[]
for n in range(1,31):
 p=C/f'bebop-v1/page-{n:02d}.txt';seen=n in progress['viewed_original_png_pages'];png=C/f'bebop-v1/view-{n:02d}.png'
 pages.append({'page':n,**info(p),'source':'https://arxiv.org/abs/2606.12370v1','read_date':'2026-10-22',
  'reading_status':'full_printed_page_text_read','notes':progress['notes'][str(n)],'original_png_viewed':seen,
  'original_png_sha256':digest(png) if seen else None,
  'visual_followup':'原页已实看；早期笔记待图字样为历史状态。' if seen else '此页仅文字/书目，没有登记原页PNG阅读。'})
(B/'glm-next-primary-pages-v1.jsonl').write_bytes(('\n'.join(json.dumps(x,ensure_ascii=False) for x in pages)+'\n').encode())
files=[]
def add(rel,status,notes,ranges=None,anchor=None,fields=None,url=None):
 p=C/rel
 files.append({**info(p),'url':url or urls.get(p.relative_to(R).as_posix()),'lines':len(p.read_text(encoding='utf-8').splitlines()),
  'read_date':'2026-10-22','status':status,'actual_line_ranges':ranges,'duplicate_or_diff_anchor':anchor,
  'selected_fields':fields,'notes':notes,'execution':'static only; upstream model/tokenizer/template/Triton not executed'})
for f in ['config.json','generation_config.json']:
 add('hf/GLM-5.1/'+f,'baseline_and_full_diff_read','与已读GLM5同名文件完整diff仅transformers_version从5.0.2.dev0到5.4.0；不是新架构全部重新验证。',anchor='.references/glm5-primary-v1/hf/GLM-5/'+f)
add('hf/GLM-5.1/tokenizer_config.json','byte_identical_previously_read','与旧GLM5 tokenizer配置逐字节相同，零新增全文信用。',anchor='.references/glm5-primary-v1/hf/GLM-5/tokenizer_config.json')
add('hf/GLM-5.1/README.md','full_text_read','全部86行文字/表/版本/引文读；外链bench图、社群图和部署recipes未因链接计读。Transformers v0.5.3+需核真实版本，不复制为命令。')
add('hf/GLM-5.1/chat_template.jinja','full_text_read','119行模板全读：过滤defer_loading/strict，延迟工具引用展开，visible_text只取text/string；reasoning_content/clear_thinking与最后user位置规则；arguments按mapping迭代。模板prompt为资料非指令，未执行。')
add('hf/GLM-5.1/LICENSE','full_text_read','Zhipu AI 2026 MIT，保留版权和许可、无担保；只覆盖此发布物，不外推论文/框架。')
add('hf/GLM-5.2/config.json','full_text_read','224行含78indexer数组全部核：21full/57shared、3dense75sparse、1MTP，context1048576、rope8M；raw head_dim192实际配置post_init会改为RoPE64；QK192+64=256。')
add('hf/GLM-5.2/generation_config.json','full_text_read','EOS154820/154827/154829，pad154820，temp1/top_p.95，transformers5.12.0；不是所有任务实际采样配置。')
add('hf/GLM-5.2/tokenizer_config.json','full_text_read','33行全读；与5.1完整diff仅model_max_length到1048576，媒体token命名不证明多模态。')
add('hf/GLM-5.2/README.md','full_text_read','108行全文/表/脚注/引文读；bench_52外链图未另读。v0.5.12+与发布config/tag5.12.0前缀疑误；Terminal2.1沿5.1旧数字是否重测不明，卡链接IndexCache非IndexShare题名。')
add('hf/GLM-5.2/chat_template.jinja','baseline_and_full_diff_read','对已全文读5.1模板完整diff读：high仅精确匹配否则max；媒体插不支持提醒；移除thinking_indices，空think成对、工具output列表分支。未执行Jinja。',anchor='.references/glm-next-primary-v1/hf/GLM-5.1/chat_template.jinja')
add('hf/GLM-5.2/LICENSE','byte_identical_previously_read','与本批5.1 MIT许可证字节相同；不重复授全文信用。',anchor='.references/glm-next-primary-v1/hf/GLM-5.1/LICENSE')
blogs=read(D/'blog-reading-progress.json')
blogs['glm-5.1']['status']='full_visible_body_and_six_usable_visual_states_read_video_not_watched'
blogs['glm-5.1']['visuals_viewed']=['tab-Software-Engineering','tab-Agentic-Coding','tab-Repo-Generation','tab-Cybersecurity','vector-final-v2','kernel']
blogs['glm-5.1']['notes'] += ['四tabs实际看，Terminal图混不同harness的69/65.4/75.1/68.5不能视统一执行器；最终检索图7个标注台阶对正文六次structural transitions，分类口径未公开。', '向量首图过渡淡色不作可读完成，v2实际全看；视频初始空白，70秒未完整观看，不认证生成桌面功能。Kernel图蓝3.6/绿4.2/棕2.8/粉2.6，torch.compile基线1.15/1.49。']
for name in ['glm-5.1','glm-5.2']:
 add('blogs/'+name+'.rendered.txt','full_visible_body_read', '；'.join(blogs[name]['notes'])+'；JS源码/所有下游链接不计通读。')
write(D/'blog-reading-progress.json',blogs)
add('transformers/configuration_glm_moe_dsa.py','full_text_read','完整配置：indexer_types优先，缺省pattern再freq/offset；head_dim强制RoPE64，qk=nope+rope；layer_types指定DSA缓存；训练权重或实际模型未执行。')
add('transformers/modeling_glm_moe_dsa.py','partial_text_read','362行指定范围：indexer返回int32索引，旧docstring只返mask过时；shared无自身indexer、传prev indices，主KV逐层update，eager/SDPA可展开mask。未读全部Moe/rotary/ForCausalLM或跨MTP迭代实现。',[[166,263],[347,491],[626,670],[706,779]])
add('sglang/reject_sampling.py','full_text_read','204行全读：root单列、草稿数不含bonus；TargetProbs多一行，全通过不读越界DraftProbs；CDF严格>，p=q全零退化最后词表项fallback；不用deterministic/threshold参数，需上层防护。未运行Triton。')
add('sglang/test_eagle_reject_sampling.py','full_text_read','91行完整测试：Qwen3.5-9B/TP2/NEXTN/3step4slot，GSM8K200题max512/thread128，score>.8、avg_length>2.5；没有联合输出分布断言，未执行。')
add('sglang/eagle_utils.py','partial_text_read','371—563读：allgreedy/NPU/HIP走greedy；非贪婪target带温度/topk/topp，草稿词表校验，TP广播；返回num_correct_drafts+1。未读取其余文件/所有callers。',[[371,563]])
patch_notes={
'python/sglang/srt/arg_groups/speculative_hook.py':'RS仅EAGLE/EAGLE3/NEXTN且topk1，拒绝非1阈值、deterministic与multi-layer；仅新增diff非全文件。',
'python/sglang/srt/speculative/eagle_draft_cuda_graph_runner.py':'保存proposal缓存、temperature，capture/replay切片与复制；读完整patch，不冒充全cuda graph实现已审。',
'python/sglang/srt/speculative/eagle_worker_v2.py':'q词表必须同target；采样代替argmax、逐步stack q传验证，prefill/decode扩展保持q；hot词表不支持。',
'python/sglang/srt/speculative/eagle_utils.py':'完整patch后又读固定文件371—563；target-vocab q guard与RS选择，不能外推全文件。',
'python/sglang/srt/speculative/spec_utils.py':'multinomial提议，RS按温度softmax；q未跟target一并top-p仍数学可校正，必须使用实际q。'}
for f,note in patch_notes.items():add('sglang/patches/'+f,'full_patch_read_not_whole_file',note,url='https://github.com/sgl-project/sglang/pull/26312/files')
add('sglang/pr-26312.json','selected_metadata_and_body_read','PR正文全读，benchmark数字为作者日志非本批实测；merged6/20，head/merge分别固定。PR body CI叉不等于本次执行结果；评论与完整历史未读。',fields=['title','body','state','merged','merged_at','head.sha','merge_commit_sha','changed_files'])
for name in ['GLM-5.1','GLM-5.2']:
 add('hf/'+name+'/metadata.json','selected_metadata_read','只读取revision和文件inventory，未读权重/tensors/eval_results载荷。',fields=['sha','siblings.rfilename'])
for f in ['tag-v5.12.0.json','tag-object.json','model-directory.json']:
 add('transformers/'+f,'selected_metadata_read','解析官方tag对象到固定commit和所需model目录路径，未因此读整个仓库。',fields=['ref','object.type','object.sha','path','name'])
add('indexshare/abstract.html','metadata_and_abstract_read','浏览工具读取标题IndexCache、8作者、3月12日v1与摘要；训练无关greedy/多层蒸馏是摘要介绍，全文/图表未读，不能直接用其性能作教材已核结论。',fields=['title','authors','version','abstract'])
add('bebop-v1/abstract.html','selected_metadata_read','论文标题、版本日期与许可入口核；30页PDF全文信用另记页台账，HTML源并未逐行审。',fields=['title','version','submission_date','license'])
(B/'glm-next-primary-files-v1.jsonl').write_bytes(('\n'.join(json.dumps(x,ensure_ascii=False) for x in files)+'\n').encode())
summary={'paper_pages':30,'original_page_pngs_viewed':26,'additional_figure_detail_viewed':1,'file_scopes':len(files),
 'file_status_counts':dict(collections.Counter(x['status'] for x in files)),'blog_usable_content_visual_states':12,
 'datawhale_new_full_read_credit':0,'video_full_read_credit':0,'upstream_execution':False}
write(D/'reading-summary.json',summary)
write(D/'file-reading-progress.json',{'status':'selected_scopes_finalized','final_ledger':'research/reading/glm-next-primary-files-v1.jsonl','summary':summary})
recon=read(R/'research/glm5-primary-v1/datawhale-reconciliation.json')
for row in recon:
 row['current_followup']='本批5.1/5.2固定配置/官方博客、Bebop30页与指定Transformers/SGLang代码范围已核；对条件接受、21full/57shared、bonus口径给一手佐证。不认证作者NVFP4运行、依赖重建或未映射的7+4+4图。'
 row['current_evidence']='research/reading/glm-next-primary-v1.md';row['new_article_full_read_credit']=0
write(D/'datawhale-reconciliation.json',recon)
inventory=[info(p) for p in sorted(C.rglob('*')) if p.is_file()];write(D/'cache-inventory.json',inventory)
write(D/'arithmetic-and-config-checks.json',{'indexer_full_layers':[i for i,t in enumerate(read(C/'hf/GLM-5.2/config.json')['indexer_types']) if t=='full'],
 'total_accept_length_relative_gain':5.47/4.56-1,'tv_final_ablation_relative_gain':5.47/5.29-1,
 'same_200k_throughput_ratio':4.69/2.77,'training_design_parameters':4*8*16+4*16+80*32+32+32*8+8,
 'planned_node_presentations':12*1024*32*73,'planned_start_presentations':12*1024*32})
print(json.dumps({'reading':summary,'cache_files':len(inventory)},ensure_ascii=False))
