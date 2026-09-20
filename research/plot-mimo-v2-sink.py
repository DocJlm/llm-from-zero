"""Show three exact constructed softmax distributions, not a model measurement."""
from pathlib import Path
import hashlib
import json
import math
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties

ROOT = Path(__file__).resolve().parents[1]
source = ROOT/'research/reading/mimo-v2-lab19-run/report.json'
assert hashlib.sha256(source.read_bytes()).hexdigest() == '8931b91b4b822830f79489bd422caf319c426af084f0e216d5ff2140f9e997af'
r = json.loads(source.read_text(encoding='utf-8'))
rows = r['sink_sweep']
font = FontProperties(fname='C:/Windows/Fonts/msyh.ttc')
plt.rcParams.update({'font.family': font.get_name(), 'font.size': 13,
                     'axes.unicode_minus': False, 'axes.spines.top': False,
                     'axes.spines.right': False, 'svg.fonttype': 'path'})
fig, ax = plt.subplots(figsize=(7.2, 5.4))
fig.subplots_adjust(left=.16, right=.96, bottom=.28, top=.82)
fig.set_facecolor('#faf8f3'); ax.set_facecolor('#faf8f3')
labels = ['真实位置 A', '真实位置 B', '零值槽 sink']
colors = ['#357f94', '#79aeb4', '#dbc09b']
for y, row in enumerate(rows):
    weights = [*row['real_weights'], row['sink_weight']]
    assert math.isclose(sum(weights), 1)
    assert math.isclose(weights[0], 1/(2+math.exp(row['sink'])))
    start = 0
    for j, weight in enumerate(weights):
        ax.barh(y, weight, left=start, height=.48, color=colors[j],
                edgecolor='#faf8f3', label=labels[j] if y == 0 else None)
        if weight > .09:
            ax.text(start+weight/2, y, f'{weight:.3f}', ha='center', va='center',
                    fontsize=12, color='white' if j == 0 else '#14272c')
        start += weight
ax.set_yticks(range(3), ['sink = −2', 'sink = 0', 'sink = 2'])
ax.invert_yaxis(); ax.set_xlim(0, 1)
ax.set_xticks([0,.25,.5,.75,1]); ax.set_xlabel('三个槽位共同分配总计 1 的权重')
ax.set_title('不必把全部权重分给真实 token', loc='left', fontsize=18, pad=20)
ax.legend(loc='upper center', bbox_to_anchor=(.5, -.22), ncol=3, frameon=False, fontsize=11)
ax.set_ylim(2.6,-.6)
out = ROOT/'docs/public/images/mimo'
out.mkdir(parents=True, exist_ok=True)
for extension in ['png','svg']:
    fig.savefig(out/f'v2-sink.{extension}', dpi=180)
plt.close(fig)
print('Three constructed distributions plotted; source report SHA256 verified.')
