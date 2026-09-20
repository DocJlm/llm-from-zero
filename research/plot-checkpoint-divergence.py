"""Plot measured state-omission controls without turning them into a quality ranking."""
from pathlib import Path
import hashlib
import json
import math

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties

ROOT = Path(__file__).resolve().parents[1]
source = ROOT / 'research/reading/torch-checkpoints-run-20260919/report.json'
r = json.loads(source.read_text(encoding='utf-8'))
assert r['metadata']['script_sha256'] == hashlib.sha256(
    (ROOT / 'labs/16-validation-checkpoints/validation_checkpoints.py').read_bytes()).hexdigest()
assert r['continuous'] == r['resumed']

def flatten(value):
    if isinstance(value, list):
        return [x for item in value for x in flatten(item)]
    return [value]

def distance(left, right):
    assert left.keys() == right.keys()
    return max(abs(a-b) for key in left
               for a, b in zip(flatten(left[key]), flatten(right[key])))

reference = {row['step']: row['after'] for row in r['continuous']}
curves = {}
for name, item in r['omitted_state_controls'].items():
    curves[name] = [distance(row['after'], reference[row['step']])
                    for row in item['history']]
    assert len(curves[name]) == 3
    assert math.isclose(curves[name][-1], item['max_final_parameter_difference'], abs_tol=1e-15)
assert curves['scheduler'][0] == 0 and curves['scheduler'][1] > 0

font = FontProperties(fname='C:/Windows/Fonts/msyh.ttc')
plt.rcParams.update({'font.family': font.get_name(), 'font.size': 12,
                     'axes.unicode_minus': False, 'axes.spines.top': False,
                     'axes.spines.right': False, 'svg.fonttype': 'path'})
fig, axes = plt.subplots(2, 2, figsize=(9, 7), sharex=True, sharey=True,
                         layout='constrained')
fig.set_facecolor('#faf8f3')
labels = {'optimizer': '漏掉动量', 'scheduler': '漏掉调度器计数',
          'rng': '漏掉全局随机状态', 'cursor': '把数据游标重置为 0'}
for ax, (name, values) in zip(axes.flat, curves.items()):
    ax.set_facecolor('#faf8f3')
    ax.plot([3, 4, 5, 6], [0, *values], 'o-', color='#ac5934', lw=2,
            label='遗漏状态后的参数差')
    ax.plot([3, 4, 5, 6], [0]*4, '--', color='#34728a', lw=2,
            label='完整恢复：始终为 0')
    ax.set_title(labels[name], loc='left', fontsize=14)
    ax.set_xticks([3, 4, 5, 6])
    ax.set_ylim(-.004, .067)
    ax.grid(alpha=.16)
    ax.annotate(f'{values[-1]:.4f}', (6, values[-1]), xytext=(-5, 8),
                textcoords='offset points', ha='right', fontsize=11)
axes[0, 0].set_ylabel('相对连续训练的\n最大参数绝对差')
axes[1, 0].set_ylabel('相对连续训练的\n最大参数绝对差')
for ax in axes[1]:
    ax.set_xlabel('已完成的更新步数（第 3 步保存）')
axes[1, 1].legend(loc='upper left', fontsize=10, framealpha=.95)
fig.suptitle('权重已经恢复，下一步仍可能走偏', fontsize=20)
out = ROOT / 'docs/public/images/neural-networks'
out.mkdir(parents=True, exist_ok=True)
for ext in ['png', 'svg']:
    fig.savefig(out / f'checkpoint-divergence.{ext}', dpi=180)
plt.close(fig)
print(json.dumps({'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
                  'steps_after_resume': [4, 5, 6], 'maximum_parameter_difference': curves},
                 ensure_ascii=False))
