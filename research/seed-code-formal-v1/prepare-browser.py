from pathlib import Path
import json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;OLD=R/'research/seed-2x-formal-v1'
repls=[('4220','4221'),('seed-2x-formal-v1','seed-code-formal-v1'),('page.__deliveryAudit','page.__codeAudit'),('seed-delivery-companion-v1.zip','seed-code-companion-v1.zip')]
def transform(s):
    for a,b in repls:s=s.replace(a,b)
    return s
(D/'pw.py').write_text((OLD/'pw.py').read_text('utf8').replace('-s=seeddelivery','-s=seedcode'),encoding='utf8',newline='\n')
(D/'pw-run.py').write_bytes((OLD/'pw-run.py').read_bytes())
paths="['models/seed-code','papers/seed-coder','papers/seed-diffusion']"
s=transform((OLD/'browser-layout.js').read_text('utf8')).replace("['models/seed-2x-agents','papers/seed-2x-evidence']",paths).replace('[data-delivery-repeat],[data-delivery-rubric]','[data-seed-code-filter],[data-seed-code-fim],[data-seed-code-diffusion]').replace('layout_combinations:16','layout_combinations:24').replace('answers_opened:12','answers_opened:18').replace('bookmarks_restored:2','bookmarks_restored:3')
(D/'browser-layout.js').write_text(s,encoding='utf8',newline='\n')
s=transform((OLD/'browser-final.js').read_text('utf8')).replace("[['models/seed-2x-agents','[data-delivery-repeat]','repeat'],['papers/seed-2x-evidence','[data-delivery-rubric]','rubric']]","[['models/seed-code','[data-seed-code-filter]','filter'],['papers/seed-coder','[data-seed-code-fim]','fim'],['papers/seed-diffusion','[data-seed-code-diffusion]','diffusion']]").replace('.delivery-lab input,.delivery-lab select','.seed-code-lab input,.seed-code-lab select')
(D/'browser-final.js').write_text(s,encoding='utf8',newline='\n')
s=transform((OLD/'browser-formulas.js').read_text('utf8')).replace("['models/seed-2x-agents','papers/seed-2x-evidence']",paths).replace("slug.split('/')[0]","slug.replace('/','-')")
(D/'browser-formulas.js').write_text(s,encoding='utf8',newline='\n')
(D/'browser-runtime-final.js').write_text(transform((OLD/'browser-runtime-final.js').read_text('utf8')),encoding='utf8',newline='\n')
report=json.loads((R/'labs/34-data-pipeline/seed-code-companion-v1/results/reference-v2/report.json').read_bytes())
cases=[]
for mode,key in [('style','style_ge7'),('all','all'),('oracle','contract_oracle'),('hash','matched_hash_sample')]:
    for split in ['all','train','validation','test']:
        x=report['strategies'][key]['all'] if split=='all' else report['strategies'][key]['splits'][split]
        cases.append({'mode':mode,'split':split,'kept':x['retained'],'total':x['total'],'correct':x['retained_correct'],'covered':x['groups_with_correct_retained'],'groups':x['groups_total']})
p=D/'browser-interactions.js';s=p.read_text('utf8');assert '__REFERENCE_CASES__' in s;p.write_text(s.replace('__REFERENCE_CASES__',json.dumps(cases)),encoding='utf8',newline='\n')
(R/'output/playwright/seed-code-formal-v1').mkdir(parents=True,exist_ok=True)
print('Prepared 3-page browser workflow and 16 independent reference cases; no browser run yet.')
