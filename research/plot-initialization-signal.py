"""Plot the saved 21 initialization observations, never a training curve."""
from pathlib import Path
import hashlib
import json
import math

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties

ROOT = Path(__file__).resolve().parents[1]
report_path = ROOT/'research/reading/torch-modules-run-20260919/report.json'
report = json.loads(report_path.read_text(encoding='utf-8'))
assert report['metadata']['script_sha256'] == hashlib.sha256((ROOT/'labs/13-modules-and-training/modules_training.py').read_bytes()).hexdigest()
data = report['signals']
assert data['training_performed'] is False and data['depth'] == 6
assert data['same_input_and_weight_directions_across_scales'] is True
base = data['cases'][1]
for case in data['cases']:
    assert len(case['layers']) == 7
    for original, observed in zip(base['layers'],case['layers']):
        expected = original['second_moment']*case['scale']**(2*original['layer'])
        assert math.isclose(observed['second_moment'],expected,rel_tol=1e-12,abs_tol=1e-20)
    assert math.isclose(case['input_gradient_rms'],base['input_gradient_rms']*case['scale']**6,rel_tol=1e-12)
font = FontProperties(fname='C:/Windows/Fonts/msyh.ttc')
plt.rcParams.update({'font.family':font.get_name(),'font.size':14,'axes.unicode_minus':False,
                     'axes.spines.top':False,'axes.spines.right':False,'svg.fonttype':'path'})
fig, ax = plt.subplots(figsize=(8.4,5.8),layout='constrained')
fig.set_facecolor('#faf8f3')
ax.set_facecolor('#faf8f3')
colors = ['#2e7085','#55754f','#af4935']
for case,color in zip(data['cases'],colors):
    layers = [row['layer'] for row in case['layers']]
    moments = [row['second_moment'] for row in case['layers']]
    ax.plot(layers,moments,marker='o',linewidth=2.4,color=color,label=f"幅度 × {case['scale']:g}")
    label = f'{moments[-1]:.6g}'
    ax.annotate(label,(6,moments[-1]),xytext=(10,0),textcoords='offset points',color=color,
                va='center',fontsize=12)
ax.set_yscale('log')
ax.set_xlim(-.15,7.7)
ax.set_ylim(1e-8,2e4)
ax.set_xticks(range(7),['0\n输入','1','2','3','4','5','6'])
ax.set_xlabel('已经经过的 ReLU 层数',labelpad=10)
ax.set_ylabel('所有元素的平方平均值（对数刻度）',labelpad=10)
ax.set_title('同样的六层，初始化幅度不同',loc='left',fontsize=20,pad=20)
ax.grid(axis='y',which='major',alpha=.18)
ax.legend(loc='lower left',frameon=True,facecolor='#faf8f3',framealpha=.95,fontsize=12)
out=ROOT/'docs/public/images/neural-networks'
out.mkdir(parents=True,exist_ok=True)
for suffix in ['png','svg']:
    fig.savefig(out/f'initialization-signal.{suffix}',dpi=180)
plt.close(fig)
print(json.dumps({'source_sha256':hashlib.sha256(report_path.read_bytes()).hexdigest(),
                  'observations':21,'output':'docs/public/images/neural-networks/initialization-signal.png',
                  'training_performed':False},ensure_ascii=False))
