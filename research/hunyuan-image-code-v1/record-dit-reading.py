from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-image-code-v1/dit'
notes={
'sample_t2i.py':'先加载End2End与可选DialogGen，enhanced_prompt替换绘图提示；保存使用下一个PNG整数名。未运行加载或生成。',
'hydit/config.py':'默认77/256、1024/2048，qk_norm true；g/2、FP16、v_prediction/scaled_linear、beta0.00085→0.02、100步。1.1条件参数与1.2不同。全部参数已看，未采用无关平台/插件。',
'hydit/constants.py':'T5配置标识与DDPM/DDIM/DPMMS的v_prediction参数；注意实际推理会由args覆盖factory kwargs，不将常量视为不可变最终配置。',
'hydit/inference.py':'实际BertModel+BertTokenizer、T5EncoderModel wrapper max256；unet强制half，旧/新权重按style键拒错。calc_rope固定base512；torch/fa向下对齐16，seed0随机化；API doc名与实际版本需分开。ControlNet/LoRA/裁图读过但不自动采用或宣称全兼容。',
'hydit/modules/models.py':'T5 MLP2048→8192→1024后沿长度拼接，77+256=333，旧205注释不采用；padding用学习向量替换，不是attention屏蔽。T5原始特征另走pooler。skip沿通道concat/norm/linear，不改空间；40层19推入19弹出。v1.2不带size/style。输出learn_sigma为8通道，采样另切一半。',
'hydit/modules/attn_layers.py':'self/cross均投影后逐head LN，再RoPE；cross只旋转视觉q，文字k不旋转。torch2调用SDPA，cross无文本mask；Flash q/k强制half为不同路径。仅准备执行torch2普通attention，IP-Adapter和Flash读过不等于运行。',
'hydit/modules/posemb_layers.py':'先整数round缩放居中框，再endpoint=False零基linspace；网格实际[2,H,W]且x先，注释W/H不准确。整数舍入使非整比例与论文连续公式不总只差常数，不能声称逐值相同。实/复RoPE共用坐标、相邻实虚维度配对。',
'hydit/modules/text_encoder.py':'默认T5EncoderModel，conditional_generation单独支路；get_tokens_and_mask仅取batch第0项，主pipeline不调用这条而直接tokenizer/model。device初始cpu/旧cuda autocast不用于本批组件试验。',
'hydit/modules/embedders.py':'Conv2d kernel=stride=patch做不重叠块、flatten行主序；去掉固定输入尺寸assert但非整除仍会按卷积截掉边缘。sin/cos时间嵌入与MLP，未把旧版权头丢弃或复制源码进Git。',
'hydit/diffusion/pipeline.py':'encode_prompt两路使用各tokenizer长度，输出last_hidden_state。embed repeat排列[A,A,B,B]而mask.repeat排列[A,B,A,B]，多prompt多图可能错位，待透明驱动实证；单prompt无此错位。CFG拼负/正为一个双批forward，learn_sigma先取均值/预测分支，scheduler按v_prediction解释；vae解码先除scale。旧文档含未入参image/strength不能作已实现功能。'}
rows=[]
for name,note in notes.items():
    p=C/name;n=len(p.read_text(encoding='utf8').splitlines())
    rows.append({'path':p.relative_to(R).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'status':'full_text_read','ranges':[[1,n]],'note':note,'runtime_executed_at_reading_event':False})
p=C/'hydit/diffusion/gaussian_diffusion.py'
rows.append({'path':p.relative_to(R).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'status':'partial_text_read','ranges':[[1,46],[178,306],[433,468],[509,624],[1371,1397]],'note':'采用范围：mean/variance枚举、初始化/q分布、v/eps/x0转换、training_losses与extract插值。v=a*noise−sigma*x0，x0=a*x_t−sigma*v；a²+sigma²=1。学习方差VB中均值detach，MSE另选目标；其他采样器与VB实现未通读，不计整文件。','runtime_executed_at_reading_event':False})
out=R/'research/reading/hunyuan-image-code-files-v1.jsonl'
with out.open('x',encoding='utf8',newline='\n') as f:
    for row in rows:f.write(json.dumps(row,ensure_ascii=False)+'\n')
print({'full_text_files':10,'partial_text_files':1,'runtime_calls_so_far':0,'other_downloaded_sources':'not_read'})
