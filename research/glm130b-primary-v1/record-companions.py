"""Record actual fixed-source reading, including explicit unviewed media."""
from pathlib import Path
import hashlib,json,re
R=Path(__file__).resolve().parents[2];C=R/'.references/glm130b-primary-v1';rev='212215c54f8a9da2deed51455868305235664370'
notes={
'README.md':'202行文字与展开示例均读；明确该仓主要评测，原生FP16/INT8/INT4/卸载条件不同；初次8路分片和60块归档不是本书已取得权重。CoLA展示max/median/mean差异；生成人物/地理样本未作事实核查，参数说明混入长破折号且length-penalty解释疑似复制错误，不能直接作新安装教程。',
'configs/model_glm_130b.sh':'15行完整读：70层/12288宽/32768内宽/96头/150528词表容量/2048，MP8，post-LN、skip-init、FP16。这是推理入口配置，不把MP8当论文训练TP4。',
'configs/model_glm_130b_int4.sh':'16行完整读；与FP16配置的关键差异是MP4和quantization-bit-width4，余结构值相同。未执行脚本，不根据总GPU显存推断加载成功。',
'MODEL_LICENSE':'33行参数许可完整读：明确仅非商业研究及多项限制，与代码Apache2分开。未下载或分发权重；纸面开放/小企业愿景不取代参数许可。',
'LICENSE':'201行Apache2完整文字读，末尾Copyright Aohan Zeng。保留通知、改动说明和商标边界；本批未把上游代码原件提交或再分发。',
'docs/quantization.md':'66行文字与三表全读；默认全精度CPU加载需>260GB，已有量化checkpoint是另一分支。五指标细化不同精度结果，SAT与FT速度分开，4×3090长前缀编码OOM/解码有值不能合并。离群分布的外链图未查看，论文对应概念已另按原图读。',
'docs/low-resource-inference.md':'28行全文读；8×32G=256G小于所述260G权重，BMInf卸载和计算通信重叠有条件。CoLA微批30、每GPU权重限制25GB，生成时IO瓶颈13层×约75ms，实测/理论带宽不能泛化；末尾INT8将来时是旧文状态，不当今日未发布。',
'docs/inference-with-fastertransformer.md':'156行全文读；性能表对象是Megatron与FT，编码/解码分列，2048编码OOM。示例注释MP4却target-tp8/Docker MPSIZE4、GEMM示例inner49152与模型32768不一致，保留文档疑点，未执行安装或转分片。',
'logs/README.md':'5行全文读，只提供重启笔记和TensorBoard外链；没有取得或读取原事件文件，不能把文档文字当原始事件解析。',
'logs/main-log.md':'251行文字全读；5月28多条废除分支，5月29数据/lr暖启、α0.2→1，后续1→0.5→0.1、改min-lr与跳区间。中文标题有控制字节，原件保留；日期2022.05.03和6月22flag/说明区间有不一致，不擅自校正训练历史。',
'logs/main-log-en.md':'251行英文文字全读，与中文建立翻译映射但不是第二次训练证据；额外说明6000步把α0.1暖升1、qqp噪声和48100步位置实现变化。两版共同的截图未查看、TensorBoard未读；不能据纸面配置认定全程固定α。',
'initialize.py':'116行完整读，仅静态；args.do_train=False，默认加载FP16再替换量化模块，量化checkpoint分支先替换再load，之后model.eval并做缓存预备前向。所有这些上游操作均未执行；模型类来自SAT，未因此称读过完整模型/训练代码。',
'quantization/__init__.py':'63行完整读；每层替换QKV、attention dense、两FFN线性模块，未替换嵌入/LN。构造新模块时未显式传旧bias，是需连同SAT父类语义核查的疑点，不据静态片段判论文结果错误。',
'quantization/layers.py':'87行完整读；按最后一维逐行absmax/(2^(b−1)−1)、scale转half、round转int8、4bit再打包，权重与scale冻结。没有明确全零行分母保护；Column/Row名称是并行划分，不改变这里按存储行计算scale的事实。CUDA打包核与SAT父类未读/未跑。',
'quantization/functional.py':'26行完整读；前向先extract_weight_to_half再mm，故不是INT4激活矩阵乘。backward返回项数和packed-shape有待核疑点；本仓推理路径不因此被当成可训练量化实现，未执行任何上游反向。'
}
rows=[]
for name,note in notes.items():
 p=C/'repo'/name;b=p.read_bytes();s=b.decode('utf-8');images=re.findall(r'!\[[^\]]*\]\(([^)]+)\)|<img[^>]*src="([^"]+)"',s)
 row={'repository':'zai-org/GLM-130B','revision':rev,'path':name,'url':f'https://github.com/zai-org/GLM-130B/blob/{rev}/{name}',
      'status':'full_text_read','lines':len(s.splitlines()),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'note':note,
      'linked_images_not_viewed':[a or c for a,c in images],'upstream_executed':False}
 if name.startswith('logs/main-log'):row['translation_group']='same GLM130B training notes, Chinese/English versions; not independent runs'
 rows.append(row)
for name,ranges,note in [
 ('generate.py',[[33,125]],'选读位置/mask辅助函数及sop输入拼接：MASK生成位置常数、gMASK连续，布尔True表示遮住；此固定发布实现与论文B3相容，未据此还原6月29前后全部训练代码。其余生成策略与输出处理未通读。'),
 ('evaluation/model.py',[[130,146]],'只读生成阶段扩展上下文mask和target_position_ids的闭包，确认因果矩阵与布尔遮罩约定。未读该文件其余评测/计分代码，不能据此宣称所有分数已复现。')]:
 p=C/'repo'/name;b=p.read_bytes();rows.append({'repository':'zai-org/GLM-130B','revision':rev,'path':name,'url':f'https://github.com/zai-org/GLM-130B/blob/{rev}/{name}',
 'status':'selected_ranges_read','ranges':ranges,'total_lines':len(b.decode('utf-8').splitlines()),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'note':note,'upstream_executed':False})
for name,url,scope in [
 ('pytorch29/detach.html','https://docs.pytorch.org/docs/2.9/generated/torch.Tensor.detach.html','仅API定义、无梯度与共享存储注意事项；不是PyTorch文档全文'),
 ('pytorch29/adamw.html','https://docs.pytorch.org/docs/2.9/generated/torch.optim.AdamW.html','仅构造签名与AdamW算法公式，动量/二阶矩/偏差修正和解耦衰减；不含全部示例及扩展API')]:
 p=C/name;b=p.read_bytes();rows.append({'source':'PyTorch 2.9 official documentation','url':url,'cache':p.relative_to(R).as_posix(),'status':'selected_API_section_read','sha256':hashlib.sha256(b).hexdigest(),'note':scope})
out=R/'research/reading/glm130b-primary-files-v1.jsonl';assert not out.exists();out.write_bytes(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rows).encode('utf-8'))
images={u for row in rows for u in row.get('linked_images_not_viewed',[])}
summary={'full_repository_text_files':15,'selected_code_files':2,'selected_API_pages':2,'unviewed_unique_linked_images':len(images),'full_repository_read':False,'raw_tensorboard_read':False,'pretrained_weights_downloaded':0}
(R/'research/glm130b-primary-v1/companion-reading-scope.json').write_bytes((json.dumps(summary,indent=2)+'\n').encode('utf-8'));print(json.dumps(summary))
