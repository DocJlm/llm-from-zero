from pathlib import Path
import difflib,hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/minimax01-primary-v1'
N=R/'.references/glm53-pipeline-v1/source/src/transformers';rows=[]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def row(p,url,status,ranges,notes,**extra):
 rows.append({'source_path':p.relative_to(R).as_posix(),'source_sha256':sha(p),'url':url,'status':status,
 'total_lines':len(p.read_text(encoding='utf8').splitlines()),'new_read_ranges':ranges,'knowledge_and_caveats':notes,
 'new_Datawhale_full_read_credit':False,**extra})
tbase='https://huggingface.co/MiniMaxAI/MiniMax-Text-01/blob/a7351bf2bee0e1253919d349f1ad304e6dac13e9/'
vbase='https://huggingface.co/MiniMaxAI/MiniMax-VL-01/blob/308b79934be140a43a0fb80f82b4e20d0ebe3cb8/'
gbase='https://github.com/MiniMax-AI/MiniMax-01/blob/57cf223b177e99636c7711a0f179e9fdc9c38e8a/'
nbase='https://github.com/huggingface/transformers/blob/360d22e2d1183af882ad437bfc74ce3337065f5d/src/transformers/'
row(C/'hf-text/modeling_minimax_text_01.py',tbase+'modeling_minimax_text_01.py','cumulative_full_text_read',[[357,1701]],
 'RoPE只旋转rotary_dim；普通Attention误用hidden_size reshape，默认Decoder实际选Flash。Flash使用tuple KV，attn_mask被额外参数吞掉；top2权重重归一化、推理无容量丢弃。postnorm归一化后的残差；共享专家可选。Model从首softmax读旧长度，逐层斜率随深度衰减；一层时分母0是静态限制，未执行。训练checkpoint传参路径未验证。LM移位CE与路由损失；generation只留末词、未传position_ids；reorder误把线性张量当tuple。分类头末非padding位置与三种损失已读但未执行。',
 prior_read_ranges=[[1,356]],cumulative_read_ranges=[[1,1701]],reread_ranges=[[1,356]])
row(C/'hf-text/configuration_minimax_text_01.py',tbase+'configuration_minimax_text_01.py','full_text_read',[[1,152]],
 '默认小架构不是发布配置；额外head_dim/rotary_dim/attention_type经kwargs传入。num_key_value_heads=None回退查询头。文档示例与复制的sliding描述不是已执行保证；旧版类未实际配置加载。')
row(C/'hf-vl/configuration_minimax_vl_01.py',vbase+'configuration_minimax_vl_01.py','full_text_read',[[1,127]],
 'vision_config字典进入CONFIG_MAPPING，text_config字典进入自定义MiniMaxText01Config；default/full视觉特征策略校验，默认网格与实际发布28网格区分。该类未实例化；不推断实际视觉词元数。')
for name,lines,note in [('docs/transformers_deployment_guide.md',110,'指南说明转换内置支持；旧文仍说-hf权重未上传，与现已可取配置的状态不同。示例字符串content与所取模板content列表不一致需另做模板执行。GPU/Flash安装和示例未运行。'),('inference/minimax-text-01.py',100,'权重默认或int8；int8检查至少8卡，层数须整除world_size。手动层切分device_map不等于tensor parallel；顶层嵌入首卡/norm与lm_head末卡，trust_remote_code及固定eos200020。main未执行，不引用为本机成本。')]:
 row(C/'github'/name,gbase+name,'full_text_read',[[1,lines]],note)
a=(C/'hf-text/modeling_minimax_text_01.py').read_text(encoding='utf8');b=(C/'hf-vl/modeling_minimax_text_01.py').read_text(encoding='utf8')
diff=''.join(difflib.unified_diff(a.splitlines(True),b.splitlines(True),fromfile='Text fixed release',tofile='VL text variant'))
assert 'isinstance(shared_intermediate, (list, tuple))' in diff
(D/'text-vl-difference.patch').write_text(diff,encoding='utf8')
row(C/'hf-vl/modeling_minimax_text_01.py',vbase+'modeling_minimax_text_01.py','duplicate_body_with_read_delta',[[31,49],[969,978]],
 '逐行差异已读：配置导入移动；shared_intermediate列表/元组取首项，其他正文匹配已读Text。不是第二份独立1703行通读信用。',mapped_to=(C/'hf-text/modeling_minimax_text_01.py').relative_to(R).as_posix(),diff_path='research/minimax01-code-v1/text-vl-difference.patch')
for p,other,url,note in [(C/'hf-vl/configuration_minimax_text_01.py',C/'hf-text/configuration_minimax_text_01.py',vbase+'configuration_minimax_text_01.py','VL文本配置与已读Text文件逐字相同。'),(C/'hf-text/main.py',C/'github/inference/minimax-text-01.py',tbase+'main.py','HF示例与已读GitHub推理脚本逐字相同。')]:
 assert p.read_bytes()==other.read_bytes()
 row(p,url,'byte_identical_duplicate_mapped',[],note,mapped_to=other.relative_to(R).as_posix())
for name,note in [('models/minimax/configuration_minimax.py','严格类型配置；default交替层顺序与实际7+1不同；旧字段由配置基类保留，rotary_dim未被本模型RoPE消费；默认num_hidden_layers=32不是发布80。实际发布配置加载与小模型配置均检查。'),('models/minimax/modeling_minimax.py','全889行：状态与KV双容器，继承长度/重排/reset及batch扩展的边界；线性分块与逐词、mask乘qkv、MLP专家打包张量与top2路由；归一化后残差、原生CE与路由损失。训练支持实际1反向。RoPE默认全head_dim，与旧rotary_dim部分旋转不同。分类/标注/QA仅pass到泛型父类，不宣称已读其实现。')]:
 p=N/name;row(p,nbase+name,'full_text_read',[[1,len(p.read_text(encoding='utf8').splitlines())]],note)
acq=json.loads((D/'native-acquisition.json').read_bytes());rev=acq['hf_native_revision'];native=R/'.references/minimax01-code-v1'
row(native/'hf-native-config.json',f'https://huggingface.co/MiniMaxAI/MiniMax-Text-01-hf/blob/{rev}/config.json','full_text_read',[[1,122]],
 'layer_types是70线性10full；因子字段重命名；model_type=minimax、无旧auto_map，保留rotary_dim64/rope_theta10M/max10240000。实际native加载后cos宽128，未加载权重或读取转换器。')
tok=native/'hf-native-tokenizer_config.json';old=C/'hf-text/tokenizer_config.json'
equal=tok.read_bytes()==old.read_bytes()
assert json.loads(tok.read_bytes())==json.loads(old.read_bytes())
row(tok,f'https://huggingface.co/MiniMaxAI/MiniMax-Text-01-hf/blob/{rev}/tokenizer_config.json','duplicate_JSON_value_mapped',[],
 '全10行已看并与旧模板JSON值对照相同；要求content文本列表而非示例裸字符串，函数/tools/generation分支相同。未加载tokenizer或执行Jinja。',mapped_to=old.relative_to(R).as_posix(),byte_identical=equal)
row(N/'cache_utils.py',nbase+'cache_utils.py','partial_text_read',[[90,192],[1452,1540],[1672,1694],[1779,1807],[1915,2007]],
 '读取采用的动态层拼接、lazy槽位补齐、默认长度、batch选择/重复、reorder/reset及DynamicCache初始化。MiniMax未传config而补普通DynamicLayer，导致第0槽位空长度，reorder/reset只遍历layers。不是全部cache_utils通读。')
row(N/'masking_utils.py',nbase+'masking_utils.py','partial_text_read',[[1443,1473]],
 'create_recurrent_attention_mask只在2D有效遮罩/多词段保留尾段；单词生成假定非padding并省略遮罩。4D不会自动给线性层提供padding；不能把去padding等同样本隔离。其他mask构造依赖未全文审计。')
ledger=R/'research/reading/minimax01-code-files-v1.jsonl';assert not ledger.exists()
ledger.write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rows),encoding='utf8')
prior=json.loads((R/'research/glm53-pipeline-v1/source-inventory.json').read_bytes());indexed={x['path']:x for x in prior}
for x in rows:
 if x['source_path'].startswith('.references/glm53-pipeline-v1/source/'):
  assert x['source_sha256']==indexed[x['source_path']]['sha256']
manifest={'date':'2026-10-23','fixed_revisions':{'legacy_text':'a7351bf2bee0e1253919d349f1ad304e6dac13e9','VL':'308b79934be140a43a0fb80f82b4e20d0ebe3cb8','GitHub':'57cf223b177e99636c7711a0f179e9fdc9c38e8a','transformers':'360d22e2d1183af882ad437bfc74ce3337065f5d','native_hf':rev},'reading_ledger':ledger.relative_to(R).as_posix(),'file_records':len(rows),'new_acquisitions':acq,'read_sources':rows,
 'web_discovery':{'url':'https://huggingface.co/docs/transformers/main/en/model_doc/minimax','read_scope':'visible page133-188 architecture/license/native usage excerpt only; not full page or linked models','used_for':'locate separate native -hf route, not current model recommendations'},
 'new_Datawhale_credit':0,'full_paper_reread':False,'sources_not_committed':True}
p=R/'research/manifests/minimax01-code-v1.json';assert not p.exists();p.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps({'file_records':len(rows),'native_sources_hash_verified':4,'duplicate_records':4}))
