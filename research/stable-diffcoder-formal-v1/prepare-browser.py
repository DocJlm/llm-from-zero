from pathlib import Path
import json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;OLD=R/'research/seed-code-formal-v1'
(D/'pw.py').write_text((OLD/'pw.py').read_text('utf-8').replace('-s=seedcode','-s=stableblock'),encoding='utf-8',newline='\n')
(D/'pw-run.py').write_bytes((OLD/'pw-run.py').read_bytes())
mask=json.loads((R/'labs/52-diffusion-language/stable-block-companion-v1/results/reference-v1/mask-cases.json').read_bytes())
cases=[{k:x[k] for k in ['block','probability','policy','empty','expected','histogram']} for x in mask]
cache=json.loads((R/'labs/52-diffusion-language/stable-block-companion-v1/results/reference-v1/cache-cases.json').read_bytes())
cs=[{k:x[k] for k in ['prompt_length','steps','total_calls','nfe_style_count']+(['events'] if x['prompt_length']==5 and x['steps']==8 else [])} for x in cache]
p=D/'browser-interactions.js';s=p.read_text('utf-8');assert '__MASK_CASES__' in s;s=s.replace('__MASK_CASES__',json.dumps(cases)).replace('__CACHE_CASES__',json.dumps(cs));p.write_text(s,encoding='utf-8',newline='\n')
s=(OLD/'browser-layout.js').read_text('utf-8').replace('4221','4222').replace('seed-code-formal-v1','stable-diffcoder-formal-v1').replace("['models/seed-code','papers/seed-coder','papers/seed-diffusion']","['models/seed-code','papers/stable-diffcoder']").replace('[data-seed-code-filter],[data-seed-code-fim],[data-seed-code-diffusion]','[data-seed-code-filter],[data-stable-mask],[data-stable-cache]').replace('layout_combinations:24','layout_combinations:16').replace('answers_opened:18','answers_opened:12').replace('bookmarks_restored:3','bookmarks_restored:2').replace('page.__codeAuditV2','page.__stableAudit')
s=s.replace("window.scrollTo(0,e?e.getBoundingClientRect().top+scrollY-105:0)","window.scrollTo({top:e?e.getBoundingClientRect().top+scrollY-105:0,behavior:'instant'})").replace('   const metrics=','   await page.waitForTimeout(350);const metrics=')
(D/'browser-layout.js').write_text(s,encoding='utf-8',newline='\n')
s=(OLD/'browser-formulas.js').read_text('utf-8').replace('4221','4222').replace('seed-code-formal-v1','stable-diffcoder-formal-v1').replace("['models/seed-code','papers/seed-coder','papers/seed-diffusion']","['papers/stable-diffcoder']")
(D/'browser-formulas.js').write_text(s,encoding='utf-8',newline='\n')
(R/'output/playwright/stable-diffcoder-formal-v1').mkdir(parents=True,exist_ok=True)
print('Prepared bounded browser acceptance, 45 mask and 27 cache conditions.')
