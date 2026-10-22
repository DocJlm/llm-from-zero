from pathlib import Path
from collections import Counter
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/minimax01-primary-v1'
manifest=R/'research/manifests/minimax01-primary-v1.json';m=json.loads(manifest.read_bytes())
specs=[
 ('github/LICENSE-CODE',1,15,'full_text_read','代码MIT，保留版权与许可；不把代码许可代替模型或论文许可。'),
 ('github/LICENSE-MODEL',1,43,'full_text_read','2025-01-15自定义模型许可，含再分发/修改标记/Notice与用途条款；不会统称权重MIT。仅记录文件条款，不作法律适用结论。'),
 ('hf-text/config.json',1,126,'full_text_read','80层70线性10softmax、64头128维/8KV头、32选2；RoPE10M/rotary64；max_position10240000不等于能力验证，router_aux.001与论文训练.01不同口径。'),
 ('hf-vl/config.json',1,261,'full_text_read','Text结构同7:1，嵌套max_position8192；视觉24层/1024维/14patch/336；28网格最多18切块，不含2016方形，不能用声明尺寸推完整管线行为。'),
 ('hf-text/tokenizer_config.json',1,10,'full_text_read','模板要求content列表、按role/function/tools序列化，有generation标签；model_max_length40960000仅字段。未运行模板或真实分词。'),
 ('hf-vl/chat_template.json',1,3,'full_text_read','system/user/assistant循环插image占位，末尾追加assistant；标记不等于图像特征实际进入模型。未运行Jinja。'),
 ('hf-vl/preprocessor_config.json',1,137,'full_text_read','anyres、均值/标准差、336尺寸及14patch，候选网格与VL配置一致；尚未以图像实际执行处理器。'),
 ('hf-text/modeling_minimax_text_01.py',1,356,'partial_text_read','读import/环境标志、activation、辅助路由、unpad、GLU、Lightning类和RMSNorm。推理先块内/块间后更新KV，缓存分支逐词，FP32状态后归一化/门控；forward仅非training且非do_eval分支返回。顶层eval环境字符串未执行。其余357—1701未读，不能称完整模型审查。'),
 ('github/evaluation/MR-NIAH/score.py',1,85,'full_text_read','20硬编码标签分3—6组件，子串/道歉早退，process_log返回空response。仅三个已读函数AST隔离执行25次score和1次process，不运行CLI或模型；单样例合同问题不能推翻原论文成绩。'),
 ('github/evaluation/MR-NIAH/README.md',1,93,'full_text_read','历史中指定发生次序和位置25/50/75、长度2K到1M；README三组件与发布score不完全一致，CLI调用说明仍需响应字段适配；没有读取完整数据集。')]
rows=[]
for path,start,end,status,note in specs:
 p=C/path;lines=p.read_text(encoding='utf-8').splitlines();assert end<=len(lines)
 if status=='full_text_read':assert start==1 and end==len(lines),(path,end,len(lines))
 source=next(x for x in m['sources'] if x['path']==p.relative_to(R).as_posix())
 rows.append({'source':'MiniMax-01 fixed release','url':source['url'],'path':source['path'],'sha256':source['sha256'],'status':status,
  'read_lines':[start,end],'total_lines':len(lines),'knowledge_and_caveats':note,'new_Datawhale_full_read_credit':False})
for name in ['LICENSE-CODE','LICENSE-MODEL']:
 canonical=(C/'github'/name).read_text(encoding='utf-8').strip()
 for kind in ['hf-text','hf-vl']:
  p=C/kind/name;assert p.read_text(encoding='utf-8').strip()==canonical
  source=next(x for x in m['sources'] if x['path']==p.relative_to(R).as_posix())
  rows.append({'source':'MiniMax-01 fixed release','url':source['url'],'path':source['path'],'sha256':source['sha256'],'status':'duplicate_text_mapped',
   'canonical':(C/'github'/name).relative_to(R).as_posix(),'mapping':'UTF-8 decode, universal newlines and trim outside whitespace are identical; raw SHA retained.','new_full_read_credit':False})
p=R/'research/reading/minimax01-primary-files-v1.jsonl';assert not p.exists()
p.write_bytes((''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rows)).encode())
hits=json.loads((D/'existing-reading-hits.json').read_bytes());assert len(hits)==47
for i,x in enumerate(hits):
 if i==1:group='math_minimax_not_model_family'
 elif i in [0,12,13]:group='provider_or_cross_family_context'
 elif i in [8,9,10,11]:group='related_scaling_or_inference_chapter'
 else:group='direct_MiniMax_tutorial_code_config_or_image'
 x['classification']=group;x['classification_pending_human_review']=False
 x['review_scope_this_batch']='Existing repository/commit/path/status and relevant prior notes mapped; not a fresh source reread or fresh image view.'
 x['upstream_source_reread_this_batch']=False
 report_path=R/x['record_file'];line=report_path.read_bytes().splitlines()[x['line']-1];assert hashlib.sha256(line).hexdigest()==x['raw_row_sha256']
reconcile={'matched_records':47,'counts':dict(Counter(x['classification'] for x in hits)),'existing_status_counts':dict(Counter(x['existing']['status'] for x in hits)),
 'new_full_read_credit':0,'scope':'13 actual-reading JSONL files identified by local keyword search; inventories/summary duplicates excluded; not a corpus-wide completeness claim.',
 'records':hits}
(D/'existing-reading-reconciliation.json').write_bytes((json.dumps(reconcile,ensure_ascii=False,indent=2)+'\n').encode())
for source in m['sources']:
 record=next((r for r in rows if r['path']==source['path']),None)
 source['current_read_state']=record['status'] if record else 'acquired_or_metadata_inspected_not_full_read'
 if record:source['reading_record']='reading/minimax01-primary-files-v1.jsonl'
m['read_status']='68_page_text_read_with_48_page_PNGs_and_one_detail;10_release_file_scopes_and4_license_duplicate_mappings;remaining_code_media_unread'
m['paper_reading_record']='reading/minimax01-v1-pages.jsonl'
m['upstream_execution']='three AST-extracted scoring functions only; no full modules, model, tokenizer, processor, GPU or API'
manifest.write_bytes((json.dumps(m,ensure_ascii=False,indent=2)+'\n').encode())
print(json.dumps({'release_read_scopes':len(specs),'duplicate_license_mappings':4,'prior_records':47,'prior_classes':reconcile['counts']}))
