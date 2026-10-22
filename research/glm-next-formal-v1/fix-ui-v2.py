from pathlib import Path
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
p=R/'docs/.vitepress/theme/components/RejectionSamplingLab.vue';s=p.read_text(encoding='utf-8')
s=s.replace('PRESETS,distribution,chainExample','PRESETS,parseDistribution,distribution,chainExample',1)
s=s.replace('function preset(item)',"function valid(text){try{parseDistribution(text);return true}catch{return false}}\nconst pValid=computed(()=>valid(p.value)),qValid=computed(()=>valid(q.value))\nfunction preset(item)",1)
assert s.count(':aria-invalid="!result.valid"')==2
s=s.replace(':aria-invalid="!result.valid"',':aria-invalid="!pValid"',1).replace(':aria-invalid="!result.valid"',':aria-invalid="!qValid"',1)
assert s.count('padding:.55rem .45rem;white-space:nowrap;')==1
s=s.replace('padding:.55rem .45rem;white-space:nowrap;','padding:.55rem .45rem;min-width:0;white-space:nowrap;',1);p.write_bytes(s.encode())
p=R/'docs/.vitepress/theme/components/IndexReuseLab.vue';s=p.read_text(encoding='utf-8');assert s.count('white-space:nowrap;padding:.55rem .45rem;')==1
s=s.replace('white-space:nowrap;padding:.55rem .45rem;','min-width:0;white-space:nowrap;padding:.55rem .45rem;',1);p.write_bytes(s.encode())
s=(D/'browser-interactions-body.js').read_text(encoding='utf-8').replace('glm-next-formal/final/','glm-next-formal/final-v2/')
s=s.replace("await index.locator('[data-pattern=\"half\"]').click();await shot", "if(!await index.locator('.index-scroll').evaluate(el=>el.scrollWidth<=el.clientWidth+1))throw new Error('desktop index table overflow');conditions++;\n await index.locator('[data-pattern=\"half\"]').click();await shot",1)
s=s.replace("if(await root.locator('[data-value=\"rs\"]').count())", "if(await root.getByLabel('目标分布 p',{exact:true}).getAttribute('aria-invalid')!=='true'||await root.getByLabel('草稿分布 q',{exact:true}).getAttribute('aria-invalid')!=='false')throw new Error('per-field invalid state');conditions++;\n   if(await root.locator('[data-value=\"rs\"]').count())",1)
s=s.replace("await root.getByRole('button',{name:'恢复初始例子',exact:true}).click();await shot", "await root.getByRole('button',{name:'恢复初始例子',exact:true}).click();if(!await root.locator('.rs-scroll').evaluate(el=>el.scrollWidth<=el.clientWidth+1))throw new Error('desktop probability table overflow');conditions++;await shot",1)
s=s.replace('__REFERENCE__',(D/'ui-reference-v1.json').read_text(encoding='utf-8').strip());(D/'browser-interactions-final.js').write_bytes(s.encode())
p=D/'prepare-reader-checks.py';s=p.read_text(encoding='utf-8').replace("'glm-next-formal/final'","'glm-next-formal/final-v2'");p.write_bytes(s.encode())
(R/'output/playwright/glm-next-formal/final-v2').mkdir(exist_ok=False)
print('scoped minimum widths and per-field validation updated; final browser checks include both')
