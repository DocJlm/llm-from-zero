from pathlib import Path
import json
D=Path(__file__).resolve().parent;R=D.parents[1];P=R/'research/hunyuan-dense-a13b-formal-v1'
def put(name,text):
 with (D/name).open('x',encoding='utf8',newline='\n') as f:f.write(text)
mapping=[('hunyuan-dense-a13b-formal','hunyuan-turbos-formal'),('hunyuandenseformal','hunyuanturbosformal'),('4207','4208'),('models/hunyuan-dense','models/hunyuan-turbos'),('models/hunyuan-a13b','models/hunyuan-t1'),('papers/hunyuan-a13b','papers/hunyuan-turbos'),('labs/mode-boundaries','labs/state-budget'),('data-head-geometry','data-state-carry'),('data-mode-boundary','data-adaptive-budget')]
def adapt(s):
 for a,b in mapping:s=s.replace(a,b)
 return s
s=adapt((P/'pw.py').read_text(encoding='utf8'))
s=s.replace("['cmd','/c','npx','--no-install','--package','@playwright/cli','playwright-cli'", "['node',(__import__('os').environ.get('LLM_BOOK_PLAYWRIGHT_CLI') or __import__('os').path.expanduser('~').replace('\\\\', '/') + '/AppData/Local/npm-cache/_npx/31e32ef8478fbf80/node_modules/@playwright/cli/playwright-cli.js')")
put('pw.py',s)
for name in ['pw-start.js','pw-final.js','pw-links.js','pw-copy.js']:put(name,adapt((P/name).read_text(encoding='utf8')))
s=adapt((P/'pw-reading.js').read_text(encoding='utf8'))
s=s.replace("['dense'","['turbos'").replace("['a13b'","['t1'").replace("'model-hunyuan-dense'","'model-hunyuan-turbos'").replace("'model-hunyuan-a13b'","'model-hunyuan-t1'").replace("'paper-hunyuan-a13b'","'paper-hunyuan-turbos'").replace("'lab-mode-boundaries'","'lab-state-budget'")
s=s.replace("['同样叫7B','专家选得更多','从模型名字追到','Lab146']","['少存一些历史','底座、奖励','一份状态','Lab147']")
put('pw-reading.js',s)
s=adapt((P/'pw-visual.js').read_text(encoding='utf8')).replace("?'dense'","?'turbos'").replace("?'a13b'","?'t1'").replace("if(formulas!==2)","if(formulas!==({turbos:3,t1:0,paper:2,lab:1}[kind]))").replace("kind==='dense'","kind==='turbos'").replace('.head-comparison','.state-comparison').replace('.mode-result','.budget-verdict')
put('pw-visual.js',s)
s=adapt((P/'pw-search.js').read_text(encoding='utf8'))
start=s.index("[['同样叫7B'");end=s.index(']){',start)
s=s[:start]+"[['少存一些历史','/models/hunyuan-turbos#','混元TurboS','turbos'],['底座、奖励','/models/hunyuan-t1#','混元T1','t1'],['一份状态','/papers/hunyuan-turbos#','带读TurboS','paper'],['Lab147','/labs/state-budget#','Lab147','lab'],['用六次更新核训练恢复','/labs/state-budget#training-recovery','训练恢复','section']]"+s[end+1:]
s=s.replace("hasText:'参数小了，历史缓存为什么仍然大'","hasText:'用六次更新核训练恢复'").replace("location.pathname.endsWith('/models/hunyuan-turbos')&&location.hash==='#position-boundary'","location.pathname.endsWith('/labs/state-budget')&&location.hash==='#training-recovery'").replace("getElementById('position-boundary')","getElementById('training-recovery')")
put('pw-search.js',s)
s=adapt((P/'pw-download.js').read_text(encoding='utf8')).replace('Lab146','Lab147').replace('mode-boundaries-download-v2.zip','state-budget-download-v2.zip')
put('pw-download.js',s)
s=adapt((P/'check-http.py').read_text(encoding='utf8')).replace("'hunyuan-dense' in body or 'hunyuan-a13b' in body or 'mode-boundaries' in body","'hunyuan-turbos' in body or 'hunyuan-t1' in body or 'state-budget' in body").replace("'additional_backlink_pages':6","'additional_backlink_pages':7")
put('check-http.py',s)
print('prepared browser, HTTP helpers; not executed')
