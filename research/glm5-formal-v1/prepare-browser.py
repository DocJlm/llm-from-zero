from pathlib import Path
import itertools,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;old=R/'research/glmv-formal-v1'
j=json.loads((R/'labs/131-glm5-async-credit/cpu-run-v2/results.json').read_bytes());gradient=[]
for p,r,a in itertools.product([.1,.4],[.5,.7,.8,.9,1,1.28,1.4,2],[-1,1]):
 rows=[x for x in j['rows'] if x['p']==p and x['ratio']==r and x['advantage']==a]
 gradient.append({'p':p,'r':r,'a':a,'q':rows[0]['rollout_probability'],'inside':next(x for x in rows if x['mode']=='hard_detach')['gradient']!=0,'rows':rows})
trace=[]
for retokenized,oldest,valid in itertools.product([False,True],[5,6,9],[0,2,3,4]):
 rewards=([1]+[0]*(valid-1)) if valid else [];padded=(rewards+[1] if valid==3 else rewards) if valid>2 else []
 trace.append(dict(retokenized=retokenized,oldest=oldest,validCount=valid,age=10-oldest,rewards=rewards,padded=padded,mean=sum(rewards)/len(rewards) if rewards else None,paddedMean=sum(padded)/len(padded) if padded else None,rowsAfter=len(padded),uniqueAfter=valid if padded else 0))
(D/'ui-reference-v1.json').write_bytes((json.dumps({'gradient':gradient,'trace':trace,'new_model_or_scalar_backward_runs':0},ensure_ascii=False,indent=2)+'\n').encode())
for k,rows in [('gradient',gradient),('trace',trace)]:
 s=(D/f'browser-{k}-body.js').read_text(encoding='utf-8').replace('__STATES__',json.dumps(rows,ensure_ascii=False));(D/f'browser-{k}-v1.js').write_bytes(s.encode())
def adapt(s):return s.replace('glmv','glm5').replace('Lab130','Lab131').replace('glmv-curriculum-sampling','glm5-async-credit').replace('glm5-curriculum-sampling','glm5-async-credit').replace("document.getAnimations().every", "document.getAnimations().filter(a=>Number.isFinite(a.effect?.getTiming().iterations)).every")
for name in ['browser-audit-start.js','browser-reading-v1.js']:(D/name).write_bytes(adapt((old/name).read_text(encoding='utf-8')).encode())
body=adapt((old/'browser-article-body.js').read_text(encoding='utf-8')).replace("kind==='model'?page.locator('.vp-doc table'):page.locator('.vp-doc h2').nth(6)","page.locator('.vp-doc h2').nth(5)")
body=body.replace('await target.evaluate','await page.mouse.move(1,1);await target.evaluate')
for k in ['model','paper']:(D/f'browser-{k}-v1.js').write_bytes(body.replace('__KIND__',json.dumps(k)).encode())
body=adapt((old/'browser-downloads-body.js').read_text(encoding='utf-8')).replace('__ASSETS__',(D/'downloads-v1.json').read_text(encoding='utf-8').strip())
(D/'browser-downloads-v1.js').write_bytes(body.encode())
body=adapt((old/'browser-finish-v1.js').read_text(encoding='utf-8')).replace('带读GLM-V：奖励有差异，才有比较信号','带读GLM-5：公式里的权重，还要不要再求一次导？')
(D/'browser-finish-v1.js').write_bytes(body.encode())
print('32 gradient states from CPU reference;24 metadata cases; no new model execution')
