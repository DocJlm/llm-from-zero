"""Explicit observations for pages/lines actually read in the SVD work batch."""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
PAPER = 'research/manifests/multimodal-video-generation-svd-primary-v1.json'
OUT = 'research/reading/multimodal-video-generation-svd-paper-v1.jsonl'
CODE_OUT = 'research/reading/multimodal-video-generation-svd-code-v1.json'
PAGES = [
 (1,'4af4c7','图1区分文本到视频、图像到视频和多视角；只看论文静态帧，不以缩略序列声明实际观看视频。'),
 (2,'4af4c7','研究重点包含数据选择与三阶段训练，不能把历史结果全归因于空间/时间层安排；公开入口不代表已经读取代码或下载模型。'),
 (3,'4af4c7','时间卷积和注意力插在空间层后，且训练全模型；数据切镜头/帧率条件与噪声日程是不同设计。图2的样本计数与光流分布只属作者原数据。'),
 (4,'4af4c7','表1从页图核列：577M过滤到152M，9.8M到2.3M；正文580M属近似。每种筛选轴分别校准，不能用几项过滤百分比直接相加。'),
 (5,'a9db89','图4展示经过同一高质量微调后初始化差异仍存在；50M比较的数据量/更新条件与10M研究不同。原文结果不转换成本项目成本测量。'),
 (6,'a9db89','14帧基座与高分辨率文本生成分阶段；表2的242.02对应该历史UCF零样本协议。图6用户偏好不是所有当前模型的排名。'),
 (7,'a9db89','I2V用CLIP图像条件和噪声增强首帧沿时间复制，帧轴CFG；插帧是首尾条件加三中间帧，MV是另一次微调，不混为同一checkpoint功能。'),
 (8,'a9db89','GSO50对象与MVImgNet训练/测试划分不同；LPIPS/PSNR/CLIP-S属于对应帧评测，不能以此直接证明一般视频物理一致性。'),
 (9,'2e7465','结论/致谢及引用1—18已读；Align Your Latents是重要架构来源入口，尚未据此给该论文新增正文阅读信用。'),
 (10,'2e7465','引用19—47已读，含相关噪声、CFG、Imagen Video、VDM和CogVideo；CogVideo不同于后续CogVideoX，引用重复不当两次独立来源。'),
 (11,'2e7465','引用47续至78涉及EDM、SDXL、CLIP、LDM；本页只有书目，参数约定需回到正文与采用代码，不按名称替换。'),
 (12,'2e7465','引用79—106覆盖视频数据与多种生成路线；这里的RAFT/光流与Flow Matching的速度场不可混称同一方法。'),
 (13,'66069c','引用106续至116含VideoBLIP、LPIPS、MVImgNet等。读条目不等于读取它们的论文、脚本或数据许可。'),
 (14,'66069c','目录逐项定位A—E，尤其D模型参数和E评测；目录只帮助导航，不单凭目录计正文已读。'),
 (15,'66069c','附录明确短片段、运动不足和长视频资源限制；已有潜空间仍不解决所有时间长度问题。相关工作不是可直接运行的模型说明。'),
 (16,'66069c','图11对比突变和渐变镜头切分；多帧率检测是数据管线设计，不等价于训练时的帧率条件。'),
 (17,'ba54ed','关键帧截断不能跨检测切点；Farneback用于规模化粗运动，RAFT用于较小高质量集合。图13显示空间/动作描述互补，但LLM合并不自动保证正确。'),
 (18,'ba54ed','首中尾CLIP/文字面积是有限观察；读式1—3的概率流ODE与denoiser预条件。此处噪声sigma而非影片时间，不能与训练分辨率直接互换。'),
 (19,'ba54ed','核式5—14及31k图像适配、视频预训练。式8印作argmin(sigma-sigma_j)无距离符号，按字面会偏向最大sigma_j；保留疑点，不当最近邻公式抄用。'),
 (20,'ba54ed','条件编码取分布均值，图像噪声增强与主去噪sigma分开；插帧文中latent高52与576空间高/常用8倍缩放不吻合，未取得对应插帧实现故不静默改成72。'),
 (21,'4f72ea','图15完整35行已读：CFG沿num_frames linspace，sigma参数不参与该权重变化。多视角微调和64提示人工评价另有协议。'),
 (22,'4f72ea','图16界面文字及Elo式15—17已看；质量/提示遵循分任务，每对每任务约3票，初始1000、K1、1000次乱序；不将乱序统计当真实训练多种子。'),
 (23,'4f72ea','数据消融仍用离散日程/offset noise/v参数化，与第4节连续EDM路线不同；caption最终0.5/0.25/0.25，运动25%阈值不是按aggregate机械取最高。'),
 (24,'4f72ea','对商业模型的时间/裁剪/水印区域匹配是2023协议；UCF为13320条按类别频数的16帧样本，直接类别名提示、尺寸变换与I3D均列明，不与前篇VDM协议合并。'),
 (25,'585a51','图18静态文本视频样例及E5.4时空双提示探索已读；这是观察到的控制行为，不宣称已做严格内容运动解耦证明。脚注I3D选项亦读。'),
 (26,'585a51','图19逐行看静态I2V缩略序列，最左是条件帧；不能由几个采样帧推断整段无闪烁或整体成功率。'),
 (27,'585a51','图20三组camera LoRA样例，按图注区分水平/静止/缩放；不将图上的运动效果当本项目运行结果。'),
 (28,'585a51','图21相同空间提示配不同时间提示，图中可见构图/尺度变化；未观看完整视频，不泛化为任意镜头可靠控制。'),
 (29,'585a51','图22的GSO同对象多方法横向视角对比已看；保留物体一致性与具体图例的范围，不用单图替代总体数值评价。'),
 (30,'585a51','图23/24/25分别为GSO、新文本经SDXL再多视角、MVImgNet比较；生成图与原始GT行分清，未把其中图像纳入本项目训练集。'),
]

CODE = [
 ('LICENSE-CODE',[(1,21)],['e6af39'],'MIT代码许可全文读；不能替代权重许可。'),
 ('model_licenses/LICENSE-SVD',[(1,31)],['e6af39'],'固定版本模型许可全文读，相关在线AUP未逐条核；未下载/分发模型，不作完整法律意见。'),
 ('README.md',[(100,140)],['72821f'],'只读这段文字；SVD使用图像编码器与时间解码器、XT25帧。所链GIF/其他资源未读，非整个README。'),
 ('scripts/sampling/configs/svd.yaml',[(1,146)],['e6af39'],'第一阶段二维Encoder/VideoDecoder，scale0.18215；条件编码ModeOnly且其包装scale缺省1；去噪8输入/4输出和VScaling分开。'),
 ('scripts/sampling/configs/svd_image_decoder.yaml',[(1,129)],['72821f'],'全文另读消除前次输出截断；此变体第一阶段AutoencoderKL、ckpt不同，不把两种解码器只当同一开关。'),
 ('scripts/sampling/simple_video_sample.py',[(1,350)],['e492ac'],'全文读；F局部变量8是空间缩放，不是帧数；形状num_frames,4,H/8,W/8；单样本循环、解码分块、fps条件与未显式传fps的媒体写入分开。非64输入的input_image先引用缺陷C07已复现。'),
 ('sgm/models/autoencoder.py',[(1,231),(437,522),(602,615)],['6f2750'],'只读构造/encode/decode和Legacy/KL/ModeOnly指定范围；regularizer默认sample与条件mode不同；其余训练、日志等未读。'),
 ('sgm/models/diffusion.py',[(1,152)],['6f2750'],'只读初始化及encode/decode路径；主latent乘/除scale一次，decode将每块长度当timesteps，无跨块状态传递；153—341未读。'),
 ('sgm/modules/autoencoding/temporal_ae.py',[(1,347)],['72821f'],'全文；VideoDecoder默认conv-only，不启时间注意力；时间残差和输出AE3DConv仍跨帧，padding两侧，不能当因果解码。'),
 ('sgm/modules/autoencoding/regularizers/__init__.py',[(1,31)],['6f2750'],'全文；sample默认True，与AutoencoderKLModeOnly配置sampleFalse明确区分。'),
 ('sgm/modules/diffusionmodules/model.py',[(1,311),(487,748)],['d26377'],'读取依赖算子和Encoder/Decoder；4层倍率产生3次空间下采样，double_z输出8通道是均值和logvar，不是最终8通道latent；中间Model类未读。'),
 ('sgm/modules/diffusionmodules/denoiser_scaling.py',[(1,59)],['e492ac'],'全文；所选VScalingWithEDMcNoise的c_out为负，与默认EDMScaling不是可直接互换参数。'),
 ('sgm/modules/diffusionmodules/guiders.py',[(1,175)],['e492ac'],'全文；LinearPredictionGuider按(b t)还原、逐帧权重、再折回，输入分支顺序uc/c；其他类读过但未作为本章运行路径。'),
 ('sgm/modules/encoders/modules.py',[(917,1054)],['6f2750'],'只读末尾嵌入包装；VideoPredictionEmbedder默认scale1、条件帧复制与图像嵌入接口。前916行与CLIP实际编码器主体未读。'),
 ('sgm/modules/distributions/distributions.py',[(1,102)],['6f2750'],'全文；通道维切mean/logvar并夹logvar，mode取mean；运行只采用mode，未做完整后验采样检验。'),
 ('sgm/modules/diffusionmodules/openaimodel.py',[(1,69),(260,412)],['d3c227'],'只读导入/基类与ResBlock相关范围；时间栈用normalization后Conv3d，skip_t_emb及零初始化分支明确；无完整UNet阅读/运行信用。'),
 ('sgm/modules/diffusionmodules/util.py',[(184,201),(264,329)],['d3c227'],'读取checkpoint相关段与归一化/卷积工具；实际ResBlock从torch.utils导入checkpoint，未把此处同名函数认作它的实际调用；GroupNorm32统计仍依赖输入。'),
 ('sgm/util.py',[(1,22),(98,103),(131,154),(192,204)],['d3c227','587906'],'只读指定辅助范围，partialclass/default/exists/append_dims；未读取整个工具库。')
]


def identity(path):
    content = (ROOT/path).read_bytes()
    return dict(path=path, bytes=len(content), sha256=hashlib.sha256(content).hexdigest())


def main():
    assert not (ROOT/OUT).exists() and not (ROOT/CODE_OUT).exists()
    primary = json.loads((ROOT/PAPER).read_bytes())
    assert primary['page_count'] == len(PAGES) == 30
    with (ROOT/OUT).open('x', encoding='utf8', newline='\n') as stream:
        for (number, tool, observation), page in zip(PAGES, primary['pages']):
            assert number == page['page']
            for key in ('text','image'): assert identity(page[key]['path']) == page[key]
            row = dict(revision='2311.15127v1', page=number, state='text_and_page_image_read', observation=observation,
                       tool_evidence=tool, text=page['text'], image=page['image'], linked_papers_or_videos_credit=False)
            stream.write(json.dumps(row, ensure_ascii=False)+'\n')
    manifests = [json.loads((ROOT/f'research/manifests/multimodal-video-generation-svd-{tag}-v1.json').read_bytes()) for tag in ['code','support']]
    source = {r['source_path']: r for m in manifests for r in m['files']}
    records = []
    for name, ranges, tools, note in CODE:
        row = source[name]
        assert all(identity(row['path'])[k] == row[k] for k in ['path','bytes','sha256'])
        lines = set(n for a,b in ranges for n in range(a,b+1))
        assert max(lines) <= row['lines']
        records.append(dict(source_path=name, identity=identity(row['path']), ranges=ranges,
                            read_lines=len(lines), total_lines=row['lines'], full_file_read=len(lines)==row['lines'],
                            tool_evidence=tools, observation=note))
    with (ROOT/CODE_OUT).open('x', encoding='utf8', newline='\n') as stream:
        stream.write(json.dumps(dict(commit=manifests[0]['commit'], scope='actual selected line reading; not whole repository',
                                    files=records, read_lines=sum(r['read_lines'] for r in records),
                                    runtime_report=identity('labs/112-video-generation/results/c1-svd-first-v1/report.json'),
                                    runtime_summary='6 finite source/interface checks and 1 expected CLI defect, no pretrained models',
                                    framework_docs=[dict(url='https://docs.pytorch.org/docs/2.9/generated/torch.nn.GroupNorm.html',
                                                        read_scope='operation, statistics, eval behavior, shape and parameters'),
                                                    dict(url='https://docs.pytorch.org/docs/2.9/generated/torch.nn.Conv3d.html',
                                                         read_scope='signature and displayed operation/stride/padding description')],
                                    new_Datawhale_credit=False), ensure_ascii=False, indent=2)+'\n')
    print(json.dumps(dict(pages=30, code_files=len(records), read_lines=sum(r['read_lines'] for r in records),
                          whole_files=sum(r['full_file_read'] for r in records)), ensure_ascii=False))


if __name__ == '__main__':
    main()
