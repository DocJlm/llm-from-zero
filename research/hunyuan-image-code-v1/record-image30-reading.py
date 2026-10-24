from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-image-code-v1/image30'
notes={
'hunyuan_image_3/configuration_hunyuan_image_3.py':'314行全读；HF三配置未给patch_size/hidden/impl字段时，当前类默认1/1024/eager，不能把缺失键当None显式配置。base有model_version3.0，另两份继承Instruct默认。构造doc旧7B/vocab32000不代表当前80B配置。cond joint_full来自HF实际字段，CLA/MLA遗留参数未因存在即执行。',
'run_image_gen.py':'232行全读；默认sdpa/eager，from_pretrained显式moe_drop_tokens true但实际MoE走easy；--diff-infer-steps通过kwargs送generate_image，需对照生成分支是否读它。reproduce设置全局随机与算法是独立开关，seed只传图像generator不能自动覆盖规划随机性。DeepSeek外部PE默认关闭未执行，未读取环境凭据。',
'hunyuan_image_3/hunyuan_image_3_pipeline.py':'918行全读；Euler当前实际默认，sigma从1到0、shift与r=下一时刻。首次完整输入与掩码，随后只保留Gen动态query，KV位置原地更新，input_ids None。CFG当前顺序cond/uncond与DiT及2.1相反；蒸馏单批用guidance token。自定义timesteps/sigmas辅助接口需scheduler签名，不能仅据doc支持；高阶solver/Taylor分支读过但不纳入当前运行等价。解码除scale/加shift，再静态帧。',
'hunyuan_image_3/image_processor.py':'702行全读；ResolutionGroup base1024/step64/align16加四额外比例；HxW字符串与W:H冒号需区分。VAE16×patch1得到图像token，ViT来自Siglip2 processor patch16/max1024/spatial_shapes，旧224字段未用于这里。joint_full包括VAE、分隔符、ViT整个联合段；Gen仅图像占位段开放full，元信息仍因果。对齐输入选resize而非crop，输出还可能按原比例二次resize，不把插值当更高原生生成分辨率。',
'hunyuan_image_3/tokenization_hunyuan_image_3.py':'1779行全读含Resolution/Info/Conversation/DecoratorSections。序列meta为boi,size,ratio,t,guidance,r,img...,eoi，掩码/2D仅各自image片段；joint索引包括分隔符。当前比率token0..36，base额外slice写成整数列表而下游按区间使用，需限定驱动确认。batchify wrapper prompt_list=[[]]而kwargs每batch一项，zip疑似只处理首项，不能宣称任意批量已支持。CFG用同长cfg token替换文本，并按cond块后uncond块堆叠；生成mask没有padding/旧Gen训练洞处理。动态imageinfo_num_special_tokens属性依赖未设args，实际生成另计算，不采用该属性估算。'}
p=R/'research/reading/hunyuan-image-code-files-v1.jsonl';old=[json.loads(x) for x in p.read_bytes().splitlines()];assert len(old)==29
with p.open('ab') as f:
    for name,note in notes.items():
        file=C/name;data=file.read_bytes();row={'path':file.relative_to(R).as_posix(),'sha256':hashlib.sha256(data).hexdigest(),'status':'full_text_read','ranges':[[1,len(data.decode('utf8').splitlines())]],'note':note,'runtime_executed_at_reading_event':False}
        f.write((json.dumps(row,ensure_ascii=False)+'\n').encode('utf8'))
print({'full_files':33,'partial_files':1,'unread_cached_files':['image30/hunyuan_image_3/cache_utils.py'],'Datawhale_credit':0})
