from pathlib import Path
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;O=R/'research/minimax-m1-formal-v1'
for name in ['browser-start.js','browser-reading.js','browser-download.js','browser-article.js','browser-links.js','browser-code.js','browser-visual-final.js','browser-final.js','check-http.py']:
 s=(O/name).read_text(encoding='utf8')
 replacements=[('minimax-m1-formal','minimax-m2-formal'),('4200','4201'),('137-cispo-weights','138-prefix-requests'),('cispo-weights-v2.zip','prefix-requests-v1.zip'),('Lab137','Lab138'),('paper-minimax-m1-cispo','paper-minimax-m2-forge'),('一次更新之后','任务跑得快'),('/papers/minimax-m1-cispo','/papers/minimax-m2-forge'),('/models/minimax-m1','/models/minimax-m2'),('/labs/cispo-weights','/labs/prefix-requests')]
 for a,b in replacements:s=s.replace(a,b)
 if name=='check-http.py':
  s=s.replace("'course/11-reinforcement/ppo-clipping','course/11-reinforcement/group-relative-objectives','models/minimax01'","'models/minimax-m1','papers/minimax-m1-cispo','labs/cispo-weights'")
  s=s.replace("'labs/cispo-weights' if p=='labs/' else 'papers/minimax-m1-cispo' if p=='papers/' else 'models/minimax-m1'","'labs/prefix-requests' if p in ['labs/','labs/cispo-weights'] else 'papers/minimax-m2-forge' if p in ['papers/','papers/minimax-m1-cispo'] else 'models/minimax-m2'")
  s=s.replace("'checksums_verified':24","'checksums_verified':28")
 p=D/name;assert not p.exists();p.write_text(s,encoding='utf8')
print('prepared browser helpers;article/code/visual checks will be inspected against actualDOM')
