"""Explain the 3+1 evaluation denominator using a saved, fixed-model probe."""
from pathlib import Path
import hashlib
import json
import math

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties

ROOT=Path(__file__).resolve().parents[1]
source=ROOT/'research/reading/torch-optimization-run-20260919/report.json'
report=json.loads(source.read_text(encoding='utf-8'))
assert report['metadata']['script_sha256']==hashlib.sha256((ROOT/'labs/15-batches-loss-optimization/batches_loss_optimization.py').read_bytes()).hexdigest()
b=report['batches']
assert b['parameters_updated'] is False and b['fixed_prediction']=='2*x'
records=b['data']
ids=[r[0] for r in records]
errors=[(2*x-y)**2 for _,x,y in records]
counts=[len(g['ids']) for g in b['batches']]
assert counts==[3,1] and errors==[1,1,0,1]
correct=[1/len(records)]*len(records)
per_group={ident:1/(len(counts)*len(g['ids'])) for g in b['batches'] for ident in g['ids']}
incorrect=[per_group[ident] for ident in ids]
assert math.isclose(sum(correct),1) and math.isclose(sum(incorrect),1)
correct_mse=math.fsum(a*e for a,e in zip(correct,errors))
incorrect_mse=math.fsum(a*e for a,e in zip(incorrect,errors))
assert math.isclose(correct_mse,b['weighted_mean']) and math.isclose(incorrect_mse,b['wrong_mean_of_batch_means'])
font=FontProperties(fname='C:/Windows/Fonts/msyh.ttc')
plt.rcParams.update({'font.family':font.get_name(),'font.size':14,'axes.unicode_minus':False,
                     'axes.spines.top':False,'axes.spines.right':False,'svg.fonttype':'path'})
fig,ax=plt.subplots(figsize=(8.4,5.8),layout='constrained')
fig.set_facecolor('#faf8f3'); ax.set_facecolor('#faf8f3')
ys=list(range(4))
ax.barh([y-.16 for y in ys],correct,.28,color='#34728a',label='每条记录等权')
ax.barh([y+.16 for y in ys],incorrect,.28,color='#b25b36',label='两批均值再平均')
for y,a,c in zip(ys,correct,incorrect):
    ax.text(a+.012,y-.16,'1/4',va='center',color='#285e70',fontsize=13)
    ax.text(c+.012,y+.16,'1/6' if y<3 else '1/2',va='center',color='#914326',fontsize=13)
ax.set_yticks(ys,['t1','t2','t3','t4\n单独一批'])
ax.invert_yaxis()
ax.set_xlim(0,.7)
ax.set_xticks([0,.125,.25,.375,.5],['0','1/8','1/4','3/8','1/2'])
ax.set_xlabel('一条记录在最终平均数中占的份额',labelpad=10)
ax.set_title('最后一小批，不能当作另一半数据',loc='left',fontsize=20,pad=20)
ax.grid(axis='x',alpha=.16);ax.set_axisbelow(True)
ax.legend(loc='upper right',framealpha=.95,fontsize=12)
out=ROOT/'docs/public/images/neural-networks'
out.mkdir(parents=True,exist_ok=True)
for extension in ['png','svg']:
    fig.savefig(out/f'batch-averages.{extension}',dpi=180)
plt.close(fig)
print(json.dumps({'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
                  'sample_weights_correct':correct,'sample_weights_incorrect':incorrect,
                  'fixed_model_MSE':correct_mse,'incorrect_mean':incorrect_mse,
                  'parameters_updated':False},ensure_ascii=False))
