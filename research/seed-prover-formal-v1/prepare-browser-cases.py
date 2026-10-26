from pathlib import Path
import json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
oracle=json.loads((D/'python-oracles.json').read_bytes());data=json.loads((R/'docs/.vitepress/theme/data/proof-lab.json').read_bytes())
def write(name,text):
    with (D/name).open('x',encoding='utf-8',newline='\n') as f:f.write(text)
write('browser-proof.js',(D/'browser-proof-template.js').read_text('utf-8').replace('__CASES__',json.dumps(oracle['proof_cases'],ensure_ascii=False,separators=(',',':'))))
keys=['proposal_calls','candidates','toy_char_tokens','verifier_calls','rule_checks','node_expansions','planner_calls','repair_calls','cache_hits']
counts={}
for strategy in ['forward','best_first','repair','lemmas']:
    cases=[]
    for run in data['runs']:
        if run['strategy']!=strategy:continue
        prefixes=[]
        for row in oracle['budget_prefixes']:
            if row['id']!=run['id']:continue
            phase=run['ledger']['events'][row['cursor']-1]['phase'] if row['cursor'] else 'root'
            prefixes.append({'spent':[row['spent'][k] for k in keys],
                'phase':[row['phases'].get(phase,{}).get(k,0) for k in keys],'status':row['status']})
        cases.append({k:run[k] for k in ['id','target','strategy','preset']}|{'prefixes':prefixes})
    text=(D/'browser-budget-template.js').read_text('utf-8').replace('__KEYS__',json.dumps(keys)).replace('__CASES__',json.dumps(cases,separators=(',',':')))
    assert len(text)<30000
    write('browser-budget-'+strategy+'.js',text);counts[strategy]={'cases':len(cases),'prefixes':sum(len(c['prefixes']) for c in cases),'script_characters':len(text)}
with (D/'browser-case-counts.json').open('x',encoding='utf-8') as f:json.dump(counts,f,indent=2);f.write('\n')
print(json.dumps(counts,indent=2))
