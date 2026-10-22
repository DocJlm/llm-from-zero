from pathlib import Path
import hashlib,json,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
sys.path.insert(0,str(R/'.references/indexpool-lab-v1/plot-deps'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
source=R/'labs/133-index-pool/training-run-v1/summary.json';s=json.loads(source.read_bytes())
font=FontProperties(fname='C:/Windows/Fonts/msyh.ttc')
plt.rcParams.update({'axes.unicode_minus':False,'font.size':10,'svg.fonttype':'path','axes.spines.top':False,'axes.spines.right':False})
colors=['#2563a5','#17846b','#9a4d9b']
fig,axes=plt.subplots(1,3,figsize=(14.4,5.2),gridspec_kw={'width_ratios':[1.2,1,1]})
fig.patch.set_facecolor('#fafaf7')
for ax in axes:
 ax.set_facecolor('#fafaf7');ax.grid(axis='y',color='#d7dcdf',linewidth=.6);ax.set_axisbelow(True)
for run,color in zip(s['runs'],colors):
 axes[0].plot([r['step'] for r in run['validation']],[r['mean_KL'] for r in run['validation']],
              marker='o',color=color,label='seed '+str(run['seed']),linewidth=1.8)
axes[0].set_title('验证集：越训越久未必更好',fontproperties=font,fontsize=12,pad=12)
axes[0].set_xlabel('训练更新步',fontproperties=font);axes[0].set_ylabel('平均组概率 KL（越低越好）',fontproperties=font)
axes[0].set_xticks([256,512,768,1024]);axes[0].legend(frameon=False,fontsize=9)
labels=['原位置\n直接top8','均匀池','种子133','种子134','种子135']
barcolors=['#313c44','#aab4bc']+colors
series=[
 [1.,s['uniform_pool_test']['mean_top8_recall']]+[r['test']['mean_top8_recall'] for r in s['runs']],
 [s['direct_raw_top8_test']['mean_teacher_mass'],s['uniform_pool_test']['mean_teacher_mass']]+[r['test']['mean_teacher_mass'] for r in s['runs']]
]
for ax,values,title in zip(axes[1:],series,['测试集：找回教师top8的比例','测试集：覆盖教师概率质量']):
 ax.bar(range(5),values,color=barcolors,width=.65)
 ax.set_ylim(0,1.12);ax.set_yticks([0,.25,.5,.75,1.])
 ax.set_xticks(range(5),labels,fontproperties=font,fontsize=9)
 ax.set_title(title,fontproperties=font,fontsize=12,pad=12)
 for i,value in enumerate(values):ax.text(i,value+.025,f'{value:.3f}',ha='center',fontsize=9)
fig.suptitle('原创 IndexPool 小实验：学习门没有稳定优于均匀池',fontproperties=font,fontsize=17,x=.04,ha='left',y=.98)
fig.text(.04,.055,'512条合成序列，按序列分384 / 64 / 64；三个种子均由验证集选第256步。柱高来自同一测试集。',fontproperties=font,fontsize=10)
fig.text(.04,.015,'随机键上的教学实验；不是GLM权重、语言模型任务分数或GPU性能。曲线只连接四个真实验证点。',fontproperties=font,fontsize=9,color='#505c66')
fig.subplots_adjust(left=.055,right=.985,top=.80,bottom=.24,wspace=.30)
target=R/'labs/133-index-pool/figures';target.mkdir(exist_ok=False)
for suffix in ['svg','png']:fig.savefig(target/f'gate-results.{suffix}',dpi=144,facecolor=fig.get_facecolor())
plt.close(fig)
record={'source':source.relative_to(R).as_posix(),'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
 'plotted_validation_points':12,'test_bars':10,'synthetic_or_interpolated_observations_added':0,
 'outputs':[{'path':p.relative_to(R).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted(target.iterdir())]}
(D/'figure-provenance.json').write_bytes((json.dumps(record,ensure_ascii=False,indent=2)+'\n').encode())
print(json.dumps(record,ensure_ascii=False))
