"""Draw a constructed routing example from the saved Lab14 report."""
from pathlib import Path
import hashlib
import json
import math

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties

ROOT = Path(__file__).resolve().parents[1]
source = ROOT/'research/reading/deepseek-mechanisms-run-20260919/report.json'
report = json.loads(source.read_text(encoding='utf-8'))
assert report['script_sha256'] == hashlib.sha256((ROOT/'labs/14-deepseek-mechanisms/mechanisms.py').read_bytes()).hexdigest()
r = report['routing']
raw = r['affinities'][0]
corrected = [s+b for s,b in zip(raw,r['bias'])]
chosen = sorted(range(4),key=lambda i: (-corrected[i],i))[:2]
assert chosen == r['indices_after'][0] == [2,1]
denominator = math.fsum(raw[i] for i in chosen)
weights = [r['route_scale']*raw[i]/denominator for i in chosen]
assert all(math.isclose(a,b,rel_tol=1e-14) for a,b in zip(weights,r['weights_after'][0]))
font = FontProperties(fname='C:/Windows/Fonts/msyh.ttc')
plt.rcParams.update({'font.family':font.get_name(),'font.size':14,'axes.unicode_minus':False,
                     'axes.spines.top':False,'axes.spines.right':False,'svg.fonttype':'path'})
fig, axes = plt.subplots(2,1,figsize=(8.4,8.3),layout='constrained',gridspec_kw={'height_ratios':[1.5,1]})
fig.set_facecolor('#faf8f3')
for ax in axes:
    ax.set_facecolor('#faf8f3')
    ax.grid(axis='x',alpha=.16,zorder=0)
    ax.set_axisbelow(True)
ax=axes[0]
ys=list(range(4))
ax.barh([y-.16 for y in ys],raw,height=.27,color='#34728a',label='原始分数 s')
ax.barh([y+.16 for y in ys],corrected,height=.27,color='#b25b36',label='选择分数 s + b')
for y,a,b in zip(ys,raw,corrected):
    ax.text(a+.017,y-.16,f'{a:.2f}',va='center',fontsize=12,color='#285e70')
    ax.text(b+.017,y+.16,f'{b:.2f}',va='center',fontsize=12,color='#914326')
ax.set_yticks(ys,[f'专家 {i}' + ('  ← 选中' if i in chosen else '') for i in ys])
ax.invert_yaxis()
ax.set_xlim(0,1.08)
ax.set_xticks([0,.25,.5,.75,1])
ax.set_xlabel('分数（人工构造，不是能力评测）')
ax.set_title('① 用修正后的分数，选专家 2 和 1',loc='left',fontsize=18,pad=16)
ax.legend(loc='lower right',framealpha=.95,fontsize=12)
ax=axes[1]
ax.barh([0,1],weights,height=.36,color='#55754f')
ax.set_yticks([0,1],[f'专家 {i}' for i in chosen])
ax.invert_yaxis()
for y,value in enumerate(weights):
    ax.text(value+.025,y,f'{value:.6f}',va='center',fontsize=13,color='#385635')
ax.set_xlim(0,1.83)
ax.set_xticks([0,.5,1,1.5])
ax.set_xlabel('混合系数（两项之和为 2.5）')
ax.set_title('② 回到原始分数 0.55、0.65 计算比例',loc='left',fontsize=18,pad=16)
out=ROOT/'docs/public/images/deepseek-v3'
out.mkdir(parents=True,exist_ok=True)
for extension in ['png','svg']:
    fig.savefig(out/f'routing-example.{extension}',dpi=180)
plt.close(fig)
print(json.dumps({'report_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
                  'selected':chosen,'weights':weights,'scope':'Constructed example; not a training or performance result'},ensure_ascii=False))
