from pathlib import Path
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;O=R/'research/minimax01-formal-v1'
for name in ['pw.py','browser-start.js','browser-reading.js','browser-download.js','check-http.py']:
 s=(O/name).read_text(encoding='utf8')
 for a,b in [('minimax01formal','minimaxm1formal'),('minimax01-formal','minimax-m1-formal'),('4199','4200'),('136-lightning-state','137-cispo-weights'),('lightning-state-v2.zip','cispo-weights-v2.zip'),('Lab136','Lab137'),('paper-minimax01','paper-minimax-m1-cispo'),('长窗口为什么还会找错答案','一次更新之后'),('/papers/minimax01','/papers/minimax-m1-cispo'),('/models/minimax01','/models/minimax-m1'),('/labs/lightning-state','/labs/cispo-weights')]:s=s.replace(a,b)
 if name=='check-http.py':
  s=s.replace("'course/09-modern-architectures/linear-attention-and-state','course/09-modern-architectures/hybrid-attention'","'course/11-reinforcement/ppo-clipping','course/11-reinforcement/group-relative-objectives','models/minimax01'")
  s=s.replace("'labs/lightning-state'","'labs/cispo-weights'").replace("'papers/minimax01'","'papers/minimax-m1-cispo'").replace("'models/minimax01' if", "'models/minimax-m1' if").replace("else 'models/minimax01'", "else 'models/minimax-m1'").replace("'checksums_verified':12","'checksums_verified':24")
 p=D/name;assert not p.exists();p.write_text(s,encoding='utf8')
(R/'output/playwright/minimax-m1-formal/v1').mkdir(parents=True,exist_ok=True)
print('prepared five wrappers/scripts')
