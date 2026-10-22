from runtime import R,D,C
from pathlib import Path
import hashlib,json,importlib.metadata
rows=[];base='https://huggingface.co/MiniMaxAI/MiniMax-VL-01/blob/308b79934be140a43a0fb80f82b4e20d0ebe3cb8/'
def add(p,status,ranges,notes,url=None,**kw):
 rows.append({'source_path':p.relative_to(R).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'total_lines':len(p.read_text(encoding='utf8').splitlines()),'status':status,'read_ranges':ranges,'knowledge_and_caveats':notes,'url':url or base+p.name,'new_Datawhale_credit':False,**kw})
add(C/'image_processor.py','full_text_read',[[1,616]],'网格按有效/浪费像素排名，局部等比补边后按行切图，首项全图直接resize。anyres默认返回flatten图块列表及原始HW；vLLM路径做batch padding，未执行vLLM分支。CustomBatchFeature按图块转换/to保留token整数。部分其他模式/resize helper与pad入口只读未执行，不把docstring支持numpy视为全部实证。')
add(C/'processing_minimax_vl_01.py','full_text_read',[[1,355]],'LEGACY_PROCESSING默认1，实际预展开图片标记，注释说不提前替换与行为相反。get_num_token含缩略图576及每行newline，整数对称unpad；逐样本标记按全局图片顺序消费。图片only输入text[0]报错，多标记越界，多图片未必拒绝。audio/videos形参不等于实现音视频处理。')
add(C/'modeling_minimax_vl_01.py','full_text_read',[[1,985]],'Vision取最后层[-1]，逐图块chunk、去CLS、两层投影、拆原图、重拼/去边/加换行/接缩略图。单标记merge更新mask/position/ignore标签；预展开masked_scatter可能忽略剩余source特征。full策略含CLS与576校验冲突。generation len(None)及首线性缓存当KV索引的风险保留具体范围；后者静态读未另执行。loss移位、输入嵌入路由、旧注释全读，不把注释当运行。')
add(C/'modeling_clip.py','partial_adopted_path_read',[[1,363],[399,462],[737,877],[980,1081],[1245,1424]],'采用850/1922行：文件头Apache2；Config/输出类/14stride卷积/CLS绝对位置、RoPE辅助、Flash变长调用、MLP/Encoder层、Encoder与VisionTransformer/Model。发布默认learned_absolute；逐图块577并用cu_seq_len隔离，最后hidden_states转成1×总长度×维；此前层状态方向不同，不能任意换feature_layer。其余文本/分类/注释代码未通读。实际仅六nn.Module类，CPU参考替代Flash；CLIPVisionModel预训练封装未实例化。',lines_actually_read=850)
g=R/'.references/minimax01-primary-v1/github/inference/minimax-vl-01.py'
add(g,'full_text_read',[[1,124]],'推理示例加载权重索引安排视觉模块首卡、语言层分片；量化排除视觉/投影/newline；processor.tokenizer生成模板，读取PIL图并转GPU/bfloat16，再generate。不执行权重加载、量化、设备映射或GPU，输出示例不是本轮模型回答。',url='https://github.com/MiniMax-AI/MiniMax-01/blob/57cf223b177e99636c7711a0f179e9fdc9c38e8a/inference/minimax-vl-01.py')
assert (C/'main.py').read_bytes()==g.read_bytes()
add(C/'main.py','byte_identical_duplicate_mapped',[],'与已读GitHub推理VL脚本逐字相同，无第二份独立通读信用。',mapped_to=g.relative_to(R).as_posix())
add(C/'tokenizer_config.json','full_text_read',[[1,10]],'图像/文本内容列表按role展开，含function/tools条件分支；生成提示可控。真实运行一次tokenizer模板与三次分词器加载；长度字段不保证模型能力。')
add(C/'chat_template.json','reread_previous_full_JSON',[[1,3]],'此前已读的简版模板：不含function/tools分支，末尾无条件追加assistant。与tokenizer_config中模板不是同一字符串；本轮实际执行的是tokenizer的模板，未执行该简版。',new_independent_full_read_credit=False)
add(C/'config.json','selected_JSON_reinspection',[],'复核28网格/视觉1024维24层16头/336和14/末层default/image id200025；文本配置范围不重新计读。',json_fields=['image_grid_pinpoints','image_token_index','vision_config','vision_feature_layer','vision_feature_select_strategy'],new_independent_full_read_credit=False)
add(C/'preprocessor_config.json','selected_JSON_reinspection',[],'复核anyres、size336、patch14、三通道mean/std和网格与模型一致；此前已全读，当前不重复信用。',json_fields=['process_image_mode','size','patch_size','image_mean','image_std','image_grid_pinpoints'],new_independent_full_read_credit=False)
T=R/'.references/minimax01-vision-v1/tokenizer'
add(T/'added_tokens.json','full_text_read',[[1,len((T/'added_tokens.json').read_text().splitlines())]],'26种附加项的旧式字符串与tokenizer.json人可读标记有差异；完整发布载荷下快慢分词器5个样例一致，不能只看本文件断言实际映射。')
add(T/'tokenizer.json','selected_JSON_entries_read_and_runtime_loaded',[],'仅实际查看26个added_tokens条目的id/content/边界与special属性，并运行载荷；未全文阅读BPE词表/merge/body。',json_fields=['added_tokens'],full_text_read=False)
add(T/'vocab.json','selected_JSON_key_lookup_and_runtime_loaded',[],'200000基础项；查询image/bos/eos/pad及旧式7个键，均不在基础词表而由附加token载荷提供。未全文阅读词表。',json_fields=['<image>','<image>[','<beginning_of_sentence>','<end_of_sentence>','<end_of_document>',']!p~[','[e~['],full_text_read=False)
lib=R/'.venv-dense/Lib/site-packages/transformers'
add(lib/'image_processing_utils.py','partial_dependency_read',[[262,297]],'实际4.57.3 select_best_resolution按(H,W)解释，作为模型pack辅助；自定义processor按(W,H)，通过成对尺寸与独立矩阵核对。',url='https://github.com/huggingface/transformers/blob/v4.57.3/src/transformers/image_processing_utils.py')
add(lib/'processing_utils.py','partial_dependency_read',[[499,535],[599,618]],'ProcessorMixin构造绑定、Auto类映射为基类并检查类型；完整真实自定义ImageProcessor与GPT2TokenizerFast构造成功，没有跳过构造校验。其余处理器框架未全文读。',url='https://github.com/huggingface/transformers/blob/v4.57.3/src/transformers/processing_utils.py')
ledger=R/'research/reading/minimax01-vision-files-v1.jsonl';assert not ledger.exists()
ledger.write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rows),encoding='utf8')
manifest={'date':'2026-10-23','fixed_VL_revision':'308b79934be140a43a0fb80f82b4e20d0ebe3cb8','github_revision':'57cf223b177e99636c7711a0f179e9fdc9c38e8a','file_records':len(rows),'reading_ledger':ledger.relative_to(R).as_posix(),'sources':rows,'payload_acquisition':json.loads((D/'tokenizer-acquisition.json').read_bytes()),'runtime_versions':{x:importlib.metadata.version(x) for x in ['torch','torchvision','transformers','Pillow','tokenizers','numpy']},'new_dependencies':0,'new_Datawhale_credit':0,'new_paper_read_credit':0,'full_upstream_snapshots_not_committed':True}
p=R/'research/manifests/minimax01-vision-v1.json';assert not p.exists();p.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps({'file_records':len(rows),'adopted_CLIP_lines':850,'new_dependencies':0}))
