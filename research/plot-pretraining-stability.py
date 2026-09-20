"""Figures from the frozen Lab39 report, no invented or smoothed observations."""
from pathlib import Path
import hashlib
import json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties

ROOT=Path(__file__).resolve().parents[1]
source=ROOT/'labs/39-pretraining-stability/outputs/cpu-two-backends-20260920/report.json'
raw=source.read_bytes();digest=hashlib.sha256(raw).hexdigest()
assert digest=='0adefdd2650314f5f1b638f13d02ca7d24658b1898027f0733d4b6bd6625df16'
report=json.loads(raw)
runs={r['run']:r for r in report['runs'] if r['backend']=='lab28-float64'}
font=FontProperties(fname='C:/Windows/Fonts/msyh.ttc')
plt.rcParams.update({'font.family':font.get_name(),'font.size':12,'axes.unicode_minus':False,'svg.fonttype':'path'})
out=ROOT/'docs/public/images/training';out.mkdir(exist_ok=True,parents=True)
outputs=[]

def style(ax):
    ax.spines[['top','right']].set_visible(False)
    ax.spines[['left','bottom']].set_color('#bbc5ce')
    ax.grid(axis='y',color='#e6ebef');ax.set_axisbelow(True)
    ax.set_ylabel('平均 NLL（nat）')

def save(fig,name):
    for ext in ['svg','png']:
        path=out/(name+'.'+ext)
        fig.savefig(path,dpi=180,facecolor='white',metadata={'Title':'Lab39 recorded CPU observations'})
        outputs.append(dict(path=path.relative_to(ROOT).as_posix(),sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
    plt.close(fig)

fig,ax=plt.subplots(figsize=(7,5.7));fig.subplots_adjust(left=.14,right=.95,top=.76,bottom=.24)
fig.text(.14,.93,'梯度裁剪后，参数仍可能迈出大步',size=17,color='#172b4d',weight='bold')
fig.text(.14,.865,'8528 参数 · float64 · 两组裁剪阈值均为 1',size=11,color='#526171')
for name,label,color in [('reference','峰值学习率 0.003','#176b9a'),('stress','峰值学习率 0.3','#b44e12')]:
    h=runs[name]['history'];assert len(h)==40
    assert all(e['relative_update_norm']>0 for e in h)
    ax.plot([e['step'] for e in h],[e['relative_update_norm'] for e in h],color=color,label=label,linewidth=2,marker='.',markersize=5)
style(ax);ax.set_yscale('log');ax.set_ylabel('相对参数更新（对数刻度）');ax.set_xlabel('优化器更新步数')
ax.set_xlim(1,40);ax.legend(frameon=False,fontsize=11,loc='upper right')
fig.text(.14,.11,'相对更新 = 参数差的 L2 范数 / 更新前参数的 L2 范数',size=10,color='#526171')
fig.text(.14,.055,'全部 40 步保留；这次两组均未出现 NaN 或 Inf。',size=10,color='#526171')
save(fig,'stability-updates')

fig,axes=plt.subplots(2,1,figsize=(7,8),sharex=True)
fig.subplots_adjust(left=.13,right=.95,top=.83,bottom=.18,hspace=.34)
fig.text(.13,.955,'继续训练时，新旧材料要一起检查',size=17,color='#172b4d',weight='bold')
fig.text(.13,.90,'同一 float64 起点 · 各 60 步 × 32 目标',size=11,color='#526171')
for ax,group,title in zip(axes,['old_development','new_development'],['旧域开发文档：学习笔记','新域开发文档：算式说明']):
    for name,label,color in [('new_only','只看新域','#b44e12'),('replay','一半重放','#176b9a')]:
        rows=runs[name]['evaluations'];assert [r['step'] for r in rows]==list(range(0,61,10))
        ax.plot([r['step'] for r in rows],[r[group]['mean_nll'] for r in rows],label=label,color=color,marker='o',linewidth=2)
    style(ax);ax.set_title(title,loc='left',size=12);ax.set_xlim(-1,62);ax.set_ylim(1.8,5.25)
axes[0].legend(frameon=False,ncol=2,loc='lower left',fontsize=11)
axes[1].set_xlabel('从共同起点继续训练的更新步数');axes[1].set_xticks(range(0,61,10))
fig.text(.13,.09,'每域固定 100 个目标；旧域含 1 个 UNK，新域没有。',size=10,color='#526171')
fig.text(.13,.045,'新域曝光：只看新域 1920，一半重放 960；不是算术正确率。',size=10,color='#526171')
save(fig,'continued-pretraining-loss')
evidence=dict(source=source.relative_to(ROOT).as_posix(),sha256=digest,
    scope='80 actual per-step float64 relative updates and 28 whole-development NLL points; 14 evaluations across two branches, each covering both domains. No smoothing, interpolation, test selection or GPU claim.',outputs=outputs)
with (ROOT/'research/pretraining-stability-plot-provenance.json').open('x',encoding='utf-8') as f:
    json.dump(evidence,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(evidence,ensure_ascii=False))
