from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-ocr-code-v1';T='transformers/src/transformers/models/hunyuan_vl/'
rows=[
('ocr/train/data_processor.py',[[1,468]],'full_text_read','单样本加载像素并两次processor构造完整/提示标签；packed位置由原生model方法重算。嵌套features仅取第一包，超长首项截断但保留完整像素/网格，后续装不下直接break。错误样本递归随机替换，不能把加载成功数等同完整数据覆盖。'),
('ocr/train/data_utils.py',[[1,20]],'full_text_read','按image键优先级取首个非空路径；列表不是多图处理，非字符串真值会被str转换。'),
('ocr/train/train_hunyuan.py',[[1,240]],'full_text_read','实际从transformers导入原生模型，不导入同目录modeling文件；set_model仍访问vit/perceive及print_trainable_parameters，和本次固定原生类命名不一致，完整兼容未证。eval_dataset没有传is_packed/model_config。CLI max/min像素在此没有传入AutoProcessor。'),
('ocr/train/argument.py',[[1,70]],'full_text_read','sample_block_num默认16而shell可能改8；siglip_path与分组lr只是参数定义，入口并未当然使用。from_scratch构建模型并不在此加载SigLIP权重。'),
('ocr/train/modeling_hunyuan_vl.py',[[1,95]],'partial_text_read','仅读头部/导入/初始norm与MLP，确认旧生成文件的相对导入形态；当前SFT入口不引用它，不扩成全文通读。'),
('ocr/train/dflash_draft.py',[[1,155]],'partial_text_read','开头明确从目标末K层拷贝，与指南随机初始化表述冲突；已读Q/KV来自target context和noise、QK norm在RoPE前等首段，108–155截断后单独补读。后续核心尚待。'),
('ocr/train/configs/config.json',[[1,44]],'full_text_read','五层block16/target layers1,8,15,22、head128/vocab120818，与HF草稿配置对齐但文本文件布局不同；未加载权重。'),
('ocr/tools/pack_utils.py',[[1,40]],'full_text_read','按1024样本子批调用外部binpacking，保留image/question/answer/token数；源码本身不证明全局FFD最优或视觉计数正确。'),
(T+'configuration_hunyuan_vl.py',[[1,298]],'full_text_read','flat/nested与旧字段/xdrope映射；mrope分段half-head求和，顺序position/width/height/image_index。vision.max_image_size用于learned grid，不可直接当运行输入最大边。'),
(T+'image_processing_pil_hunyuan_vl.py',[[1,297]],'full_text_read','构造时legacy max_pixels覆盖size.longest_edge；factor32、面积范围/纵横比≤200，resize强制BICUBIC。patchify按行列顺序展开而非Qwen的merge聚块。get_number helper只认legacy像素override，size override需额外核边界。'),
(T+'image_processing_hunyuan_vl.py',[[1,300]],'full_text_read','torch分支相同size优先级/行主序，按相同形状组批后恢复次序；与PIL像素插值实现未声称逐bit相等。'),
(T+'processing_hunyuan_vl.py',[[1,170]],'full_text_read','每图占位数h*(w+1)+2，另有chat外部image wrappers；要求图数与placeholder一致。估算token不是仅h*w，cat_extra_token开关需与始终加begin/end的model一致。'),
(T+'modeling_hunyuan_vl.py',[[1,1314]],'full_text_read','完整生成模型读完。learned patch position从2048格插值；merger为2×2 stride卷积→GELU→1×1卷积→线性，两端RMS，插row token与begin/end，image_sep参数未在forward使用。原生get_rope_index图序号在batch外初始化；pack逐样本与batch原生调用位置可能不同。文本QK在RoPE后RMS；固定alpha动态标签实际静态频率；视觉attention按图chunk隔离。')]
out=[]
for name,ranges,status,note in rows:
    p=C/name;count=len(p.read_text(encoding='utf8').splitlines());assert all(1<=a<=b<=count for a,b in ranges)
    out.append({'path':p.relative_to(R).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'line_count':count,'read_ranges':ranges,'status':status,'observation':note,'scope':'Source inspection; no full framework/model weights or training run','paper_credit':0,'Datawhale_credit':0})
# The previously acquired HF config is read now, not silently inherited as read from acquisition.
p=R/'.references/hunyuan-vision-ocr-primary-v1/hf/dflash/config.json';out.append({'path':p.relative_to(R).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'status':'full_json_text_read','observation':'五层Qwen3式草稿、mask120817、目标层1/8/15/22；EOS120007与主模型120020不同，须看接受/停止路径，不猜统一EOS。','paper_credit':0,'Datawhale_credit':0})
with (R/'research/reading/hunyuan-ocr-code-files-v1.jsonl').open('x',encoding='utf8') as f:
    for row in out:f.write(json.dumps(row,ensure_ascii=False)+'\n')
print({'records':len(out),'full':sum(x['status'].startswith('full_') for x in out),'partial':sum(x['status'].startswith('partial_') for x in out)})
