from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-video-primary-v1'
notes={
1:'摘要把13B、完整训练系统与人工评价并列；largest和领先是当时作者主张，不能当当前榜单。图1只读题注，尚未看图，更没有播放视频。',
2:'全文概述数据、架构、系统及五个闭源基线。up to5x是所述缩放研究主张；1500+提示与60评价员需回到第6节精确分母。',
3:'VideoCLIP余弦去重及约10K kmeans中心用于重采样；Dover、清晰度、光流、场景切换、OCR各过滤不同问题。GDPR合规只是作者声明，本书不独立认证。',
4:'视频五阶段数据包含256/360/540/720与人工SFT，人工集合约1M；图像两阶段。图4提取有重复字，过滤比例不得凭这段文字重建精确样本数。',
5:'结构化caption七类信息加来源/质量标签，dropout和重组改变表述；14镜头类别是分类标签。VAE对T+1帧变T/4+1，空间8，通道16，首帧例外不能直接整段除4。',
6:'VAE从零训练，视频:图像4:1，L1+.1LPIPS+.05GAN+1e-6KL。时空重叠tiling配额外随机切块微调；表1文字行错位，PSNR精确归属待看原图，且重建不等于生成能力。',
7:'图像作为单帧视频；潜变量经kt/kh/kw卷积patch得到序列。MLLM序列条件与CLIP全局池化是两路；Full Attention与分离时空是作者实验选择，不是所有视频任务定理。',
8:'20双流+40单流，宽3072，FF12288，24头，每头128，RoPE三轴16/56/56。Decoder-only MLLM之后另加双向refiner；不能把编码器本身说成双向。',
9:'图10图像/视频两套缩放曲线分开，图像92M至6.6B；先图像最优检查点再初始化视频实验。需看图核坐标，不能把作者曲线写成本书训练日志。',
10:'缩放族用T5、cross-attention、DDPM v-pred，生产预训练用flow，二者不同。N/D系数以十亿、C以PetaFLOPs；只覆盖首阶段。训练段x0噪声/x1数据，与p13反向时间记号冲突待核。',
11:'256→256/512混合尺度避免只微调512遗忘低分辨率；时间×宽高比分桶，每rank动态微批与图视频混合。不能把不同大小batch的平均方式凭描述补全。',
12:'提示重写先训练外ICL/self-revision，后用所得高质对做LoRA；不是每种重写都无需训练。精调四子集未给完整可复现实验配置。图11的10步质量示例尚需图像核对。',
13:'采样段明确噪声t1到t0，shift=s*t/(1+(s-1)t)，50步s7、少于20步s17；q从1起的首端点需查源码。CFG蒸馏同结构学生、guidance1至8，1.9x是作者测量；5D措辞与列出的并行机制需谨慎计数。',
14:'CP用Ring Attention、DP+ZeroCache、融合注意力/重算/卸载均为系统方案。99.5%训练稳定性缺完整分母定义；展示图只证明示例，不替代整集评价或音视频实测。',
15:'图13两段高质量提示涉及复杂镜头和人物细节，文本已读；静态选帧尚不能判断车轮/行人时间一致性。',
16:'图14五类运动提示包括车辆、跑跳、跑步机、水下游泳和篮球；动态质量需视频而非只凭该页题注。',
17:'泛化段声称组合未见于训练但没有训练集可独立核；动作序列与文字例子分开。评价精确1533提示、各模型单次推理、60专业评员，仍需表3聚合定义。',
18:'表3总体41.3不应取三维分数均值或乘积；提取行错位待图核。600公开视频是1533子集。原报告V2A另有无音轨/静音>80%过滤，不自动等于后来命名Foley的发布模型。',
19:'V2A报告25万小时预训/8万小时SFT，CLIP4fps重采样至音频时间率；三流到单流，mel-VAE、T5、HiFiGAN，需与后续音频路线独立比较，未试听媒体。',
20:'I2V以参考latent替换首帧并将其时间置0，另由MLLM语义图token注入；人物SFT200万片段和逐层解冻。固定首帧、全局参考、条件通道是不同机制。',
21:'首末帧插值与随机drop文字是下游配置。Avatar重复单帧16通道参考，再与噪声沿通道成32；不能把这个通道拼接画成I2V首帧替换。',
22:'Whisper特征跨注意力注入并乘face mask，头动/表情标量用关键点方差描述。Pose用共享VAE；图22与后页加法的通道匹配需检查，未公开的投影不得臆造。',
23:'文本把32通道zhat与共享VAE的zpose相加，未写清通道匹配；表达信号每帧16token，经跨注意力及脸mask，因其空间不对齐而不同于pose加法。保留形状疑点，不直接判实现错误。',
24:'图24是参考、pose模板、生成帧示例；只读题注不计视频播放，不凭四组样本定义总体身份保持率。',
25:'图25与音频驱动主张区分上半身、背景与手势；只在纸面展示的范围内解释，不登记音画同步试听结果。',
26:'混合pose/表情控制与衣物动态、身份一致性、跨风格泛化是作者展示结论，没有独立全样本量化分母。',
27:'相关工作区分VDM时空分离、FLUX式双流全帧和级联生成；与Sora/MovieGen优劣是报告时间上下文，不带入当前排行。',
28:'贡献者按基础设施、数据、VAE/蒸馏、算法、下游分工；署名页不增加任何相关论文阅读信用。',
29:'参考1–16包含SDV、视频world simulator、结构化caption和Neural ODE；这里只核引文入口，不视为这些原作已读。',
30:'参考17–33列LP-MusicCaps、SD3、音频caption、Ring Attention、VDM等；与旧1616实际阅读记录去重，不因引用自动继承信用。',
31:'参考34–51含CFG蒸馏/Chinchilla/HiFiGAN/系统；GDPR引文为Investopedia，不能作为本书合规认证依据。',
32:'参考51续至68列HunyuanDiT、FM、Diff-Foley、token refiner、AngelPTM、Cosmos与MovieGen；仅引文定位。',
33:'参考69与70为同一CLIP论文两个条目，分别服务文字与视觉；不计两篇新读。Hunyuan-Large是原文采用来源，旧家族阅读保留。',
34:'参考83–98列VASA、DWpose、CogVideoX等；正文称loopy而94指MimicTalk，记录引用名称不一致，非采用核心结论。',
35:'参考99–104为ShiftDDPM、MotionDirector、PAB、OpenSora、MagicVideo、Allegro；本次只读参考列表，未扩成逐篇相关文献审计。'
}
rows=[]
for n,note in notes.items():
 p=C/'papers/video-v6-pages'/f'{n:03d}.txt';rows.append({'paper':'2412.03603v6','physical_page':n,'text_path':p.relative_to(R).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'status':'full_page_extracted_text_read','visual_status':'not_yet_viewed','note':note})
p=R/'research/reading/hunyuan-video-v6-pages-v1.jsonl';assert not p.exists();p.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows),encoding='utf8')
print({'recorded_text_pages':len(rows),'visual_credit':0,'media_playback_credit':0})
