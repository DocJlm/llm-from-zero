from pathlib import Path
import hashlib,json,collections,difflib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/glm53-primary-v1'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,j):assert not p.exists(),p;p.write_bytes((json.dumps(j,ensure_ascii=False,indent=2)+'\n').encode())
m=json.loads((R/'research/manifests/glm53-primary-v1.json').read_bytes());records=[];seen={};facts=[]
def record(p,status,scope,notes,lines=None,anchor=None):
 records.append({'path':p.relative_to(R).as_posix(),'sha256':sha(p),'bytes':p.stat().st_size,'lines':len(p.read_bytes().splitlines()),'read_date':'2026-10-22','status':status,'read_scope':scope,'actual_line_ranges':lines,'notes':notes,'duplicate_or_diff_anchor':anchor})
for name in ['GLM-5.3','GLM-5.3-Flash','GLM-5.3-BF16','GLM-5.3-Flash-BF16']:
 base=C/'hf'/name;meta=json.loads((base/'metadata.json').read_bytes());cfg=json.loads((base/'config.json').read_bytes());t=cfg.get('text_config',cfg)
 params=meta.get('safetensors',{}).get('parameters',{});types={'BF16':2,'F8_E4M3':1,'F32':4}
 row={'name':name,'revision':meta['sha'],'public':not meta['private'],'gated':meta['gated'],'declared_shards':sum(x['rfilename'].endswith('.safetensors') for x in meta['siblings']),
 'declared_tensor_counts_by_dtype':params,'declared_tensor_total':meta.get('safetensors',{}).get('total'),'payload_bytes_from_dtype_counts':sum(n*types[k] for k,n in params.items()),
 'hidden_layers':t['num_hidden_layers'],'attention_schedule':dict(collections.Counter(t.get('layer_types',[]))),'indexer_schedule':dict(collections.Counter(t['indexer_types'])),
 'quantization_summary':{k:v for k,v in cfg.get('quantization_config',{}).items() if k!='modules_to_not_convert'},'quantization_exclusion_count':len(cfg.get('quantization_config',{}).get('modules_to_not_convert',[])),
 'metadata_is_not_tensor_validation':True}
 row['payload_GiB_from_declared_dtypes']=row['payload_bytes_from_dtype_counts']/2**30;facts.append(row)
 record(base/'metadata.json','selected_metadata_fields_read','revision/public/gated, file names, safetensors declared dtype counts and license fields','权重元数据和理论字节下界；未下载分片或验证张量，不据此断言运行显存。')
 for p in sorted(base.iterdir()):
  if p.name=='metadata.json':continue
  digest=sha(p)
  if digest in seen:
   record(p,'byte_identical_previously_read','SHA逐字节去重','与锚点完全相同，不重复授全文阅读信用。',anchor=seen[digest]);continue
  seen[digest]=p.relative_to(R).as_posix()
  if p.name=='config.json':
   if name.endswith('-BF16'):
    other=C/'hf'/name.removesuffix('-BF16')/'config.json';a=json.loads(other.read_bytes());a.pop('quantization_config',None);assert a==cfg
    record(p,'structural_diff_read','全部结构字段与对应量化版本去掉quantization_config后相等','BF16转换不等于另一底座；不能由dtype字段认为FP8模型全张量都是BF16。',anchor=other.relative_to(R).as_posix())
   else:
    record(p,'selected_fields_and_machine_inventory_read','除modules_to_not_convert逐条字符串外全部JSON结构字段；排除列表只程序计数','5.3为78层21full/57shared；Flash45层34线性/11稀疏，池4、MHC4流，视觉24层；巨大排除列表不授逐条阅读信用。')
  elif p.name=='README.md' and name.endswith('-BF16'):
   other=C/'hf'/name.removesuffix('-BF16')/'README.md'
   diff=''.join(difflib.unified_diff(other.read_text(encoding='utf-8').splitlines(True),p.read_text(encoding='utf-8').splitlines(True)))
   (D/(name+'-readme.diff.txt')).write_bytes(diff.encode())
   record(p,'full_diff_read','与同系列主卡的完整diff','仅标题追加BF16；Flash另一个空行；无新增方法或评测说明。',anchor=other.relative_to(R).as_posix())
  elif p.name=='chat_template.jinja' and name=='GLM-5.3':
   other=C/'hf/GLM-5.3-Flash/chat_template.jinja'
   record(p,'full_diff_read','相对Flash完整模板的完整diff','普通版把媒体转为不可处理提醒；Flash发媒体标记。另工具名拼接操作符差异。',anchor=other.relative_to(R).as_posix())
  else:
   notes={
    'README.md':'正文/表/脚注全文；框架链接不是已部署证据。Flash ALE脚注空白而博客有文；二月GLM5引用不能替代Flash新架构报告。外链图不因README文本读取而计读图。',
    'LICENSE':'5.3独立许可含大型MaaS业务收入门槛和安全审查条款；Flash为MIT。保留两者差异，不一概称MIT。',
    'generation_config.json':'温度1/top_p0.95和三个eos ID相同；Transformers版本字符串与主config可能不同，不能当依赖锁。',
    'tokenizer_config.json':'四发布物同字节，左填充、1M长度与额外媒体special tokens；标记存在不证明对应编码器存在。',
    'processor_config.json':'图像16—8000 token，视频16—240000、fps2；patch14/merge2/temporal2。评测1fps是另一入口设置。',
    'chat_template.jinja':'257行全文；无效effort落max；默认保留旧thinking；工具结果按id可排序但部分结果仍被接受，不能代替完整性验证；媒体标记≠媒体解码。'
   }
   record(p,'full_text_read','全文（外链媒体独立登记）',notes[p.name],[[1,len(p.read_bytes().splitlines())]])
for name in ['glm-5.3','glm-5.3-flash']:
 p=C/'blogs'/(name+'.rendered.txt')
 record(p,'full_visible_text_read','浏览器完整正文、HTML表与脚注；图像另记','5.3同底座后训练与环境验证；Flash混合新底座。图表基线/指标/采样预算需分别对齐；发布时价格和开放计划不当当前事实。',[[1,len(p.read_bytes().splitlines())]])
specs={
 'commit.json':('selected_metadata_fields_read',None,'固定SHA为360d22e2，不把commit响应全文当技术阅读。'),
 'directory.json':('selected_metadata_fields_read',None,'仅模型目录文件名/路径清单，modular与PIL文件未取未读。'),
 'glm5_next.md':('full_text_read',[[1,93]],'文档明确此实现不含MTP层；左填充；外链图/其他文档未计读。'),
 'configuration_glm5_next.py':('full_text_read',[[1,315]],'默认池16但checkpoint显式4；将旧linear_attn_config解包；NoPE校验；HF deepseek_sparse_attention与当前indexed_attention名称的衔接需总加载路径核查。'),
 'processing_glm5_next.py':('full_text_read',[[1,193]],'grid/merge²决定占位数；视频时间戳每2帧取，缺fps回退24但抽帧层可能先拒绝；无audio processor路径。'),
 'modeling_glm5_next.py':('selected_code_ranges_read',[[218,331],[463,515],[620,772],[773,1061],[1279,1352],[1426,1513]],'mHC有限Sinkhorn近似约束；KDA状态FP32；索引池逐通道权重、完整池因果可见+尾补、左填充从首有效位置分组。参考代码存packed逐token状态，不等于生产压缩KV布局。已隔离实际执行Indexer类，不是全模型。'),
 'image_processing_glm5_next.py':('selected_code_ranges_read',[[59,144]],'smart_resize按时空token预算对齐28；二分适配而非任意图像固定448。其余像素处理未全文。'),
 'video_processing_glm5_next.py':('selected_code_ranges_read',[[157,236]],'抽帧需要fps元数据；上限2048、去重后奇数补尾；不假设所有视频完整读入。'),
 'LICENSE':('license_header_read',[[1,12]],'Apache2.0标题与许可入口确认；完整203行未重读，不授全文。')
}
for name,(status,lines,notes) in specs.items():record(C/'transformers'/name,status,'精确范围见actual_line_ranges；元数据项仅字段',notes,lines)
old=json.loads((R/'.references/glm-next-primary-v1/hf/GLM-5.2/config.json').read_bytes());new=json.loads((C/'hf/GLM-5.3/config.json').read_bytes())
diffkeys=[k for k in set(old)|set(new) if k!='quantization_config' and old.get(k)!=new.get(k)]
assert diffkeys==['transformers_version']
save(D/'config-arithmetic-v1.json',{'models':facts,'GLM53_vs_GLM52_non_quantization_diff_keys':diffkeys,'weights_downloaded':0,
 'example_index_budget':{'pool_size':4,'raw_budget':2048,'complete_pools':512,'max_tail':3,'max_output_width':2051},
 'model_quality_inference_from_config':False,'backend_name_gap':{'checkpoint':'deepseek_sparse_attention','fixed_forward_mapping':'indexed_attention','full_loader_and_model_not_executed':True}})
ledger=R/'research/reading/glm53-primary-files-v1.jsonl';assert not ledger.exists();ledger.write_bytes((''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in records)).encode())
images=[]
for name,indices in [('glm-5.3',[5,6,7]),('glm-5.3-flash',[5,6,7,8,9,10,11,12])]:
 for i in indices:
  p=C/'blogs'/f'{name}-image-{i}.png';images.append({'path':p.relative_to(R).as_posix(),'sha256':sha(p),'actually_viewed':True,'scope':'rendered image; chart structure/labels or slide layout, not all tiny digits transcribed'})
save(D/'visual-reading.json',{'images':images,'image_count':11,'unread_media':['Eight_Worlds_Planetary_Archive.pdf iframe contents','hospitality report linked media/interactive content','README external figures not identity-mapped'],'logos_not_credited':True})
cache=[{'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(C.rglob('*')) if p.is_file()]
save(D/'cache-inventory.json',cache)
save(D/'reading-summary.json',{'records':len(records),'states':dict(collections.Counter(x['status'] for x in records)),'blogs_visible_texts':2,'blog_images_viewed':11,'new_paper_full_read_credit':0,'Datawhale_new_full_read_credit':0,'cache_objects':len(cache),'source_http_objects':len(m['sources']),'source_http_errors':[x for x in m['sources'] if x.get('status')!=200]})
print(json.dumps({'records':len(records),'states':dict(collections.Counter(x['status'] for x in records)),'cache_objects':len(cache),'payload_GiB':[round(x['payload_GiB_from_declared_dtypes'],2) for x in facts]}))
