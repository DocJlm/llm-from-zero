"""Record actual full report and selected source reads; never infer reading from acquisition."""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
records = []
reports = json.loads((ROOT / 'research/manifests/gemma-history-reports.json').read_text())['files']
details = {
    'gemma-1': (17, list(range(1, 9)) + [17], 'gemma1-primary.md',
                'v4正文IT成绩为1.1，p17附录为1.0；2B MQA/7B MHA，总参数与型号名不同；未公开RL策略不能填PPO。'),
    'gemma-2': (21, list(range(2, 10)) + [11, 12, 13], 'gemma2-primary.md',
                '2B/9B教师分布蒸馏与27B原文监督分开；FFN两路宽、GQA每KV两个Q，表15胜平负不合100和跨报告协议差异保留。'),
    'gemma-3': (25, list(range(2, 10)) + list(range(20, 26)), 'gemma3-primary.md',
                '全25页含附录已读；1B纯文本32K，较大多模态128K；采样256概率非top-k；P&S条件、PPL标轴疑点和PT/IT协议差异。'),
}
for entry in reports:
    if not entry['cache'].endswith('report.pdf'):
        continue
    assert hashlib.sha256((ROOT / entry['cache']).read_bytes()).hexdigest() == entry['sha256']
    pages, images, note, observation = details[entry['family']]
    records.append({**{k: entry[k] for k in ['url', 'cache', 'sha256']},
                    'reader': 'root', 'date': '2026-09-20', 'status': 'full_text_read',
                    'pages_read': list(range(1, pages + 1)), 'page_images_viewed': images,
                    'notes': 'research/reading/' + note, 'observation': observation})
manifest = json.loads((ROOT / 'research/manifests/google-deepmind--gemma.json').read_text())
observations = {
    '_config.py': '27B Q按1/sqrt(embed_dim//heads)缩放，init_cache给每层完整长度；当前实现不是全部生产后端。',
    '_gemma.py': '2/3尺寸类与5局部1全局模式；270M需独立版本来源，Gemma1仅常量不含完整类。',
    '_modules.py': '门控两路hidden_dim后逐元素相乘；分支post norm在残差加法前，softcap在mask前；GQA分组与绑定嵌入。',
    '_layers.py': 'RMS学习scale初值0、乘1+scale、eps1e-6；Einsum参数维数显式。',
    '_transformer.py': '视觉占位扩展与最后logit投影范围；视觉参数保留fp32；mask外部helpers仍未全文读。',
    'vision/_vision.py': '896/14=64格，4x4平均池化得256token；旧初始化图像在开头不等于主路径。',
    'vision/_vision_utils.py': 'ViT宽1152/27层/16头/FFN4304，学习位置，实际模型不调用MAPHead。',
}
for suffix, observation in observations.items():
    path = 'gemma/gm/nn/' + suffix
    entry = next(x for x in manifest['files'] if x['path'] == path)
    cache = '.references/google-deepmind/gemma/' + path
    assert hashlib.sha256((ROOT / cache).read_bytes()).hexdigest() == entry['sha256']
    records.append({'url': f"https://github.com/google-deepmind/gemma/blob/{manifest['commit']}/{path}",
                    'cache': cache, 'sha256': entry['sha256'], 'reader': 'root',
                    'date': '2026-09-20', 'status': 'full_text_read', 'observation': observation,
                    'notes': 'research/reading/gemma3-primary.md'})
out = ROOT / 'research/reading/gemma-history-source-records.jsonl'
out.write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in records), encoding='utf-8')
print(f'{len(records)} actual-read sources checked and recorded; acquisition manifests unchanged.')
