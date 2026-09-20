"""Publishable plot of a predeclared function, never a measured training curve."""
from pathlib import Path
from hashlib import sha256
import csv
import json
import math
import argparse
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser()
parser.add_argument('--suffix',default='')
args=parser.parse_args()
if args.suffix and (not args.suffix.startswith('-') or not args.suffix[1:].isalnum()):
    raise ValueError('suffix must be a hyphen plus letters/digits')
folder=ROOT/'labs/41-architecture-scaling/runs/2026-09-20-cpu-v1'
report=folder/'report.json'
assert sha256(report.read_bytes()).hexdigest()=='8e7a72e2d81e287bc058d84a3ce6c789209d951271fb5b3665a0f54ade63fa36'
r=json.loads(report.read_text(encoding='utf-8'))
with (folder/'surface.csv').open(encoding='utf-8') as f:
    rows=[{k:float(v) for k,v in row.items()} for row in csv.DictReader(f)]
assert rows==r['surface']['grid'] and len(rows)==601
for row in rows:
    assert math.isclose(6*row['N']*row['D'],6e16,rel_tol=1e-12)
    assert math.isclose(row['loss'],1+4000/math.sqrt(row['N'])+8000/math.sqrt(row['D']),rel_tol=1e-12)
font=FontProperties(fname='C:/Windows/Fonts/msyh.ttc')
plt.rcParams.update({'font.family':font.get_name(),'font.size':12,'axes.unicode_minus':False,'svg.fonttype':'path'})
fig,ax=plt.subplots(figsize=(8.6,5.8))
fig.subplots_adjust(left=.12,right=.94,top=.70,bottom=.21)
fig.text(.07,.93,'同一笔预算，要在参数和数据之间分配',size=17,weight='bold',color='#172b4d')
fig.text(.07,.855,r'预设函数 · 固定 $C = 6\times10^{16}$ FLOPs · 601 个函数取值，非训练实测',size=10.5,color='#586776')
x=[row['N']/1e6 for row in rows]
ax.plot(x,[row['loss'] for row in rows],color='#277c9c',lw=2.5)
minimum=r['surface']['optimum']
ax.scatter([50],[minimum['loss']],s=65,color='#c57535',zorder=4)
ax.annotate('解析最优：50M 参数 / 200M tokens\n函数值约 2.13137',xy=(50,minimum['loss']),xytext=(110,3.5),
            arrowprops={'arrowstyle':'->','color':'#886b55'},fontsize=11,color='#5c452f')
ax.axvline(50,color='#c57535',ls=':',lw=1,alpha=.65)
ax.set_xscale('log');ax.set_xlim(1,1000);ax.set_ylim(1.9,5.3)
ax.set_xticks([1,10,50,100,1000],['1','10','50','100','1000'])
ax.minorticks_off()
ax.set_xlabel('参数量 N（百万，对数坐标）',labelpad=8)
ax.set_ylabel('预设函数值')
ax.spines[['top','right']].set_visible(False)
ax.grid(color='#e6ebef',lw=.7);ax.set_axisbelow(True)
fig.text(.07,.09,r'$L = 1 + 4 / \sqrt{N / 10^6} + 8 / \sqrt{D / 10^6}$，预算约束为 $ND = 10^{16}$。',size=10,color='#586776')
fig.text(.07,.04,'增大参数量会压缩可用 token 预算；这张图只演示约束，不预测真实模型质量。',size=10,color='#586776')
out=ROOT/'docs/public/images/architecture-scaling'
out.mkdir(parents=True,exist_ok=True)
outputs=[]
for ext in ('svg','png'):
    path=out/f'fixed-compute{args.suffix}.{ext}'
    assert not path.exists(),path
    fig.savefig(path,dpi=180,facecolor='white',metadata={'Title':'Predeclared scaling function, not measured training'})
    outputs.append({'path':path.relative_to(ROOT).as_posix(),'sha256':sha256(path.read_bytes()).hexdigest()})
plt.close(fig)
provenance={'date':'2026-09-20','scope':'601 predeclared function evaluations, not training results',
            'sources':[{'path':p.relative_to(ROOT).as_posix(),'sha256':sha256(p.read_bytes()).hexdigest()} for p in (report,folder/'surface.csv')],
            'script_sha256':sha256(Path(__file__).read_bytes()).hexdigest(),'outputs':outputs}
with (ROOT/f'research/architecture-scaling-plot-provenance{args.suffix}.json').open('x',encoding='utf-8') as f:
    json.dump(provenance,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(provenance,ensure_ascii=False,indent=2))
