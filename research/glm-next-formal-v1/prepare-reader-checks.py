from pathlib import Path
import json
D=Path(__file__).resolve().parent;old=D.parent/'glm5-formal-v1'
s=(old/'browser-model-final.js').read_text(encoding='utf-8').replace('glm5-formal/final','glm-next-formal/final-v2')
s=s.replace('const kind=',"await page.goto('__URL__');\n const kind=",1)
for kind,folder,name in [('model','models','glm51-glm52'),('paper','papers','bebop')]:
 text=s.replace('const kind="model"',f'const kind="{kind}"').replace('__URL__','http://127.0.0.1:4198/llm-from-zero/zh-cn/'+folder+'/'+name)
 (D/f'browser-{kind}-article-v1.js').write_bytes(text.encode())
s=(old/'browser-reading-final.js').read_text(encoding='utf-8').replace('glm5-formal/final','glm-next-formal/final-v2').replace('paper-glm5','paper-bebop')
(D/'browser-reading-v1.js').write_bytes(s.encode())
s=(old/'browser-finish-final-v2.js').read_text(encoding='utf-8').replace('glm5-formal/final','glm-next-formal/final-v2').replace('__glm5Audit','__glmnextAudit').replace('/papers/glm5','/papers/bebop').replace('带读GLM-5：公式里的权重，还要不要再求一次导？','带读Bebop：把“多接受几个字”写成训练目标')
(D/'browser-finish-v1.js').write_bytes(s.encode())
s=(old/'browser-downloads-final.js').read_text(encoding='utf-8');start=s.index(' const expected=');end=s.index('\n const assets=',start)
s=s[:start]+' const expected='+json.dumps(json.loads((D/'downloads-v1.json').read_bytes()),ensure_ascii=False)+s[end:]
s=s.replace('glm5-formal/final','glm-next-formal/final-v2').replace('Lab131完整练习包','Lab132完整练习包')
(D/'browser-downloads-v1.js').write_bytes(s.encode())
print('reader, article, favorite and download checks prepared')
