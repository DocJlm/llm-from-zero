"""Record only the ten selected official files actually read by root."""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
manifest = json.loads((ROOT/'research/manifests/gemma-history-pytorch.json').read_text(encoding='utf-8'))
notes = {
 'gemma/config.py': 'Gemma1每路FFN16384/24576；词表256000与报告256128区别；3-4B继承8192默认，不能当模型能力。',
 'gemma/model.py': 'RMS转fp32与1+scale，softcap先于mask；缓存全长分配，GQA临时重复KV；量化反量化不等于整数kernel。',
 'gemma/gemma3_model.py': '同图占位双向，其余因果；视觉替换在文本sqrt(d)之后；完整generate局部名/最短prefill边界待核，未运行。',
 'gemma/gemma3_preprocessor.py': 'P&S多裁剪保留原图与英文引导；256占位及边界；batch按最长文本与图像数量补齐。',
 'gemma/siglip_vision/config.py': '1152宽27层16x72头、4304FFN，896/14格与256最终编码；参数口径可算。',
 'gemma/siglip_vision/pan_and_scan.py': '阈值1.5、2到4长边切片、最小256；ceil边界可能多出像素，未实际裁图。',
 'gemma/siglip_vision/preprocessor.py': '双线性resize、0.5均值方差转[-1,1]；无自动RGB转换，接口前提是三通道。',
 'gemma/siglip_vision/siglip_vision_model.py': '4096 patch做完整ViT后空间4x4池化至256；视觉参数416866032与meta独立公式吻合。',
 'LICENSE': 'Apache2.0第1–9节及附录；保留通知与修改说明，不能扩到独立模型权重许可。',
 'README.md': 'Gemma3区分1B纯文本与多模态版本，CPU/GPU/TPU入口；保留token范围文字有不一致，未执行命令。',
}
rows = []
for row in manifest['files']:
    assert hashlib.sha256((ROOT/row['path']).read_bytes()).hexdigest() == row['sha256']
    rows.append({**row, 'state': 'full_text_read', 'read_at': '2026-09-20', 'reader': 'root',
                 'observation': notes[row['upstream_path']], 'notes': 'research/reading/gemma-history-pytorch-primary.md',
                 'scope': 'Selected file full text; referenced external pages, weights and whole repository not implied read.'})
(ROOT/'research/reading/gemma-history-code-source-records.jsonl').write_text(''.join(json.dumps(row, ensure_ascii=False)+'\n' for row in rows), encoding='utf-8')
print(f'Recorded {len(rows)} actually read selected files.')
