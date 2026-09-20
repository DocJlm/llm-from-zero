"""Record actual readings and copy only selected already-pinned author sources."""
from pathlib import Path
from hashlib import sha256
from datetime import datetime, timezone
import json

ROOT=Path(__file__).resolve().parents[1]
PAPER=ROOT/'.references/trust-region-primary/trpo-v5'

def rec(p):
    b=p.read_bytes()
    return {'path':p.relative_to(ROOT).as_posix(),'sha256':sha256(b).hexdigest(),'bytes':len(b)}

def main():
    observations=[
        ('摘要/§1/§2开头','明确理论保证与实际近似分开；理论起点有限状态动作、无限折扣MDP，历史背景不是当代LLM结论。'),
        ('§2/§3开头，式1–6','性能差恒等式用新策略占据，surrogate用旧占据；ρ未归一化、总量1/(1−γ)。旧点函数值与梯度一致不保证任意步长。'),
        ('Theorem 1/Algorithm 1/§4，式7–11','α为全状态max TV，ε=max|Aold|；C=4εγ/(1−γ)²，精确下界在旧点相切。max KL约束是后续替代，不是已证明同一算法。'),
        ('§4–5.2/Figure 1，式12–14','平均KL替max明写heuristic；normalized occupancy与常数1/(1−γ)应分开。single path、vine、支持集与旧状态占比。'),
        ('§5.2–7，式15–16','vine自归一化比率估计与MC误差；解析KL Hessian积分动作而经验score外积采样动作；作者列出三层理论到工程近似。'),
        ('§7–8.1/Figures 2–3，式17–18','线性surrogate/二次KL得到自然梯度，l2约束只是另一几何。机器人模型图和Gaussian/categorical网络图全部看过。'),
        ('§8.1–8.2/Figure 4','五种子、maxKL只在cart-pole可行；natural梯度步长按最终性能选。正文Walker18维与表2的20维不同，不能替其消解。曲线另185dpi读。'),
        ('§8.2–9/Table 1/致谢/参考条目前半','Atari7游戏每方法仅一次，无误差统计；500迭代约30h/16核是作者历史条件。表1逐格已读，非全部胜出。'),
        ('参考文献余部','逐条读取参考书目；未把Kakade/Pollard/Owen等链接计为论文全文已读。'),
        ('Appendix A，式19–27','reward+γVnext−V望远镜恒等式；共同初态和动力学；差只在状态采样策略，coupling为证明工具而非执行两策略。'),
        ('Appendix A，式28–40','Abar≤2αε，首次不一致概率≤1−(1−α)^t，推到4αε因子。式32中间项与式39引用编号不宜照抄，按证明重建正确链。'),
        ('Appendix A/B，式41–49','式41首个等号应按三角不等式处理；双几何和得到改进界。G=(I−γP)逆、Δ=Pnew−Pold，矩阵列随机约定。'),
        ('Appendix B/C，式50–55','式50中间行符号反向，采用new−old一致定义。||Δ||1一般≤2α非等号；余项保留外层γ及γvΔ。'),
        ('Appendix C/C.1，式56–57','CG仅需Fv，β=sqrt(2δ/(sᵀFs))只满足二次近似，回溯须检查真实非线性surrogate与KL。JᵀMJ仅在old=current基点二阶项消失。'),
        ('Appendix C.1/D/E/Table 2','作者10CG、10%状态子采样为历史配方；Gaussian学logσ，Atari分解categorical。表2全部读；Walker路径计数与steps/iter不一致保留。'),
        ('Appendix E/F/Table 3/Figure 5','Atari vine400K/SP100K步每迭代、500次、γ.99、δ.01；七图cost负reward。另150dpi看图，未抽取曲线点作新数据。'),
    ]
    pages=[]
    for i,(scope,observation) in enumerate(observations,1):
        artifacts=[rec(PAPER/f'page-{i:03}.txt'),rec(PAPER/f'page-{i:03}.png')]
        if i in (7,16):artifacts.append(rec(PAPER/f'detail-{i:02}.png'))
        pages.append({'physical_page':i,'reader':'/root/olmo_lab_review/llama2_appendix','status':'full_text_and_visual_read','scope':scope,'observation':observation,'artifacts':artifacts})
    sourcebase=ROOT/'.references/gae-primary/code'
    commit='50cdfdf375e69d86e3db6eb2ad0218ea6aebf371'
    chosen=[(f'modular_rl-{commit}/modular_rl/trpo.py','trpo.py',[[1,155]],'full_file_read'),(f'modular_rl-{commit}/modular_rl/core.py','core.py',[[185,312]],'range_read'),('author-trpo-gae-writeup-db87deed55ef0eff268b09218c3ce03e16be5ace.md','author-writeup.md',None,'full_writeup_read')]
    codepath=ROOT/'.references/trust-region-primary/code';codepath.mkdir(exist_ok=False)
    code=[]
    for original,name,lines,status in chosen:
        src=sourcebase/original;dest=codepath/name
        with dest.open('xb') as f:f.write(src.read_bytes())
        code.append(dict(rec(dest),copied_from=rec(src),read_lines=lines,status=status,upstream_commit=commit))
    blog=ROOT/'.references/trust-region-primary/blog'
    blogrecord={'author':'John Schulman','page_url':'http://joschu.net/blog/kl-approx.html','displayed_date':'2020/03/07','status':'full_raw_html_body_read','scope':'全部正文/全部公式/两表/12行Python代码；主页正文作作者站点身份确认','observation':'q采样下r=p/q；k1/k3无偏需支持集条件，k2仅局部二阶近似。全局凸性与示例反向truekl边界已辨认。未执行1000万次torch采样。','artifacts':[rec(blog/name) for name in ['fetch-0.html','body-extracted.txt','body-extracted-v2.txt','author-homepage.html']],'extraction_note':'第一版HTMLParser受上游自闭合script标签影响只导出96bytes导航，未用作全文证据；保留失败派生物。v2从body范围提取6258bytes；实际全文首先读取16730bytes原始HTML。'}
    ledger={'schema':'trust-region-primary-reading-v1','date':'2026-09-20','paper_version':'1502.05477v5','paper_pdf':rec(PAPER/'source.pdf'),'pages':pages,'blog':blogrecord,'code':code,'counts':{'paper_full_text_pages':16,'paper_visual_pages':16,'extra_high_resolution_pages':2,'author_code_full_files':1,'author_code_partial_files':1,'author_writeup_full':1},'incidental_locator_read':'misc_utils.py被首次定位时完整展开，但与本题CG函数无关；不作为本次实质代码阅读或结论依据，不复制、不扩审。','limits':['未观看原项目视频、未读引用文献全文。','作者2016后续实现身份明确，但不确认对应2015原文训练。','无上游执行、安装、模型、RL训练。']}
    out=ROOT/'research/reading/trust-region-primary-reading-ledger.json'
    with out.open('x',encoding='utf8',newline='\n') as f:json.dump(ledger,f,ensure_ascii=False,indent=2);f.write('\n')
    print(json.dumps({'pages':len(pages),'code_files':len(code),'ledger_sha256':sha256(out.read_bytes()).hexdigest()}))

if __name__=='__main__':main()
