from pathlib import Path
import json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;OLD=R/'research/stable-diffcoder-formal-v1'
for name in ['pw.py','pw-run.py']:
    text=(OLD/name).read_text('utf-8').replace('-s=stableblock','-s=colaformal')
    (D/name).write_text(text,encoding='utf-8',newline='\n')
out=R/'output/playwright/cola-formal-v1';out.mkdir(parents=True,exist_ok=True)
text=(OLD/'browser-layout.js').read_text('utf-8').replace('4222','4223').replace('stable-diffcoder-formal-v1','cola-formal-v1')
text=text.replace("['models/seed-code','papers/stable-diffcoder']","['models/seed-continuous','papers/cola']")
text=text.replace('[data-seed-code-filter],[data-stable-mask],[data-stable-cache]','[data-cola-probability],[data-cola-block]')
text=text.replace('page.__stableAudit','page.__colaAudit')
(D/'browser-layout.js').write_text(text,encoding='utf-8',newline='\n')
text=(OLD/'browser-formulas.js').read_text('utf-8').replace('4222','4223').replace('stable-diffcoder-formal-v1','cola-formal-v1')
text=text.replace("['papers/stable-diffcoder']","['papers/cola']")
(D/'browser-formulas.js').write_text(text,encoding='utf-8',newline='\n')
cases=json.loads((D/'scalar-oracles.json').read_bytes())['flows']
cases=[x for x in cases if x['input']['eos'] in [-1,0,1,4]]
path=D/'browser-interactions.js';text=path.read_text('utf-8');assert '__FLOW_CASES__' in text
path.write_text(text.replace('__FLOW_CASES__',json.dumps(cases,ensure_ascii=False)),encoding='utf-8',newline='\n')
print(json.dumps({'flow_UI_cases':len(cases),'layout_combinations':16,'session':'colaformal','preview_port':4223}))
