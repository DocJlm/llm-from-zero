from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-image-primary-v1'
notes={
'dit-v1':[
'摘要与引言把双语文本编码、数据迭代、caption重写、多轮系统分列；不能把全部能力归入DiT单个网络。',
'提取文字只有图1标题：中国元素示例；样例图像观察另记，不能据标题记录具体图像正确率。',
'提取文字只有图2标题：细粒度提示示例；该图内部提示和视觉细节尚不计入阅读。',
'提取文字只有图3标题：长提示示例；内部图文另按实际视觉检查登记。',
'提取文字只有图4标题：不同分辨率；内部图文未据提取标题标已看。',
'多轮示例及引言后半：超过50人评价、四维度、256tokens长提示；SD3开放类别在此段与后文比较口径不一致，按评测当时身份分开。',
'方法：SDXL VAE、p2视觉patch、self/cross/FFN与深层skip而非上下采样U-Net；v-prediction不等于flow路径速度；中心插值长短轴待核图中公式。',
'图7与公式2：S/2+S/h*(i-h/2)及横轴同一S/h比例；短轴占居中子区间。QK-Norm的“QKV之前LN”措辞需查采用源码，不能与投影后q/k归一默认等同。',
'数据铜银金分层、category-balanced convoy和结构caption；反复用评测驱动数据须另留冻结最终测试。叙述称三阶段但本页只明列Stage1/2，不补造第三步。',
'标签注入与raw-caption+image核纠错；对话MLLM输出新文本提示给DiT，图9是两个模块的工作流。',
'Dp/Dtt/Dpm/Do混合，draw/switch标记、三轮样本约15000、13topic/7edit；固定seed和尽量少改prompt是经验约束，不是主体保持的数学保证。',
'ZeRO/attention/kernel等系统与渐进蒸馏分开；四评价维度、难度分层及额外多轮维度，不能把某低步算法观察推广为普遍定理。',
'专家队伍>50、8一级与>70二级类别、每二级30–50提示、总>3000；单提示先聚合评价员比例，样本与投票不是同一分母。',
'二级内prompt等权、一级内子类等权、一级再加权；示例79%可独立复算；不等于所有prompt或所有投票直接池化。',
'作者主比较为1.5B模型，整体59%居第三；定性比较图未据提取标题做逐图观察。评价协议演进不等于固定测试下的纵向比较。',
'表1按图像恢复精确列序：Hunyuan74.2/74.3/95.4/86.6/59.0；消融另用0.7B、COCO256、30000生成样本，不能作为中文1.5B同配置证据。',
'三组曲线：skip、位置、双编码与按长度拼接；比较训练轨迹而非宣称每一步均最好，不凭截图生成作者训练日志。',
'结论重申完整数据/模型/评价配方；对某一贡献的归因仍需消融，结论不是所有上游脚手架已复现。',
'参考文献1–17已看引用条目，包含DialogGen/SD3等；没有把参考列表当这些论文正文已读。',
'参考文献18–35已看引用条目；扩散v、T5、ZeRO、RoPE等对应来源保持，未新增这些文献阅读信用。',
'参考文献36–41已看引用条目；原始caption+生成caption的CapsFusion属于外部引用，未冒称通读。',
'附录图18标题为训练主体层级；提取不含树内实体，图内阅读单独登记。',
'附录图19标题为风格层级；提取不含树内类别，图内阅读单独登记。',
'附录图20/21为数据管线与convoy；具体箭头和环路另记实际视觉检查。',
'表2七类权重5/20/5/10/20/10/20合90%，剩10%属内部多轮；对外去掉后是否重归一未明说，不能无依据重建59%总体分数。'
],
'image30-v3':[
'2026-06-26v3；A13B基础、文本NTP与图像连续扩散结合、双图像特征；原生理解/生成架构不等于每个发布checkpoint支持所有模式。',
'提取文字只有图1的多比例样例标题；具体prompt和图片质量另按实看范围登记。',
'初始>10B、过滤留<45%、再专用数据补充至近5B；不能用恰好10B起点制造矛盾。MD5与embedding去重不同；多图样本>100M。',
'中英分层caption含长度/风格/实体字段，可组合30–1000words；字段组合增加形式并不自动增加视觉事实。',
'OCR/IP agent与双向核对仍需错误分析；T2T/T2TI/TI2TI训练轨迹及编辑原子操作。本文说明数据形式，不公开完整数据生成配方。',
'图3：同主干、理解接VAE+ViT、生成走VAE和速度输出；64路由专家top8+共享MLP，32潜通道、VAE下采样16。不能只拿13B估全部常驻参数。',
'图4训练Text/Gen/Cond/Text/Gen中早期加噪Gen形成后续不可见洞；推理完成图转Cond。图5文字位置保持对角线，图像重新排二维，不等于每个图像压成一位置。',
'二维RoPE按频率交错x/y并对文字退化到1D；多Gen训练位置需移位。自动分辨率分size与33个ratio标记，不从size词名直接猜最终H/W。',
'四阶段冻结部位不同：I主干，II视觉及aligner，III/IV联合；ViT512固定、VAE256→512→1024。后训练SFT/DPO/MixGRPO/SRPO/ReDA不能写成同一目标。',
'MixGRPO/SRPO/ReDA/MeanFlow/TMP仅概述若干关键改造，未给完整公式超参。20B与24GB是另一个压缩路径，不等于当前80B下载；参数减75%不等于峰值显存减75%。',
'SSAE500prompt/3500固定点/12字段；mean-image与global分母不同。GSB1000prompt、>100评价员、一prompt一次生成；不能从净胜差推出条件胜率或置信区间。',
'图7胜负四项合100；2.64=23.00-20.36，1.17=20.01-18.84。图8每模态先归一再算pI/(pI+pT)，KL方向/零频处理未明，caption0..64与64列需核。',
'v3结尾仍称只发布T2I、I2I将来提供，与2026-01-26官方Instruct发布记录冲突；不能把旧结语当当前可用功能。',
'贡献人员清单已阅，不据角色名单推断未披露训练细节。',
'参考1–17；HunyuanImage2.1引用的是官方GitHub而非独立论文。引用条目不代表其他生成模型报告已通读。',
'参考18–32：A13B、Transfusion、JanusFlow、RoPE/DiT与视频等引用；只记录本报告依赖，不新计外部论文阅读。',
'参考33–45包含MixGRPO2507.21802、SRPO2509.06942、MeanFlow2505.13447与评测来源；如后续采用具体目标需另读原文，不从名词补公式。'
]}
rows=[]
for paper,observations in notes.items():
    assert len(observations)==({'dit-v1':25,'image30-v3':17}[paper])
    for page,note in enumerate(observations,1):
        p=C/'papers'/(paper+'-pages')/f'{page:03d}.txt';data=p.read_bytes()
        rows.append({'path':p.relative_to(R).as_posix(),'sha256':hashlib.sha256(data).hexdigest(),'paper':paper,'pdf_page':page,'status':'extracted_text_read','scope':'All extracted text for this PDF page; visual content is separate, caption-only pages explicitly noted','note':note})
files=[
('dit/README.md','1–974，全文件文字/命令；图片和视频不随链接算已看。','论文1.0与当前默认1.2分开；1.1旧命令带style/size/beta-end；DialogGen4bit、DiT普通与lite6GB是不同测量范围；CLI100/diffusers25/lite50并非同配置速度；captioner与DialogGen分工明确。'),
('image21/README.md','1–309，全文件文字/命令含HTML注释；图片另记。','双编码+refiner、24GB需FP8和CPUoffload；压缩32×32与meanflow藏在HTML注释不能当可见发布结论；16:9示例2560×1536实际5:3；SSAE两种分母与GSB净差不混合。'),
('image30/README.md','1–567，全文件文字/命令；GIF/展示图另记。','Base、Instruct、Instruct-Distil三个80B身份；前者外部DeepSeek PE、后两者原生think_recaption；50与8步；3×80/8×80为作者推荐；多轮checkbox仍未完成，不把训练设计等同对话接口。'),
('dit/mllm/README.md','1–106，全文件文字/命令；示例图片未随文字计入。','Captioner三模式caption_zh/insert_content/caption_en；标签需视觉纠错，DialogGen是另一路提示与多轮模块，22GB/32GB并非DiT骨干单独占用。'),
('image21/ckpts/checkpoints-download.md','1–81，全文件文字/命令。','最新HunyuanMLLM明确未发布，社区推荐Qwen2.5-VL-7B替代；ByT5是google小模型加Glyph-SDXL-v2权重，不能称两个下载依赖等于论文内部系统完全同一。'),
('image30/Hunyuan-Image3.md','1–95，全文件文字/示例prompt；八张示例图未随正文计入。','预训练checkpoint不自动改写，Instruct可推理改写；旧PE依赖另一个模型，手写长prompt额外细节应保持原始约束，示例好看不构成无挑选评测。')
]
for name,scope,note in files:
    p=C/name;rows.append({'path':p.relative_to(R).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'status':'full_text_read','scope':scope,'note':note})
out=R/'research/reading/hunyuan-image-primary-files-v1.jsonl';assert not out.exists()
with out.open('x',encoding='utf8',newline='\n') as f:
    for row in rows:f.write(json.dumps(row,ensure_ascii=False)+'\n')
print({'PDF_text_pages':42,'full_text_files':6,'records':len(rows),'new_Datawhale_credit':0})
