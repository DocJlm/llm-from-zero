from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;S=R/'.references'/D.name
def rec(p):
 b=p.read_bytes();return {'path':p.relative_to(R).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
maps={x['target']:(p,x) for p in (D/'shared-maps').glob('*.json') for x in [json.loads(p.read_bytes())]}
rows=[{'file':rec(S/'collection.html'),'state':'metadata_fields_read','fields':['nine_model_links','precision_notes'],
 'observation':'官方主集合为3/8/14B各base/instruct/reasoning，Instruct FP8而base/reasoning BF16；额外量化集合未据此通读。'}]
hf=[json.loads(x) for x in (D/'hf-acquired.jsonl').read_text('utf8').splitlines()];seen={}
for x in hf:
 p=R/x['path'];short=p.parent.name;name=p.name
 row={'file':rec(p),'source':x['url'],'revision':x['revision']}
 if name=='metadata.json':
  row.update(state='metadata_fields_read',fields=['sha','siblings[].rfilename'],observation='固定版本和文件清单，未下载权重、tokenizer.json/tokenizer_config或SYSTEM_PROMPT；元数据正文未全读。')
 elif x['sha256'] in seen:
  row.update(state='byte_identical_alias',canonical=seen[x['sha256']],observation='已与相应先读文本逐字节相同；继承其完整或字段范围，不重复计行。')
 elif name=='special_tokens_map.json':
  row.update(state='metadata_fields_read',fields=['top_level_keys','bos_token','eos_token','pad_token','unk_token','additional_special_tokens.length',
   'additional_special_tokens selected content entries: INST/IMG/TOOL_RESULTS/TOOL_CALLS/ARGS/SYSTEM_PROMPT/THINK and closing markers','first_and_last_entry'],
   observation='1000个追加特殊标记，具体查看13个协议相关条目及首尾；数组位置不是token ID证明，7014行未全读。')
 else:
  row.update(lines=x['lines'])
  if x['path'] in maps:
   mp,m=maps[x['path']];row.update(state='full_text_covered_via_shared_ranges_and_read_changes',mapping=rec(mp),canonical=m['canonical'],
    shared_lines=m['shared_lines'],new_lines_read=m['changed_lines'],ranges_read=[y['target_lines'] for y in m['ranges'] if y['kind']=='changed'],
    mapping_reconstruction_verified=True)
  else:row.update(state='full_file_text_read',ranges_read=[[1,x['lines']]])
  if name=='config.json':
   row['observation']='九变体文本head_dim128/Q32/KV8、V131072、全注意力和262144长度；3B/14B残差宽不等于注意力内宽4096。14B theta1e9，另两尺寸1e6。HF外层mistral3包裹ministral3文本和pixtral视觉；Instruct static FP8排除视觉/投影/lm_head，排除列表重复不当两次量化。3B内层tied=true；8/14B Base与Reasoning外层缺tied字段，后续须与默认/原生字段分开。'
  elif name=='params.json':
   row['observation']='原生结构与HF字段对应：3B共享embedding、8/14B不共享；YaRN factor16/apply_scale=false与独立llama4 beta0.1，MLA相关rank均null。视觉patch14、merge2、max1540、adapter无bias，IMG/行结束/图结束ID为10/12/13。'
  elif name=='generation_config.json':row['observation']='九份相同：BOS1/EOS2/pad11/max_length262144；未给采样温度，也不能把总长度当剩余输出预算。'
  elif name=='processor_config.json':row['observation']='九份相同：patch14、spatial_merge2、最长边1540、RGB/归一化/1除255；图像token之外还需要行/图结束标记。Fast类名是保存身份，当前采用实现另固定版本核读。'
  elif name=='chat_template.jinja':
   row['observation']='完整覆盖经规范文本及显式变更映射：连续同角色合并，system/tool不合并，工具定义首次user前发出；恰一图一文会移图在前，调用名+ARGS不序列化调用ID。Instruct默认prompt日期仍是花括号占位；Reasoning模板支持thinking和顶层reasoning_content/reasoning并拒绝双重表示。模板内提示词是研究对象，不是本任务指令。'
  elif name=='README.md':
   if '-Base-' in short:
    row['observation']='卡片与例子全文读：Base不是指令成品，但卡中全家族三张评测表也含Instruct/Reasoning，不能归给当前Base。语言约3.4/8.4/13.5B另加视觉0.4B；BF16和量化显存声明没有本批实测。Base文档写vLLM>=1.12.0，而Instruct/Reasoning写0.12.0，保留差异；8B Base的serve命令误指Instruct，其他加载ID需独立核。'
   elif '-Instruct-' in short:
    row['observation']='正文及代码完整覆盖；日常温度小于0.1/从0.1开始两措辞与示例0.15分开。FP8主权重并非所有模块FP8；反量化不会自动恢复原BF16训练权重。函数调用示例eval不采用，results只含calculator却与全部tool_calls zip可错配；输出max_tokens=262144没有扣输入。3B与8/14B大段共享内容按映射去重，未运行API或图片示例。'
   else:
    row['observation']='正文与示例完整覆盖：卡/配置均称256K，与论文引言reasoning128K冲突保留。3/8B温度0.7，14B一处1而继承推荐/示例仍0.7。THINK解析未检查find=-1；流式例依赖先出现reasoning才收集答案，reasoning和content同chunk时部分elif路径丢后者。8/14B新增数学图片提示说用calculator却未传工具定义，不当作真实工具演示。'
  else:raise AssertionError(p)
 if name!='metadata.json':seen.setdefault(x['sha256'],x['path'])
 rows.append(row)

code=json.loads((D/'code-acquired.json').read_bytes())+json.loads((D/'base-code-acquired.json').read_bytes())
notes={
 'configuration_ministral3.py':'固定默认head_dim128；仅显式None时才用hidden/heads；滑窗默认None。RoPE字典按默认填充，TP/PP计划只是配置，不代表已做分布式验证。',
 'modular_ministral3.py':'继承Mistral而改注意力前向；Q经RoPE后乘1+beta*log(1+floor(position/original_length))，K/V不乘。cache更新发生在K旋转之后；生成文件独立核其展开逻辑。',
 'modeling_ministral3.py':'完整486行：投影内宽可与残差不同，GQA展开仅用于计算；eager需要外部mask。预归一化两残差与SwiGLU、RMSNorm、RoPE/缓存位置和生成logits裁剪明确。生成docstring残留meta-ministral3/Ministral3-2-7b-hf示例身份，不照抄。默认动态decorator不会对yarn重算频率。',
 'configuration_mistral3.py':'复合配置默认文本是mistral而不是ministral3，必须传已固定子配置；vision默认gelu但九卡明确silu。外层tie_word_embeddings默认True，原生8/14B false不能用缺字段直接反推相同。',
 'modeling_mistral3.py':'完整441行：视觉RMSNorm→unfold 2x2→4096到1024学习合并→1024到文本宽→GELU→文本宽；仅最后层特征是本批配置。图像特征按实际尺寸分段并替换IMG位置，行结束不是视觉向量。外层tied映射、实际加载时权重相异处理需基类局部阅读；没有加载权重。',
 'configuration_pixtral.py':'默认patch16/image1024与采用卡patch14/image1540不同。head_dim由1024/16推导64；默认rope_type为axial，旧卡default由通用归一化转换，不能只看一行就报不兼容。',
 'modeling_pixtral.py':'完整465行：无bias patch Conv、24双向视觉层、SiLU门控MLP和RMSNorm；图片各自二维坐标，打包序列用图间block mask，Flash以累计长度边界区别于二维坐标。频率H/W重新组合，不是把二维坐标展平成文本一维位置。',
 'processing_pixtral.py':'完整150行：处理器以patch*merge=28对齐尺寸；每行追加IMG_BREAK、末行改IMG_END，语言占位数h*(w+1)，真实视觉向量数h*w。与只数原patch或把分隔符当图像向量不同。',
 'image_processing_pixtral.py':'完整241行：先按最长边floor缩放再向patch倍数上取整，极细图片可能缩成零维度，应做边界检查；默认do_pad与保存null字段不能简化成某个固定后端行为。批次padding保留image_sizes，实际视觉塔去掉无效patch；本批不执行torchvision resize kernel。',
 'LICENSE':'203行全文读，Apache2.0；保留版权/许可与修改说明。快照不提交，有限检查按固定SHA从快照抽取采用定义，不把上游实现署成本书原创。',
 'modeling_rope_utils.py':'只读dynamic wrapper、YaRN和标准化/校验相关区间。factor16混合频率，mscale/mscale_all_dim都1使cos/sin额外幅度为1；另有Q位置温度。default→axial旧配置转换有明确实现。其余RoPE类型未逐函数读。',
 'configuration_utils.py':'只读基类post_init采用片段和get_text_config；确认子配置创建与RoPE规范化入口，不把大型配置系统整体标已读。',
 'modeling_utils.py':'只读2400–2634初始化尾部与tied映射/实际绑定；get_expanded用当前外层config而非自动看内层，from_pretrained双方权重存在且不同会警告并不绑定。未加载权重，不把此静态路径当整包成功运行。',
}
partial={'modeling_rope_utils.py':[[1,132],[345,485],[752,915],[961,1014]],'configuration_utils.py':[[380,489],[1511,1589]],'modeling_utils.py':[[2400,2634]]}
for x in code:
 p=R/x['path'];name=p.name;rs=partial.get(name,[[1,x['lines']]])
 rows.append({'file':rec(p),'source':x['url'],'revision':x['revision'],'state':'selected_code_ranges_read' if name in partial else 'full_file_text_read',
  'lines':x['lines'],'ranges_read':rs,'read_lines':sum(b-a+1 for a,b in rs),'observation':notes[name]})
with (R/f'research/reading/{D.name}.jsonl').open('x',encoding='utf8',newline='\n') as f:
 for x in rows:f.write(json.dumps(x,ensure_ascii=False)+'\n')
states={k:sum(x['state']==k for x in rows) for k in sorted({x['state'] for x in rows})}
counts={'journal_records':len(rows),'states':states,'HF_mapped_files':len(hf),'HF_mapped_texts':sum(x['kind']!='revision_and_file_inventory' for x in hf),
 'HF_full_text_direct_files':sum(x['state']=='full_file_text_read' and '/hf/' in x['file']['path'] for x in rows),
 'HF_full_text_direct_lines':sum(x['lines'] for x in rows if x['state']=='full_file_text_read' and '/hf/' in x['file']['path']),
 'shared_mapped_files':len(maps),'shared_target_lines':sum(x[1]['target_lines'] for x in maps.values()),
 'shared_reused_lines':sum(x[1]['shared_lines'] for x in maps.values()),'shared_new_lines_read':sum(x[1]['changed_lines'] for x in maps.values()),
 'code_full_files':sum(x['state']=='full_file_text_read' and '/transformers/' in x['file']['path'] for x in rows),
 'code_full_lines':sum(x['lines'] for x in rows if x['state']=='full_file_text_read' and '/transformers/' in x['file']['path']),
 'code_partial_files':len(partial),'code_partial_lines':sum(b-a+1 for rs in partial.values() for a,b in rs),
 'new_paper_full_reading_credit':0,'new_Datawhale_credit':0,'source_files':len([p for p in S.rglob('*') if p.is_file()]),
 'no_reading_credit_from_download_or_mapping_alone':True}
with (D/'reading-counts.json').open('x',encoding='utf8',newline='\n') as f:json.dump(counts,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(counts))
