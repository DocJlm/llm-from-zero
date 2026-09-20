"""Plot only the recorded whole-split evaluations from the Lab30 run."""
from pathlib import Path
import argparse
import csv
import hashlib
import json
import math
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--run', type=Path, default=ROOT/'labs/30-first-lm-training/outputs/formal-20260920')
    parser.add_argument('--output', type=Path, default=ROOT/'docs/public/images/training')
    parser.add_argument('--font', type=Path, default=Path('C:/Windows/Fonts/msyh.ttc'))
    args = parser.parse_args()
    source = args.run/'evaluation.csv'
    raw = source.read_bytes()
    source_sha = hashlib.sha256(raw).hexdigest()
    hashes = json.loads((args.run/'sha256.json').read_text(encoding='utf-8'))
    assert source_sha == hashes['evaluation.csv']
    rows = list(csv.DictReader(raw.decode('utf-8').splitlines()))
    groups = {split: [r for r in rows if r['split']==split] for split in ['train','validation']}
    assert set(r['split'] for r in rows) == set(groups)
    assert all([int(r['step']) for r in values] == list(range(0,201,20)) for values in groups.values())
    for row in rows:
        assert math.isclose(float(row['nll_sum'])/int(row['targets']),float(row['mean_nll']),rel_tol=1e-14)
    best = min(groups['validation'], key=lambda r:float(r['mean_nll']))
    last = {split:values[-1] for split,values in groups.items()}
    font = FontProperties(fname=str(args.font))
    family = font.get_name()
    plt.rcParams.update({'font.family':family,'font.size':13,'axes.unicode_minus':False,'svg.fonttype':'path'})
    fig,ax=plt.subplots(figsize=(7,5.8),dpi=170)
    fig.subplots_adjust(left=.13,right=.94,top=.80,bottom=.27)
    fig.text(.13,.94,'训练集越来越熟，验证集却开始变差',fontproperties=font,fontsize=18,weight='bold',color='#172b4d')
    fig.text(.13,.88,'原创中文语料 · 44,608 参数 · 固定 200 步 CPU 训练',fontproperties=font,fontsize=12,color='#5b6575')
    colors={'train':'#176b9a','validation':'#b44e12'}
    labels={'train':'训练集','validation':'验证集'}
    for split,values in groups.items():
        ax.plot([int(r['step']) for r in values],[float(r['mean_nll']) for r in values],
                marker='o',markersize=4.5,linewidth=2.5,color=colors[split],label=labels[split])
    bx,by=int(best['step']),float(best['mean_nll'])
    ax.scatter([bx],[by],s=90,facecolors='white',edgecolors=colors['validation'],linewidths=2,zorder=4)
    ax.annotate(f'验证最低：第 {bx} 步\nNLL = {by:.3f}',xy=(bx,by),xytext=(80,3.45),
                fontproperties=font,fontsize=12,color='#85400f',
                arrowprops={'arrowstyle':'->','color':'#b44e12','connectionstyle':'arc3,rad=.1'})
    ax.annotate(f'{float(last["validation"]["mean_nll"]):.3f}',xy=(200,float(last['validation']['mean_nll'])),
                xytext=(-6,13),textcoords='offset points',ha='right',color=colors['validation'],fontsize=12)
    ax.annotate(f'{float(last["train"]["mean_nll"]):.3f}',xy=(200,float(last['train']['mean_nll'])),
                xytext=(-6,12),textcoords='offset points',ha='right',color=colors['train'],fontsize=12)
    ax.set_xlim(-4,205)
    ax.set_ylim(0,6.35)
    ax.set_xticks([0,40,80,120,160,200])
    ax.set_xlabel('优化器更新步数',fontproperties=font,labelpad=10)
    ax.set_ylabel('平均负对数似然（越低越好）',fontproperties=font,labelpad=10)
    ax.spines[['top','right']].set_visible(False)
    ax.spines[['left','bottom']].set_color('#c4cbd4')
    ax.grid(axis='y',color='#e5e9ee',linewidth=.8)
    ax.set_axisbelow(True)
    ax.legend(prop=font,loc='center left',bbox_to_anchor=(0,.37),frameon=False)
    fig.text(.13,.09,'每20步评估完整划分；连线仅连接观测点。',fontproperties=font,fontsize=11,color='#566171')
    fig.text(.13,.045,'字符词表仅从训练集建立；验证集 20 / 194 个目标映射为 UNK。',fontproperties=font,fontsize=10,color='#566171')
    args.output.mkdir(parents=True,exist_ok=True)
    outputs=[]
    for suffix in ['svg','png']:
        path=args.output/f'first-lm-loss.{suffix}'
        fig.savefig(path,facecolor='white',metadata={'Title':'Lab30 recorded whole-split NLL'})
        outputs.append(str(path))
    plt.close(fig)
    provenance={'source':str(source.relative_to(ROOT)),'source_sha256':source_sha,
                'scope':'22 actual whole-split evaluations; no interpolation of unobserved outcomes, no test-set selection.',
                'best_validation_step':bx,'best_validation_mean_nll':by,'outputs':outputs}
    (ROOT/'research/first-lm-plot-provenance.json').write_text(json.dumps(provenance,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(provenance,ensure_ascii=False))


if __name__=='__main__':
    main()
