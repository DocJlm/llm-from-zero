"""Plot computed teaching fixtures, explicitly not model measurements."""
from pathlib import Path
import json
import hashlib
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
source=ROOT/'labs/42-gemini-evaluation/results/reference-v3.json'
raw=source.read_bytes()
digest=hashlib.sha256(raw).hexdigest()
assert digest=='e6e63916cb3848d8804ea413f73126fb264ed08bb2d21a751ba875a24d8a7a4b'
r=json.loads(raw)
font=FontProperties(fname='C:/Windows/Fonts/msyh.ttc')
plt.rcParams.update({'font.family':font.get_name(),'font.size':12,'axes.unicode_minus':False,'svg.fonttype':'path'})
out=ROOT/'docs/public/images/gemini'
out.mkdir(parents=True,exist_ok=True)
outputs=[]
for name in ('aggregation','routing'):
    for ext in ('svg','png'):
        assert not (out/f'{name}{args.suffix}.{ext}').exists()

def save(fig,name):
    for ext in ('svg','png'):
        p=out/f'{name}{args.suffix}.{ext}'
        fig.savefig(p,dpi=180,facecolor='white',metadata={'Title':'Original constructed evaluation data; no model measurements'})
        outputs.append(dict(path=p.relative_to(ROOT).as_posix(),sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
    plt.close(fig)

def style(ax):
    ax.spines[['top','right']].set_visible(False)
    ax.spines[['bottom','left']].set_color('#bac5cd')
    ax.set_axisbelow(True)
    ax.grid(axis='x',color='#e6ebef')
    ax.set_xlim(0,1)
    ax.set_xticks([0,.25,.5,.75,1])

fig,ax=plt.subplots(figsize=(8,5.2))
fig.subplots_adjust(left=.40,right=.94,top=.69,bottom=.22)
fig.text(.07,.92,'同一份记录，可以算出四个不同指标',size=17,weight='bold',color='#172b4d')
fig.text(.07,.835,'教学构造数据 · 4 道任务 × 每题 3 次 · 非模型实测',size=11,color='#586776')
p=r['partial']
labels=['平均单次部分分','每题最高部分分的均值','单次完整成功比例','至少一次完整成功的任务比例']
values=[p['mean_single_attempt_score'],p['oracle_best_partial_score'],p['mean_single_attempt_full_success'],p['tasks_with_any_full_success']]
ax.barh(range(4),values,color=['#2c7a9b','#d7813f','#2c7a9b','#d7813f'],height=.55)
ax.set_yticks(range(4),labels);ax.invert_yaxis();style(ax)
for i,v in enumerate(values):ax.text(v+.025,i,f'{v:.3f}',va='center',size=12)
ax.set_xlabel('对应统计量的值')
fig.text(.07,.07,'最高部分分需要知道各次得分；它不保证上线时能选中最好答案。',size=10,color='#586776')
save(fig,'aggregation')

fig,axes=plt.subplots(2,1,figsize=(7.7,6.8),sharex=True)
fig.subplots_adjust(left=.28,right=.94,top=.78,bottom=.19,hspace=.40)
fig.text(.10,.935,'验证例上选出的阈值，仍会在新例子上出错',size=16,weight='bold',color='#172b4d')
fig.text(.10,.865,'教学构造答案 · 阈值只由验证例选择 · 非模型实测',size=11,color='#586776')
for ax,key,title in zip(axes,['validation','test'],['验证例：8 道','测试例：4 道，阈值已冻结']):
    row=r[key]
    vals=[row['greedy_accuracy'],row['consensus_accuracy'],row['routed_accuracy']]
    ax.barh(range(3),vals,color=['#7c8b99','#7c8b99','#2c7a9b'],height=.54)
    ax.set_yticks(range(3),['贪心','共识','阈值 0.75 路由']);ax.invert_yaxis();style(ax)
    ax.set_title(title,loc='left',size=12,pad=10)
    for i,v in enumerate(vals):ax.text(v+.02,i,f'{round(v*row["count"])}/{row["count"]}',va='center',size=11)
axes[1].set_xlabel('该组构造例子的正确比例')
fig.text(.10,.08,'两组样例不同；图用于检查方法，不能推断真实模型泛化幅度。',size=10,color='#586776')
save(fig,'routing')
record=dict(source=source.relative_to(ROOT).as_posix(),sha256=digest,
            scope='Ten statistics computed on authored fixtures: four partial-score aggregates and three decision accuracies on each of two designed splits. No training, API, model-generated candidates, or fake empirical curve.',outputs=outputs)
dest=ROOT/f'research/gemini-evaluation-plot-provenance{args.suffix}.json'
with dest.open('x',encoding='utf-8') as f:json.dump(record,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(record,ensure_ascii=False))
