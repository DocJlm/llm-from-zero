from pathlib import Path
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;P=R/'research/hunyuan-turbos-formal-v1'
def put(name,s):
 with (D/name).open('x',encoding='utf8',newline='\n') as f:f.write(s)
def adapt(s):return s.replace('hunyuan-turbos-formal','hunyuan-hy3-formal').replace('hunyuanturbosformal','hunyuanhy3formal').replace('4208','4209').replace('data-state-carry','data-rule-revision').replace('data-adaptive-budget','data-draft-verification')
for name in ['start-preview.py','pw.py','pw-start.js','pw-copy.js','pw-final.js']:put(name,adapt((P/name).read_text(encoding='utf8')))
s=adapt((P/'check-http.py').read_text(encoding='utf8'));s=s.replace("['models/hunyuan-turbos','models/hunyuan-t1','papers/hunyuan-turbos','labs/state-budget']","['models/hunyuan-hy3','papers/hunyuan-hy3','labs/rule-drafts']");s=s.replace("'hunyuan-turbos' in body or 'hunyuan-t1' in body or 'state-budget' in body","'hunyuan-hy3' in body or 'rule-drafts' in body");put('check-http.py',s)
s=adapt((P/'pw-reading.js').read_text(encoding='utf8'));s=s.replace("[['turbos','models/hunyuan-turbos','model-hunyuan-turbos'],['t1','models/hunyuan-t1','model-hunyuan-t1'],['paper','papers/hunyuan-turbos','paper-hunyuan-turbos'],['lab','labs/state-budget','lab-state-budget']]","[['model','models/hunyuan-hy3','model-hunyuan-hy3'],['paper','papers/hunyuan-hy3','paper-hunyuan-hy3'],['lab','labs/rule-drafts','lab-rule-drafts']]");s=s.replace("['少存一些历史','底座、奖励','一份状态','Lab147']","['尺寸没有变','同一行分数','Lab148']");put('pw-reading.js',s)
s=adapt((P/'pw-links.js').read_text(encoding='utf8')).replace("['models/hunyuan-turbos','models/hunyuan-t1','papers/hunyuan-turbos','labs/state-budget']","['models/hunyuan-hy3','papers/hunyuan-hy3','labs/rule-drafts']");put('pw-links.js',s)
s=adapt((P/'pw-download.js').read_text(encoding='utf8')).replace('下载完整Lab147 v2实验包','下载完整Lab148实验包').replace('state-budget-download-v2.zip','rule-drafts-download-v1.zip');put('pw-download.js',s)
put('pw-search.js',r'''async page => {
 await page.setViewportSize({width:1365,height:1000});await page.getByRole('button',{name:'搜索教程',exact:true}).click();const queries=[],screenshots=[]
 for(const [query,suffix,key,name]of [['尺寸没有变','/models/hunyuan-hy3#','Hy3','model'],['同一行分数','/papers/hunyuan-hy3#','带读Hy3','paper'],['Lab148','/labs/rule-drafts#','Lab148','lab'],['候选尚未验证，也能暂停','/labs/rule-drafts#pending-recovery','候选尚未验证','section']]){
  await page.getByRole('searchbox').fill('');await page.waitForFunction(()=>document.querySelectorAll('[role="option"]').length===0);await page.getByRole('searchbox').fill(query);await page.waitForFunction(({suffix,key})=>[...document.querySelectorAll('[role="option"] a')].some(a=>a.getAttribute('href')?.includes(suffix)&&a.textContent.includes(key)),{suffix,key});const links=await page.getByRole('option').getByRole('link').evaluateAll(as=>as.map(a=>({text:a.textContent,href:a.getAttribute('href')})));queries.push({query,rank:links.findIndex(x=>x.href.includes(suffix)&&x.text.includes(key))+1,links});const file='output/playwright/hunyuan-hy3-formal/search-'+name+'-v1.png';await page.screenshot({path:file,timeout:15000});screenshots.push(file)
 }
 await page.getByRole('option').getByRole('link').filter({hasText:'候选尚未验证，也能暂停'}).first().click();await page.waitForFunction(()=>location.pathname.endsWith('/labs/rule-drafts')&&location.hash==='#pending-recovery');await page.waitForFunction(()=>{const r=document.getElementById('pending-recovery').getBoundingClientRect();return r.top>=0&&r.top<400});return {passed:true,queries,landing:page.url(),screenshots}
}
''')
put('pw-visual.js',r'''async page => {
 const kind=page.url().includes('/models/')?'model':page.url().includes('/papers/')?'paper':'lab',screenshots=[],layouts=[],answers=[]
 await page.locator('[data-rule-revision]').waitFor();await page.locator('[data-draft-verification]').waitFor()
 const details=page.locator('.vp-doc details:not(.branch-lab details)');if(await page.locator('.vp-doc h2').count()!==8||await details.count()!==6||await page.locator('.katex-error').count())throw Error('Article structure')
 const formulas=await page.locator('.vp-doc .katex-display').count();if(formulas!==({model:4,paper:1,lab:3}[kind]))throw Error('Formulas')
 for(let i=0;i<6;i++){const el=details.nth(i);await el.locator('summary').click();if(await el.getAttribute('open')===null||(await el.innerText()).length<30)throw Error('Answer');answers.push(i+1);await el.locator('summary').click()}
 const draft=page.locator('[data-draft-verification]');await draft.getByRole('button',{name:'重看第一份拒绝',exact:true}).click();await draft.locator('[data-action="advance"]').click();await draft.locator('[data-action="advance"]').click()
 for(const dark of [false,true])for(const width of [320,390,768,1365]){
  await page.setViewportSize({width,height:1000});await page.emulateMedia({colorScheme:dark?'dark':'light',reducedMotion:'reduce'});await page.waitForFunction(d=>document.documentElement.classList.contains('dark')===d,dark)
  const row=await page.evaluate(()=>{const over=[];for(const root of document.querySelectorAll('[data-rule-revision],[data-draft-verification]')){const r=root.getBoundingClientRect();for(const e of root.querySelectorAll('p,li,label,button,strong,small')){const b=e.getBoundingClientRect();if(b.width&&(b.left<r.left-1||b.right>r.right+1))over.push({text:e.textContent.slice(0,50),left:b.left,right:b.right,rootLeft:r.left,rootRight:r.right})}}return {width:innerWidth,dark:document.documentElement.classList.contains('dark'),client:document.documentElement.clientWidth,scroll:document.documentElement.scrollWidth,over}})
  if(row.scroll>row.client+1||row.over.length)throw Error('Overflow '+JSON.stringify(row));layouts.push(row)
 }
 await page.setViewportSize({width:1365,height:1600});await page.emulateMedia({colorScheme:'light',reducedMotion:'reduce'});await page.waitForFunction(()=>!document.documentElement.classList.contains('dark'))
 for(const [name,selector]of [['rules','[data-rule-revision]'],['draft','[data-draft-verification]']]){await page.locator(selector).evaluate(e=>scrollTo(0,e.getBoundingClientRect().top+scrollY-100));await page.evaluate(()=>new Promise(r=>requestAnimationFrame(r)));const file='output/playwright/hunyuan-hy3-formal/'+kind+'-'+name+'-wide-v1.png';await page.screenshot({path:file,animations:'disabled',timeout:15000});screenshots.push(file)}
 const width=kind==='paper'?390:320;await page.setViewportSize({width,height:844});await page.emulateMedia({colorScheme:kind==='model'?'light':'dark',reducedMotion:'reduce'})
 for(const [name,selector]of [['rules-top','[data-rule-revision]'],['rules-results','[data-rule-revision] .rule-result'],['draft-top','[data-draft-verification]'],['draft-results','[data-draft-verification] .draft-verdict']]){await page.locator(selector).evaluate(e=>scrollTo(0,e.getBoundingClientRect().top+scrollY-135));await page.evaluate(()=>new Promise(r=>requestAnimationFrame(r)));const file='output/playwright/hunyuan-hy3-formal/'+kind+'-'+name+'-'+width+'-v1.png';await page.screenshot({path:file,animations:'disabled',timeout:15000});screenshots.push(file)}
 await page.setViewportSize({width:1365,height:1000});await page.emulateMedia({colorScheme:'light',reducedMotion:'reduce'});return {passed:true,kind,url:page.url(),headings:8,answers,formulas,layouts,screenshots,errors:page.__hunyuanAudit.errors}
}
''')
print('browser helpers prepared; not executed')
