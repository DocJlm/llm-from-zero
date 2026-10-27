from pathlib import Path
import hashlib,json
D=Path(__file__).resolve().parent;R=D.parents[1]
def read(p):return json.loads(p.read_bytes())
plan=read(D/'matrix-plan.json');records=[];screens=[]
for i,file in enumerate(plan['files']):
    label=Path(file).stem+('-v1' if i<6 else '-v3' if i<14 else '-v4')
    x=read(D/(label+'.json'));assert x['passed'] and x['states']==24 and x['preference_restored']
    assert {(r['size'],r['viewport'],r['dark']) for r in x['rows']}=={(s,w,d) for s in [16,18,22] for w in [320,390,768,1365] for d in [False,True]}
    for r in x['rows']:assert r['readerFont']==str(r['size'])+'px' and r['documentWidth']<=r['viewport']+1
    s=x['scrolling']
    if s['available']:assert s['wheel_delta']>0 and s['focus_accepted'] and s['keyboard_delta']>0
    records.append({'label':label,'slug':x['slug'],'states':x['states'],'scrolling':s,'preference_restored':True})
    for path in x['screenshots']:
        b=(R/path).read_bytes();screens.append({'path':path,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()})
assert len(screens)==69 and len({x['path'] for x in screens})==69
actual={p.relative_to(R).as_posix() for p in (R/'output/playwright/table-reader-font-v1/matrix').glob('*.png')}
assert actual=={x['path'] for x in screens}
out={'passed':True,'cases':16,'states':384,'records':records,'screenshots':screens,'native_scroll_cases':sum(x['scrolling']['available'] for x in records),'all_actual_font_slider_and_reload_checks_passed':True,'scope':'Representative current tables, not every interaction branch. Six successful v1 cases, eight v3 cases, and two v4 cases; two ChatGLM locator failures and one resources directory locator failure are retained separately.'}
with (D/'matrix-final-summary.json').open('x',encoding='utf8') as f:json.dump(out,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({k:v for k,v in out.items() if k not in {'records','screenshots'}},ensure_ascii=False))
