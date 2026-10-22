from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/glm53-pipeline-v1'
root=C/'source/src/transformers';old=R/'.references/glm53-primary-v1/transformers'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
previous=json.loads((R/'research/mhc-primary-v1/reading-summary.json').read_bytes())
oldrows=[json.loads(x) for x in (R/'research/reading/glm53-primary-files-v1.jsonl').read_text(encoding='utf-8').splitlines()]
specs=[
 ('models/glm5_next/modeling_glm5_next.py','completed_full_file_cumulatively',
  [[1,208],[332,772],[1064,1278],[1353,2372]],
  '新读专家路由/共享专家、KDA分块解与卷积缓存更新、压缩主KV、视觉空间RoPE/合并/分帧编码、生成与beam扩展；旧Indexer与mHC范围不重复授信用。37完整随机小模型调用含2拒绝，视频beam丢特征已复现。'),
 ('models/glm5_next/image_processing_glm5_next.py','completed_full_file_cumulatively',[[1,322]],
  '图像先按预算缩放并右下补边，patch按空间合并分组，静态图在时间维复制；实际IP与发布处理器都执行。估算辅助函数没有传patch_expand_factor，仅对默认1采用结论。'),
 ('models/glm5_next/video_processing_glm5_next.py','completed_full_file_cumulatively',[[1,425]],
  '帧数补齐temporal_patch_size，时间与空间打包后网格输出；sample_frames逻辑去重再补偶数。实际只跑预解码帧且do_sample_frames=False，未给抽帧或文件解码执行信用。'),
 ('models/glm5_next/configuration_glm5_next.py','reread_previously_full_read',[[1,315]],
  '子类super调用进入通用旧名映射；4次真实配置加载证明deepseek_sparse_attention转indexed_attention，34/11层及池4，关闭旧静态疑点。'),
 ('models/glm5_next/processing_glm5_next.py','reread_previously_full_read',[[1,193]],
  '真实模板/分词器展开图片16位置、视频32位置；视频帧image标记靠视频起止区间分模态，时间戳取配对帧起点。'),
 ('configuration_utils.py','selected_code_ranges_read',[[90,137],[477,521]],
  'legacy映射表和__post_init__末尾实际调用解释配置衔接；没有修改上游或手工把配置名称换成新的再假称原配置通过。'),
 ('cache_utils.py','selected_code_ranges_read',[[315,418],[1034,1248],[1375,1414],[1934,2085]],
  'DynamicIndexedLayer累接索引原状态，LinearAttentionLayer保存定长卷积和递推状态；类型分发表决定实际缓存。截断的1071—1157已单独重读。重排两行实际通过，crop/static/offload未执行。'),
 ('video_utils.py','selected_code_ranges_read',[[77,168]],
  'VideoMetadata时间戳需要fps和frames_indices；实际明确给3帧、2fps，不用默认24fps掩盖缺数据。其余文件解码器未读完或执行。'),
 ('dependency_versions_check.py','full_text_read',[[1,79]],
  '导入检查tokenizers/hub/safetensors等最低版本，现有4.57.3依赖不足；使用独立target目录，不升级既有环境。'),
 ('dependency_versions_table.py','full_text_read',[[1,86]],
  '固定提交要求hub>=1.31、tokenizers>=0.23.1且<0.24、safetensors>=0.8、regex>=2025.10.22；版本表网页与固定包源一致。')
]
rows=[]
for rel,status,ranges,note in specs:
 p=root/rel;lines=p.read_text(encoding='utf-8').splitlines();ranges=[[a,min(b,len(lines))] for a,b in ranges]
 prior=next((r for r in oldrows if Path(r['path']).name==p.name),None)
 priorranges=prior['actual_line_ranges'] if prior else []
 if p.name=='modeling_glm5_next.py':priorranges=priorranges+[[209,217]]
 readset={i for a,b in ranges for i in range(a,b+1)}
 priorread={i for a,b in priorranges for i in range(a,b+1)}
 if status=='completed_full_file_cumulatively':
  assert all(not lines[i-1].strip() for i in range(1,len(lines)+1) if i not in readset|priorread)
 if prior:assert p.read_bytes()==(old/p.name).read_bytes()
 rows.append({'path':p.relative_to(R).as_posix(),'sha256':sha(p),'lines':len(lines),'read_date':'2026-10-23',
  'status':status,'ranges_read_this_batch':ranges,'previously_read_ranges':priorranges,
  'new_line_positions_including_whitespace':len(readset-priorread),'observations':note})
out=R/'research/reading/glm53-pipeline-files-v1.jsonl';assert not out.exists()
out.write_bytes((''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows)).encode())
report={'source_commit':'360d22e2d1183af882ad437bfc74ce3337065f5d','source_archive_files_extracted':3136,
 'new_source_record_count':len(rows),'completed_full_files':['modeling_glm5_next.py','image_processing_glm5_next.py','video_processing_glm5_next.py'],
 'previous_model_ranges_deduplicated':True,'all_3136_files_read':False,'tokenizer_json_full_semantic_read':False,
 'new_paper_full_read_credit':0,'new_Datawhale_full_read_credit':0,'model_name_gap_closed_by_actual_loading':True,
 'library_code_version':'5.21.0.dev0','source_archive_SHA256':'59f8c99456e59f60d9b81b11d2877fc813922e501b9b870eb10524cca824f6d5',
 'tokenizer_SHA256':'19e773648cb4e65de8660ea6365e10acca112d42a854923df93db4a6f333a82d',
 'new_isolated_dependency_distributions':19,'real_model_weights_downloaded':False,'runtime_known_video_beam_failure':True}
(D/'reading-summary.json').write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode())
print(json.dumps(report,ensure_ascii=False))
