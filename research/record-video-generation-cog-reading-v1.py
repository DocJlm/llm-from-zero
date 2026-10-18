"""Record already completed human-visible paper/code reading, not download-based credit."""
from pathlib import Path
import hashlib
import json

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/reading'


def identity(p):
    b=p.read_bytes()
    return dict(path=p.relative_to(ROOT).as_posix(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())


def main():
    primary=json.loads((ROOT/'research/manifests/multimodal-video-generation-cog-primary-v1.json').read_bytes())
    # Each observation below follows the actual page text AND rendered page image.
    rows=[
      (1,'296b31','摘要和图1静态闪电/岩石及假发序列；10秒16fps/768×1360是论文所述能力，不推广到所有发布配置；未播放视频。'),
      (2,'296b31','动机与3D VAE、expert AdaLN、全3D注意力、数据、渐进训练和EUS；图2历史指标雷达不作为当前榜单。'),
      (3,'296b31','图3中T5文本与patch视觉序列进入共享注意力，文字/视觉各自调制；expert AdaLN不等于稀疏路由MoE。'),
      (4,'296b31','图4为(4f+1)×8h×8w到(f+1)×h×w，首帧特殊；表1采用B:8×8×4/C16，flickering86.3、PSNR28.7；相邻L1低不独立证明运动正确。'),
      (5,'319b7c','VAE无attention；17帧到161帧微调；L1/LPIPS/KL后加3D GAN。patchify长度及q>1首帧重复须另查调用；RoPE分轴3/8、3/8、2/8。'),
      (6,'319b7c','图6混合时长/分辨率pack，图片单帧；样本边界仍需实现。v-prediction和zeroSNR调度不能因使用DiT就写成flow matching；渐进短边256/512/768。'),
      (7,'319b7c','式1是DDPM背景epsilon目标，不能覆盖文中实际v预测。EUS按数据并行rank分层抽噪声时间；35M视频/2B图片是作者规模；六类负标签是其数据选择。'),
      (8,'319b7c','密集描述管线从短caption/逐帧描述、GPT4汇总、Llama2加速到CogVLM2；生成文字仍需核查，源内prompt只作研究材料。'),
      (9,'1cc033','图8 MM-DiT1同参数、2同层但双参数，不能混称同预算；表2与表1实验/数值不同；全注意力消融优势限定到该设置。'),
      (10,'1cc033','表3文字称5B七项五项最佳，但表格5B四项、2B另获Dynamic Degree；家族合计可到五项，不能替作者改写成5B五项。表4总分非子项和，后读p28已解释为单独0—5评分。'),
      (11,'1cc033','致谢及参考文献开始；Frozen in Time重复条目不新增文献通读；引用表不构成这些论文已读。'),
      (12,'1cc033','参考DDPM、Imagen、LDM、AnimateDiff、CogVLM2/VBench等，仅读书目信息，不转为相应正文阅读。'),
      (13,'67a441','参考T5、LDM、RoPE、MAGVIT/MAGVIT2等；不能把提及MAGVIT2因果VAE算作其代码已读。'),
      (14,'67a441','参考资料续列筛选指标、LPIPS、CogView3、OpenSora等；阅读范围止于该书目页。'),
      (15,'67a441','附录A前20%高质量视频微调提升视觉但语义略降；图9外推局部重复/插值模糊是所示实验，不是所有RoPE模型定理。'),
      (16,'67a441','表5阶段序列25k/75k/700k/700k；表6max82k与其口径不明，不自行解释。2B正弦/5BRoPE等配置不同。H800耗时是作者数，不计本地实测。'),
      (17,'16914e','图10训练损失与表9五噪声时间验证损失均为作者实验。附录D I2V用3DVAE图像通道拼接并保留文本，训练图像增强处理域差。'),
      (18,'16914e','相关工作指出SVD时间解码与时间压缩不同；相关工作概括不替代核对实际SVD版本。'),
      (19,'16914e','图11五组静态样例，显示提示会先upsample，不能视为实际模型输入；静态格子不能证明完整视频运动质量。'),
      (20,'16914e','图12龙/汽车/跑步者/SUV/咖啡场景样例只检查页面展示，不给原始视频或逐帧一致性实测信用。'),
      (21,'3a58d4','图13 I2V月升、花长、海啸、龙火、拥抱静态格子；图注明确提示扩写。上一调用被截断未计已读，使用本次文本和两页图像回读。'),
      (22,'3a58d4','图14大象、猫、女孩与犬、摄影、幼犬静态格子；样例展示不等于独立测评或完整视频播放。'),
      (23,'eb292e','附录F推理提示扩写使输入接近训练描述，I2V可由VLM扩写。G每2秒抽帧、50k汇总微调样本；页面给出的提示是来源内容，不是项目指令。'),
      (24,'eb292e','汇总提示100英文词上限；图15把花朵/窗帘/黄色花心落到具体画面细节，随后白龙长短描述对比；不自动把长描述当真实。'),
      (25,'f4817d','寄居蟹灯泡和云上读者示例；长描述混有氛围、心理/象征解释，教学时应把可见事实与推测区分。'),
      (26,'f4817d','附录I视频→caption→新视频；巫师示例场景/构图改变，文字中间瓶颈不能保证身份、几何、时序细节保真。'),
      (27,'2b2cc6','静态村庄与眼睛示例，caption含宁静/责任等推断；源帧和生成帧仍有细节/风格差异，不能由样例证明几乎所有信息保留。'),
      (28,'2b2cc6','附录J使用100 prompts；各细项0—1，总体单独0—5，指令失败时总分不得超过2。这解释表4总分并非四子项简单求和，撤销此前疑问。表10/11标准定性而非精密物理量。'),
      (29,'2026-10-18 current-turn Get-Content page-29/30.txt and view_image page-29/30.png','表12物理真实性/13封面质量；K分类器测试10%随机标注；表14比例有舍入误差，编辑行TP+TN=.90而TestAcc=.91，不能伪造精确原始计数；未给独立外域验证。'),
      (30,'2026-10-18 current-turn Get-Content page-29/30.txt and view_image page-29/30.png','图16六类静态负例；图中Lack of Motion Connectivity与表14Static标签表述不同，映射不自行猜；讲座/文字画面被排除是该训练目的，不是普遍质量判据。')]
    paper=[]
    for p,tool,note in rows:
        entry=primary['pages'][p-1]
        for field in ['text','image']:assert identity(ROOT/entry[field]['path'])==entry[field]
        paper.append(dict(paper='2408.06072v3',page=p,state='read_text_and_rendered_page',text=entry['text'],image=entry['image'],
                          observation=note,tool=tool,linked_papers_read=False,embedded_videos_played=False))
    p=OUT/'multimodal-video-generation-cog-paper-v1.jsonl'; assert not p.exists()
    p.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in paper),encoding='utf8')
    manifests=[json.loads((ROOT/f'research/manifests/multimodal-video-generation-cog-{tag}-v1.json').read_bytes()) for tag in ['code','support']]
    files={r['source_path']:r for m in manifests for r in m['files']}
    records=[
      ('LICENSE',[[1,201]],['006b3d'],'代码Apache2.0并含2024 CogVideo Model Team归属；模型许可另分，不下载模型；上游完整快照不入库。'),
      ('README.md',[[100,272],[390,458]],['006b3d','25b062'],'区分1.0/1.5默认帧数、时间patch和语言长度；官方推荐完整环境Python3.10—3.12，本次3.13仅有限AST实验；画廊只读HTML未播放；5B模型许可链接未通读。'),
      ('sat/configs/cogvideox_5b.yaml',[[1,153]],['cb7fbb'],'原5B:49帧、time4、C16、空间patch2、text226、scale.7；Encoder gather_norm true、Decoder false；cp_size1；实际去噪器实现不因配置出现而算通读。'),
      ('sat/configs/cogvideox1.5_5b.yaml',[[1,149]],['cb7fbb'],'1.5默认81帧、patch[2,2,2]、text224、decoder gather_norm true，不把与1.0的差异混成唯一CogVideoX结构。'),
      ('sat/vae_modules/cp_enc_dec.py',[[1,1011]],['cb7fbb','4a54e8','b4fb8c'],'全文件：时间池化保留首帧、两级time压缩、卷积前部复制、CPU尾缓存；GroupNorm统计F，gather不是逐帧化；use_cp传给fake_cp控制首帧，名字不保证完整因果。'),
      ('sat/vae_modules/utils.py',[[1,220]],['5901f9'],'SafeConv3d小张量走原Conv3d，大张量分块/固定2bytes估算未执行；只读前220行，不把本模块CP副本当作cp_enc_dec实际导入路径。'),
      ('sat/vae_modules/regularizers.py',[[1,110]],['5901f9'],'均值/logvar沿通道分半，mode不抽样。KL先sum维1/2/3后正则器再总和/B，5D数据尚存的空间轴最终会归约；未运行训练正则目标。'),
      ('sat/vae_modules/autoencoder.py',[[1,230],[480,660]],['5901f9','006b3d','25b062'],'主encode/转交decode及wrapper；cp_size<=1把use_cp强制False。cp>1初始化if检查函数对象而未调用是可疑路径，仅记录未多卡复现，不扩张为全面审计。'),
      ('sat/sample_video.py',[[1,301]],['b4dd2d'],'采样入口cp_size=1，sample后permute再decode_first_stage，写媒体显式sampling_fps。当前源I2V与T2V分支不同；未执行生成或权重加载。'),
      ('sat/diffusion_video.py',[[1,265]],['d614c6'],'decode先除scale、去掉latent第0位置，再按时间分块；原wrapper覆盖use_cp。小latent导致空cat。encode与latent_input分支的维度/scale分开；sample只读到265行。'),
      ('sat/sgm/util.py',[[1,78]],['d614c6'],'这才是cp_enc_dec实际导入的CP查询；有限检查采用原getter/size1哨兵及rank0依赖，不声称分布式运行。')]
    code=[]
    for name,ranges,evidence,note in records:
        row=files[name]; assert all(identity(ROOT/row['path'])[k]==row[k] for k in ['path','bytes','sha256'])
        code.append(dict(source=row,read_ranges=ranges,read_lines=sum(b-a+1 for a,b in ranges),
                         full_file_read=ranges==[[1,row['lines']]],tools=evidence,observation=note))
    p=OUT/'multimodal-video-generation-cog-code-v1.json'; assert not p.exists()
    p.write_text(json.dumps(dict(commit=primary['repository']['commit'],files=code,
        total_selected_lines=sum(r['read_lines'] for r in code),full_files=sum(r['full_file_read'] for r in code),
        full_repository_read=False,acquisition_reading_state_is_historical=True),ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(dict(paper_pages=len(paper),selected_files=len(code),selected_lines=sum(r['read_lines'] for r in code),full_files=sum(r['full_file_read'] for r in code)),ensure_ascii=False))


if __name__=='__main__':main()
