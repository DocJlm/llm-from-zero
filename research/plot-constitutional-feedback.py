"""Original explanatory BCE curves; constructed probabilities, no measured model performance."""
import csv
import hashlib
import json
import math
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'docs/public/images/claude'
OUT.mkdir(parents=True,exist_ok=True)
font_manager.fontManager.addfont('C:/Windows/Fonts/msyh.ttc')
plt.rcParams.update({'font.family':'Microsoft YaHei','axes.unicode_minus':False,
                    'font.size':12,'svg.fonttype':'path'})
def loss(d,q):
    # Stable and avoids cancellation at the nearly certain correct hard target.
    return (1-q)*d + math.log1p(math.exp(-d)) if d>=0 else -q*d + math.log1p(math.exp(d))
targets = [(1.,'硬目标 1','#526578'),(.99,'软目标 0.99','#c17738'),(.6,'软目标 0.6','#087f82')]
rows = []
fig, ax = plt.subplots(figsize=(8,5.8),dpi=180)
fig.patch.set_facecolor('#fbfaf7'); ax.set_facecolor('#fbfaf7')
for q, label, color in targets:
    xs = [-2+i*.02 for i in range(401)]
    ys = [loss(x,q) for x in xs]
    ax.plot(xs,ys,label=label,color=color,linewidth=2.5,
            linestyle='--' if q==1 else '-')
    rows.extend({'gap':x,'target':q,'loss_nats':y} for x,y in zip(xs,ys))
    if q<1:
        optimum = math.log(q/(1-q))
        ax.scatter([optimum],[loss(optimum,q)],color=color,s=35,zorder=4)
        ax.annotate(f'最低点 d≈{optimum:.3f}',(optimum,loss(optimum,q)),
                    xytext=(.3,1.13) if q==.6 else (3.25,.44),textcoords='data',
                    color=color,fontsize=11,
                    arrowprops={'arrowstyle':'-','color':color,'lw':1.2})
ax.set(xlim=(-2,6),ylim=(0,2.65),xlabel='分数差 d = A 分数 − B 分数',ylabel='交叉熵损失（nat）')
ax.grid(axis='y',alpha=.17)
for side in ('top','right'): ax.spines[side].set_visible(False)
ax.legend(loc='upper center',ncol=3,frameon=False,bbox_to_anchor=(.5,1.11),fontsize=11)
fig.suptitle('改变目标，最低点也会改变',fontsize=19,x=.12,ha='left',y=.98)
fig.text(.12,.025,'按正文公式计算的教学曲线；不是 Claude 的训练或评测数据。',fontsize=10,color='#59626c')
fig.subplots_adjust(left=.12,right=.97,bottom=.16,top=.80)
for extension in ('png','svg'): fig.savefig(OUT/f'preference-loss.{extension}',facecolor=fig.get_facecolor())
table = ROOT/'research/reading/claude-constitutional-loss-curves.csv'
with table.open('w',encoding='utf-8',newline='') as stream:
    writer=csv.DictWriter(stream,fieldnames=['gap','target','loss_nats'])
    writer.writeheader(); writer.writerows(rows)
record={'type':'constructed mathematical illustration','formula':'softplus(d)-q*d',
        'targets':[1,.99,.6],'gap_interval':[-2,6],'points_per_curve':401,
        'csv_sha256':hashlib.sha256(table.read_bytes()).hexdigest(),
        'generator_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'finite_minima':[math.log(.99/.01),math.log(.6/.4)],
        'no_measured_model_outputs':True}
(ROOT/'research/reading/claude-constitutional-loss-figure.json').write_text(
    json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(record))
