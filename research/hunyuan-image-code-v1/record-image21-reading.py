from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-image-code-v1/image21'
notes={
'hyimage/diffusion/pipelines/hunyuanimage_pipeline.py':'基础图先VAE解码、归一化转8-bit PIL再送refiner。初始latent硬编码64通道；base p[1,1]。CFG双批与蒸馏guidance embedding分开，MeanFlow传下个时刻r/末0，sigma shift后Euler负步。execution_device固定cuda，device=cpu是存放/卸载而非完整CPU支持。glyph按ASCII双/中文单/中文双分类收集非原句顺序；非空无引号negative会覆盖ocr_mask。call默认shift5可能盖distil配置4；None seed令generator None而prepare读device。MIX/APG切换阈值和0时重置需单独状态。',
'hyimage/diffusion/pipelines/hunyuanimage_refiner_pipeline.py':'接收PIL再用refiner VAE posterior.sample；首时间片复制后两帧并入通道，32变64，条件加0.25噪声，与64噪声沿通道成128输入，输出64。解码逆重排并丢首帧回32通道。默认4步；config shift1/call默认4且日志打印self.shift需区分。配置use_meanflow true但此调用传r=None，不能称与base同区间条件路径。真实编码/采样均未运行。',
'hyimage/diffusion/cfg_utils.py':'基础CFG与条件起点变体分开；APG负动量running_average、范数阈值、投影平行/正交分量，step0重置buffer。未把少步、APG、质量或加速结果混为一谈，尚不从此代码补其原论文。',
'hyimage/models/hunyuan/configs/hunyuanimage_config.py':'base/distil实际20双流+40单流，宽3584/28头，patch[1,1]，64输入输出；refiner宽3328/26头、patch[1,1,1]、128入64出，RoPE轴16/56/56。distil guidance和MeanFlow均true，base均未开。',
'hyimage/models/hunyuan/modules/hunyuanimage_dit.py':'Token Refiner两层；ByT5 1472→2048→2048→主宽，经有效glyph、有效text、无效glyph、无效text重排。图像在前文字在后，20双流后40单流，最终只取图像段。MeanFlow有r才平均t/r嵌入，use_meanflow true不自动制造r；2D与3D unpatchify通道/patch次序有明确源码。',
'hyimage/models/hunyuan/modules/models.py':'双流独立调制/norm/projection，合并qkv做非因果Flash注意力；文字mask左pad图像True。单流同序列attention与MLP并行，最终linear2合并。当前attention函数只断言flash，不能用本地torch2能跑DiT就宣称2.1整块CPU兼容。',
'hyimage/models/hunyuan/modules/posemb_layers.py':'nd网格按输入轴ij顺序、endpoint=False等效linspace；base二维与refiner三维的维度预算分别配置。实/复旋转使用相邻实虚对；theta默认10000但主干传256，不能从工具函数默认推模型实际theta。',
'hyimage/models/hunyuan/modules/token_refiner.py':'时间嵌入加按mask平均的上下文，输入投影后两层自注意力/MLP门控；门控初始0。IndividualTokenRefiner把首token设True防空attention，但上下文平均已先做，不能据此承诺任意全零mask安全；真实模板一般含有效token。',
'hyimage/models/text_encoder/__init__.py':'社区llm用AutoModelForVision2Seq，只取文本输入hidden state；模板V2 crop34，先max_length加前缀再裁hidden和mask，层跳过来自具体配置。unused decoder/旧Gemma分支不推成公开能力。引用模板来源而不执行trust_remote_code。',
'hyimage/models/text_encoder/byT5/__init__.py':'加载T5ForConditionalGeneration后只取encoder，增加字体/颜色special token再load Glyph权重。ByT5Mapper LN+3Linear/2GELU，末残差需最终维度也兼容。只有小mapper将可在CPU执行，不跑真实ByT5。',
'hyimage/models/vae/__init__.py':'分别创建HunyuanVAE2D/AutoencoderKLConv3D，从ckpt/pt中筛vae.前缀，冻结eval；无下载或权重加载执行。此文件不提供解码卷积内部复现证据。'}
p=R/'research/reading/hunyuan-image-code-files-v1.jsonl';old=[json.loads(x) for x in p.read_bytes().splitlines()]
assert len(old)==11
with p.open('ab') as f:
    for name,note in notes.items():
        file=C/name;data=file.read_bytes();row={'path':file.relative_to(R).as_posix(),'sha256':hashlib.sha256(data).hexdigest(),'status':'full_text_read','ranges':[[1,len(data.decode('utf8').splitlines())]],'note':note,'runtime_executed_at_reading_event':False}
        f.write((json.dumps(row,ensure_ascii=False)+'\n').encode('utf8'))
print({'total_full':21,'total_partial':1,'image21_full_added':11,'Image3_source':'not_read'})
