from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/minimax-m2-primary-v1'
mf=R/'research/manifests/minimax-m2-primary-v1.json';m=json.loads(mf.read_bytes());metadata=json.loads((D/'release-metadata.json').read_bytes());sources=m['sources']+metadata['new_sources']+json.loads((D/'release-acquisition.json').read_bytes());assert len(sources)==28 and all(x.get('status')==200 for x in sources)
statuses={
'series-v2.pdf':('full_text_selected_visuals_read','35文本页含参考/贡献者、18页PNG实际查看，10图4表10式；reading/paper-reading明确每页观察。'),
'series-v1.pdf':('version_diff_only','71行规范化文本差异已读；除首行版本日期和贡献者外技术文本相同，不新增全文/像素等价信用。'),
'abstract-v2.html':('metadata_only','核版本日期、标题和PDF入口；作者列表不是本次技术阅读范围。'),
'series-v2.html':('acquired_extracted_not_read','仅作为可查HTML备份与媒体索引，采用正文来自PDF；不另记通读。'),
'github-head.json':('metadata_only','固定提交2e575ef、2025-11-13；不是Git历史逐条审阅。'),
'github-tree.json':('inventory_only','16个blob路径完整清单，无训练源码发布的目录入口；不等于全部文件通读。'),
'hf-meta.json':('metadata_only','固定757303d；只清单/版本/文件名，未下载模型权重。'),
'm2-launch.html':('main_text_read_media_pending','main正文48行已读：2025-10-27发布、topk20、限时费用与旧榜单仅历史，9个媒体引用未读。'),
'm21-posttraining.html':('main_text_read_media_pending','main正文115行已读：多语言PR任务、四接口Forge、MIS/PPO轨迹过滤和多scaffold；14个媒体引用未读，不把内部系统当开源实现。'),
'github/README.md':('body_read','正文49-191及徽章/入口已读；13agent任务与AA指标各自口径，星号引用、八次均值、GAIA103/HLE纯文本、topk40和保留历史思考。'),
'github/LICENSE':('full_text_read','实际文件带额外署名条件；HF标modified-mit，不能只看MIT徽章。未把此记录写成法律建议。'),
'github/figures/Bench.png':('visually_viewed','实际打开8组柱图，对照README；不是自行测量或当前榜单。'),
'hf/README.md':('body_mapped_and_differences_read','Git正文对应部分已读；63行差异核许可元数据、SVG品牌、Transformers新增入口与IMPORTANT加粗，校验除此之外#Meet后正文完全相同。品牌SVG不作教学阅读。'),
'hf/config.json':('full_text_read','62层attn_type1、3072宽/48Q8KV128头/256top8、192Ki、3MTP、FP8块128与例外；配置不证明实际执行路径。'),
'hf/generation_config.json':('full_text_read','200019/200020 BOS/EOS与模型config的null不同，温度1/top-p.95/top-k40，保留各配置来源。'),
'hf/modeling_minimax_m2.py':('AST_and_search_index_only','697行只AST类索引和rg关键词；routing bias为buffer命中、无mtp标识为后续核查线索，未阅读全文、未导入执行。')}
rows=[]
for source in sources:
 p=R/source['path'];assert hashlib.sha256(p.read_bytes()).hexdigest()==source['sha256'];short=p.relative_to(C).as_posix();state,note=statuses.get(short,('acquired_not_read','固定快照，部署/模板/实现或翻译待后续采用范围逐项阅读；不因下载计已读。'))
 rows.append({'path':source['path'],'url':source['url'],'sha256':source['sha256'],'state':state,'reading_note':note})
media=json.loads((D/'html-extraction.json').read_bytes());pending=[{'source':x['source'],'media_references':len(x['media']),'state':'not_viewed','items':[{'src':z.get('src'),'alt':z.get('alt')} for z in x['media']]} for x in media if x['source'] in ['m2-launch.html','m21-posttraining.html']]
(D/'source-reading.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n',encoding='utf8');(D/'pending-blog-media.json').write_text(json.dumps(pending,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
m['sources']=sources;m['fixed_revisions']={'github_M2':metadata['github']['sha'],'HF_M2':metadata['huggingface']['sha'],'series_report':'2605.26494v2'};m['reading_record']='reading/minimax-m2-primary-v1.md';m['per_source_states']='minimax-m2-primary-v1/source-reading.json';m['read_status']='35paper_text_pages_and_selected_visuals_read;release_body_config_scopes;code_guides_blog_media_pending';m['new_Datawhale_credit']=0
mf.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps({'sources':len(rows),'blog_media_pending':sum(x['media_references'] for x in pending),'upstream_code_execution':False}))
