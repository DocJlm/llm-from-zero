from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-video-primary-v1'
notes={
1:'8.3B是基础DiT，系统另有SR；480/720到1080两阶段和5–10秒是报告配置。Wan/Sora/Veo比较是2025报告背景，不冒充2026最新榜单。',
2:'空间16、时间4的压缩要计通道和首帧；1.87x与Muon半步数须按后表口径。视频原池1000万小时、切2–10秒、裁剪保留面积<60%则丢弃，不能仅由小时数推断最终样本数。',
3:'800M预训片段经过基础/视觉质量/美学三层；图像caption、视频caption、首帧变化指令caption分开。SFT→Ranking-DPO→OPA-DPO图需要看图核人修正位置，不能把评语分数当生成模型奖励实测。',
4:'54双流层、2048宽、8192FF、16头×128；与原版20双流40单流不同。I2V用VAE沿通道、SigLip沿序列两路加type embedding；VAE空间16时间4通道32，不是原版首帧token替换。',
5:'SSTA算法给N=tile体积、B=块数，冗余矩阵块轴却写N-1，合并行写AND；都待原页图与代码核对，不擅自改成OR。稀疏在蒸馏阶段训练，parameter-free不等于零代价免训练。Muon半步数仅此作者设置。',
6:'SR沿用8.3B结构，学习latent上采样后把LR条件与噪声沿通道拼接；不能只计基础模型参数。T2I:T2V:I2V=1:6:3，分辨率/fps/时长递进，shift需随token长度适配。',
7:'表2阶段I/II是5B/1B图像，III–VI视频800/200/100/100M，不能加成独立数据量。表注说斜杠前后视频/图像但行未显示联合图像量，保留缺口。I2V在线MixGRPO，T2V先人工DPO再同类在线RL。',
8:'SR100万视频，1K–4K、3–10秒、24fps并混高分图像；全部SR权重可训。Rating五维与GSB整体相对偏好分开，需冻结维度而非取一个未定义总分。',
9:'T2V表3各维领先者不同，不能把结构稳定79.75当全面领先。300文字提示和300图像样本为两任务集合；图5静态SR例尚未查看，更无视频播放。',
10:'表4的480pSR交付720p而非该表1080；表5/6的HY Win Rate实际是Better减Other的净百分点，有负值。速度全为CFG蒸馏+8H800 CP，与后文单卡内存条件分开。',
11:'表7单步5.5070/2.9475约1.87；表8工程加速50步96.78/58.39约1.66。Sage/compile/feature cache与稀疏组合是否逐项实际生效待源码。13.6GB是单GPU、pipeline/group offload+VAEtiling的720p121帧，不能拼接成8卡时延下的单卡结论。',
12:'贡献页区分数据、VAE/加速、预训/后训分工；署名阅读不增加任何被引原文信用。',
13:'参考1–17包含KimiK2(Muon)、Image3、OPA-DPO、Qwen2.5VL、GlyphByT5、STA与flex-block；本批只读引用条目，采用细节需回原实现，不全面审计全部依赖。',
14:'引用SD3、MixGRPO、Diffusion-DPO与SageAttention2；名字不提供本报告具体超参数或执行条件，后续仅核实际采用部分。'
}
rows=[]
for n,note in notes.items():
 p=C/'papers/video15-v2-pages'/f'{n:03d}.txt';rows.append({'paper':'2511.18870v2','physical_page':n,'text_path':p.relative_to(R).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'status':'full_page_extracted_text_read','visual_status':'not_yet_viewed','note':note})
p=R/'research/reading/hunyuan-video15-v2-pages-v1.jsonl';assert not p.exists();p.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows),encoding='utf8');print({'recorded_text_pages':len(rows),'visual_credit':0,'media_playback_credit':0})
