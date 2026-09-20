"""Reconstruct the checked pre-editor chapter by two exact text reversals."""
from hashlib import sha256
from pathlib import Path

root = Path(__file__).resolve().parents[1]
source = root / 'research/reading/distillation-drafts/learning-from-a-teacher.md'
target = root / 'research/reading/distillation-lab-chapter-v1.md'
raw = source.read_bytes()
assert sha256(raw).hexdigest() == '29df874b2b09a4c2df96ceeabcb4bd7d14d948043db70e02d578c2fbe7b37bc1'
text = raw.decode('utf-8')
changes = [
    ('- 概率接口还给出其他候选的概率，告诉我们“列公式”“做练习”等选项在这个前缀下各自有多大概率。',
     '- 概率接口还给出其他候选的概率，告诉我们“列公式”“做练习”等选项在这个前缀下占多少质量。'),
    ('1. 把全部概率放在众数这一条序列上（点质量），替代教师的整个分布。',
     '1. 用一个众数的点质量替代教师的整个分布。'),
]
for new, old in changes:
    assert text.count(new) == 1
    text = text.replace(new, old)
original = text.encode('utf-8')
expected = 'aeb2a79959632c5c9ed7cfd077418dceb3a83b6b9454c2f95c3992eaa361c9ae'
assert sha256(original).hexdigest() == expected
if target.exists():
    assert target.read_bytes() == original
else:
    target.write_bytes(original)
print('Archived exact original chapter: ' + expected)
