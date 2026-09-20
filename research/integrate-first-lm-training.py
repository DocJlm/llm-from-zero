"""Verify the author freeze and integrate two actual-training chapters."""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
manifest = ROOT / 'research/reading/first-lm-training-delivery-sha256.json'
assert hashlib.sha256(manifest.read_bytes()).hexdigest() == '099ed94180d2b16cb62f63b7a2b4325b86110ba27e8439113408d2402a6e3b7b'
records = json.loads(manifest.read_text(encoding='utf-8'))['files']
for path, expected in records.items():
    assert hashlib.sha256((ROOT/path).read_bytes()).hexdigest() == expected, path
target_dir = ROOT / 'docs/zh-cn/course/07-first-training'
target_dir.mkdir(exist_ok=True)
for name in ['from-documents-to-training.md', 'reading-training-results.md']:
    source = ROOT / 'research/reading/first-lm-training-drafts' / name
    text = source.read_text(encoding='utf-8')
    target = target_dir / name
    assert not target.exists(), target
    if name == 'reading-training-results.md':
        anchor = '下面列出同次正式运行的几个时点。完整 11 个评估时点均在 CSV 中，没有挑掉不理想的部分。'
        assert text.count(anchor) == 1
        text = text.replace(anchor, '图上的点来自这次运行每隔 20 步进行的完整评估。蓝线是训练集，橙线是验证集；不是每步更换小批后产生的训练 loss。\n\n![同一次微型语言模型训练的实际损失：训练集持续下降，验证集在第60步达到已测最低值，随后总体回升。](/images/training/first-lm-loss.svg)\n\n' + anchor)
    target.write_text(text, encoding='utf-8', newline='\n')
print(f'Checked {len(records)} frozen files; integrated two chapters with an actual-data figure.')
