"""Reflow only the equations observed to overflow the first mobile pass."""
from pathlib import Path
import json
import re

root=Path(__file__).resolve().parents[1]
rows=json.loads((root/'research/llama-topic-browser-pass1.json').read_text(encoding='utf-8'))
def norm(s):return re.sub(r'\s+',' ',s).strip()
special={
    'models/llama-4':[
        (r'\operatorname{allow}(q,k)',r'''\begin{gathered}
b(p)=\left\lfloor p/C\right\rfloor,\\
\operatorname{allow}(q,k)=(k\le q)\land(b(k)=b(q)).
\end{gathered}'''),
    ],
    'papers/llama-1':[
        ('E=1000',r'''\begin{aligned}
E&=1000\ \mathrm{h}\times0.4\ \mathrm{kW}\times1.1\\
 &=440\ \mathrm{kWh}.
\end{aligned}'''),
    ],
    'papers/llama-2':[
        (r'J(\theta)',r'''\begin{gathered}
J(\theta)=\mathbb E_x[\bar R_\theta(x)-\beta K_\theta(x)],\\
\bar R_\theta(x)=\mathbb E_{y\sim\pi_\theta(\cdot\mid x)}\widetilde R(x,y),\\
K_\theta(x)=D_{\rm KL}(\pi_\theta^x\Vert\pi_0^x).
\end{gathered}'''),
        (r'D_{\rm KL}',r'''\begin{aligned}
D_{\rm KL}(\pi_\theta\Vert\pi_0)
&=\mathbb E_{y\sim\pi_\theta}\left[
\log\frac{\pi_\theta(y\mid x)}{\pi_0(y\mid x)}\right].
\end{aligned}'''),
        (r'L_{\rm clip}',r'''\begin{gathered}
\rho_t=\frac{\pi_\theta(a_t\mid s_t)}{\pi_{\rm old}(a_t\mid s_t)},\\
c_t=\operatorname{clip}(\rho_t,1-\epsilon,1+\epsilon),\\
L_{\rm clip}=\mathbb E_t[\min(\rho_t A_t,c_t A_t)].
\end{gathered}'''),
    ],
    'papers/code-llama':[
        (r'\operatorname{PPL}',r'''\begin{gathered}
\bar L=-\frac1N\sum_{t=1}^{N}\log p_\theta(x_t\mid x_{<t}),\\
\operatorname{PPL}=\exp(\bar L).
\end{gathered}'''),
    ],
    'papers/llama-3':[
        (r'M_{\rm KV}',r'''\begin{aligned}
M_{\rm KV}&=(2\times32\times1\times131072)\\
&\quad\times(8\times128\times2)\\
&=17\,179\,869\,184\ \text{bytes}\\
&=16\ \text{GiB}.
\end{aligned}'''),
        (r'\text{长上下文token占比}',r'''\begin{aligned}
\text{长上下文token占比}
&\approx\frac{0.0011\times38135.6}{846.1}\\
&\approx4.96\%.
\end{aligned}'''),
    ],
    'labs/llama-routing':[
        (r'M_{\rm retained}',r'''\begin{aligned}
M_{\rm retained}
&\le2BH_{kv}d_hb\\
&\quad\times\bigl[L_gT+L_c\min(T,C)\bigr].
\end{aligned}'''),
    ],
}
changes=[]
for row in rows:
    name=row['url'].removeprefix('/llm-from-zero/zh-cn/').removesuffix('.html')
    file=root/'docs/zh-cn'/f'{name}.md'
    raw=file.read_text(encoding='utf-8')
    expected={norm(w['text']) for w in row['wideMath']}
    used=[]
    def replace(m):
        formula=m[1].strip()
        if norm(formula) not in expected:return m[0]
        used.append(norm(formula))
        for start,result in special.get(name,[]):
            if formula.startswith(start):return '$$\n'+result+'\n$$'
        assert r'\qquad' in formula,(name,formula)
        return '$$\n\\begin{gathered}\n'+formula.replace(r'\qquad',r'\\')+'\n\\end{gathered}\n$$'
    result=re.sub(r'\$\$([\s\S]*?)\$\$',replace,raw)
    assert len(used)==len(expected),(name,len(used),len(expected))
    if name=='models/llama-4':
        result=result.replace('取$C=3$：位置2能看', '这里$b(p)$是位置$p$所属的块编号。取$C=3$：位置2能看',1)
    if name=='papers/llama-2':
        result=result.replace('$\\widetilde R$是处理后的奖励', '$\\pi_\\theta^x$和$\\pi_0^x$分别简写给定同一上下文$x$的策略分布，$\\bar R_\\theta(x)$是该上下文下的平均奖励，$K_\\theta(x)$是对应的KL。$\\widetilde R$是处理后的奖励',1)
        result=result.replace('这里$a_t$是要生成的token', '这里$c_t$是裁剪后的概率比，$a_t$是要生成的token',1)
    if used:
        file.write_text(result,encoding='utf-8',newline='\n')
        changes.append({'file':file.relative_to(root).as_posix(),'reflowed_formulas':len(used)})
print(json.dumps(changes,ensure_ascii=False,indent=2))
