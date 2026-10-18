"""Record actual page-by-page VDM reading and bounded discovery, not inferred credit."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
MAN = 'research/manifests/multimodal-video-generation-vdm-v1.json'
LEDGER = 'research/reading/multimodal-video-generation-vdm-v1.jsonl'
DISCOVERY = 'research/manifests/multimodal-video-generation-discovery-v1.json'

NOTES = [
    (1, '24fba8', '问题是整段时空联合建模；前向噪声时间t是0到1的扩散坐标，不是媒体帧时间。固定片段模型与长片段扩展属于不同环节。'),
    (2, '24fba8', '已核式1至6相关参数化、方差插值平方根、Langevin项及CFG。PDF抽取漏epsilon和平方根，采用页面图；式6后epsilon=(z-xhat)/sigma与前文xhat=(z-sigma*epsilon)/alpha不一致，A07按定义核对，未据此断言实现错误。'),
    (3, '24fba8', '图1与正文对照：空间1x3x3卷积，时间注意力跨帧、空间位置作为批轴；相对时间位置保留顺序。时间注意力改对角允许图片独立处理，不能把3D U-Net误解成所有卷积核都跨时间。'),
    (4, '24fba8', 'replacement保证已知区的边缘，不等同给未知区提供干净条件。式7对未知带噪坐标反传重建误差；近似条件高斯不等于精确条件分布。式8还要求穿过可微下采样，A06给出解析反例。'),
    (5, 'd94ea3', '表1行列已从页图恢复：作者UCF101 FID295±3、IS57±0.62，不是上方DVD-GAN数值。此处C3D特征FID/IS与标准静态Inception评测有别；原文明确预处理和分辨率可影响比较。'),
    (6, 'd94ea3', '表2/3及正文：BAIR1帧条件加15帧生成、I3D比较100x256生成样本与256参考；Kinetics5加11并说明抽样方案可使16.2变16.9。文本任务4096样本的斜线两数含义随指标而变，不能统一读成误差范围。'),
    (7, 'd94ea3', '图2只查看论文静态缩略帧，未看视频。表4是0/4/8独立图像的混合训练消融；图片来自同一视频数据集其他随机视频，不等于该实验用外部图像库。质量收益不能脱离额外图像预算解释。'),
    (8, 'd94ea3', '图3是样本帧网格。表5 guidance增大时IS与FID/FVD不必同向；表6两个条件方法首帧指标近似相同但全片FVD差距大，适合说明首帧不能替代片段连续性。不是本项目复现实验。'),
    (9, '95edf6', '图4左右比较跨块连续性，只看到静态采样帧；相关工作区分逐帧RNN扩散与本工作片段联合建模。该历史版本明确不发布模型，不能把社区同名实现当作作者权重或源码。'),
    (10, '95edf6', '读完结尾与参考1—15；TimeSformer、ViViT和I3D为架构/评测追溯入口。仅阅读引用条目，不增加所引论文的阅读状态。'),
    (11, '95edf6', '参考16—34包含CFG、轴向注意力、DDPM、VDM、SDE及视频数据等；VideoFlow属于历史flow-based generative models，不能只因名称就当作当前Flow Matching。引用条目不等于阅读原文。'),
    (12, '95edf6', '参考35—51区分图像级FID/IS来源、C3D、SDE和相对位置来源；后续若采用指标要读实际特征预处理实现。此页未提供可以直接复用的完整评测代码。'),
    (13, '6248a7', '参考52—65定位FVD原文1812.01717、VideoGPT及同期RNN扩散2203.09481；只记录阅读队列，不把它们判作已读，也不扩展为必须全面复现所有历史模型。'),
    (14, '6248a7', '图5更多静态缩略序列已看，未播放补充视频。附录A1/A2显示UCF与BAIR分别epsilon/v输出；BAIR256采样步另有256 Langevin校正。表列TPU训练资源是作者历史配置，不是本项目GPU耗时/显存。'),
    (15, '6248a7', '附录A3/A4逐项读：Kinetics128加128校正；文本小模型独立图像0/4/8，大16帧模型8，高分辨率9帧模型7。不同预测目标、gamma、训练步数和硬件不得拼成统一配置。'),
]


def identity(path):
    data = (ROOT/path).read_bytes()
    return dict(path=path, bytes=len(data), sha256=hashlib.sha256(data).hexdigest())


def main():
    assert not (ROOT/LEDGER).exists() and not (ROOT/DISCOVERY).exists()
    manifest = json.loads((ROOT/MAN).read_bytes())
    assert manifest['acquisition_state'] == 'complete' and manifest['page_count'] == len(NOTES) == 15
    rows = []
    for (number, evidence, observation), assets in zip(NOTES, manifest['pages']):
        assert assets['page'] == number
        for kind in ('text', 'image'):
            assert identity(assets[kind]['path']) == assets[kind]
        rows.append(dict(source_revision='2204.03458v2', page=number, status='text_and_page_image_read',
                         text=assets['text'], image=assets['image'], tool_evidence=evidence, observation=observation,
                         credit_excludes=['linked papers', 'supplementary moving videos', 'code', 'trained model runs']))
    with (ROOT/LEDGER).open('x', encoding='utf8', newline='\n') as stream:
        for row in rows:
            stream.write(json.dumps(row, ensure_ascii=False)+'\n')
    discovery = dict(checked_at=datetime.now(timezone.utc).isoformat(), scope='bounded primary-source discovery for unit1616',
                     no_claim_to_cover_all_current_video_models=True, sources=[
        dict(title='Video Diffusion Models', url='https://arxiv.org/abs/2204.03458v2', revision='2204.03458v2',
             observed_revision_date='2022-06-22', status='15 of15 pages text and page images read',
             snapshot_manifest=identity(MAN), ledger=identity(LEDGER), role='historical pixel-video joint modeling and conditional extension'),
        dict(title='Stable Video Diffusion: Scaling Latent Video Diffusion Models to Large Datasets',
             url='https://arxiv.org/abs/2311.15127v1', revision='2311.15127v1', observed_revision_date='2023-11-25',
             status='landing metadata and abstract only', body_pages_read=0, code_files_read=0,
             role='candidate bridge from image latent models to temporal layers and data curation'),
        dict(title='CogVideoX: Text-to-Video Diffusion Models with An Expert Transformer',
             url='https://arxiv.org/abs/2408.06072v3', revision='2408.06072v3', observed_revision_date='2025-03-26',
             status='landing metadata and abstract only', body_pages_read=0, code_files_read=0,
             role='candidate video VAE and joint text-video transformer; do not mix search-result v1 with v3',
             repository_entry='https://github.com/zai-org/CogVideo', repository_commit=None),
        dict(title='Wan: Open and Advanced Large-Scale Video Generative Models',
             url='https://arxiv.org/abs/2503.20314v2', revision='2503.20314v2', observed_revision_date='2025-04-19',
             status='landing metadata and abstract only', body_pages_read=0, code_files_read=0,
             role='candidate open video model and flow-oriented implementation after exact source reading',
             repository_entry='https://github.com/Wan-Video/Wan2.1', repository_commit=None),
        dict(title='Wan2.2', url='https://github.com/Wan-Video/Wan2.2', revision=None,
             status='repository entry located; no full README/code reading credit', code_files_read=0,
             role='later release comparison to investigate; do not equate it to the Wan2.1 report or claim latest overall')],
        next_primary_reading=['SVD fixed v1 paper', 'CogVideoX fixed v3 paper and selected official implementation',
                              'Wan fixed report and selected version-specific VAE/model/sampler files',
                              'FVD and selected modern evaluation implementation when actually adopted'],
        new_Datawhale_credit=False, model_or_weights_downloaded=False)
    with (ROOT/DISCOVERY).open('x', encoding='utf8', newline='\n') as stream:
        stream.write(json.dumps(discovery, ensure_ascii=False, indent=2)+'\n')
    print(json.dumps(dict(ledger=LEDGER, pages=15, discovery=DISCOVERY, new_Datawhale_credit=False)))


if __name__ == '__main__':
    main()
