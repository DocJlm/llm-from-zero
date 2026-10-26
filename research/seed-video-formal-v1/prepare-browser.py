from pathlib import Path
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;old=R/'research/seed-image-formal-v1'
paths=['models/seed-video','papers/seedance','papers/seedance-audio-video','papers/seedance-evaluation']
for i,slug in enumerate(paths):
    text=(old/'browser-layout-0.js').read_text('utf8').replace('4226','4227').replace('seed-image-formal','seed-video-formal').replace('seedImage','seedVideo')
    text=text.replace("['models/seed-image']",repr([slug]))
    text=text.replace("if(slug==='papers/rewarddance')await page.locator('[data-reward-contract]').waitFor();if(slug==='papers/hyper-bagel')await page.locator('[data-image-acceleration]').waitFor();","if(slug.startsWith('papers/'))await page.locator('.seed-video-lab').waitFor();")
    text=text.replace('[data-reward-contract],[data-image-acceleration]','.seed-video-lab').replace('.seed-image-lab','.seed-video-lab')
    (D/f'browser-layout-{i}.js').write_text(text,encoding='utf8',newline='\n')
text=(old/'browser-visual.js').read_text('utf8')
contrast=text[text.index(' const contrast='):text.index('\n for(const [slug,widget]')]
script="""async page => {
 const assert=(v,m)=>{if(!v)throw Error(m)},base='http://127.0.0.1:4227/llm-from-zero/zh-cn/',rows=[],screenshots=[];
"""+contrast+"""
 for(const slug of ['seedance','seedance-audio-video','seedance-evaluation']){
  await page.goto(base+'papers/'+slug);await page.locator('.seed-video-lab').waitFor();
  for(const width of [390,1365])for(const dark of [false,true]){
   await page.setViewportSize({width,height:900});await page.evaluate(v=>document.documentElement.classList.toggle('dark',v),dark);
   await page.locator('.seed-video-lab').evaluate(e=>window.scrollTo({top:e.getBoundingClientRect().top+scrollY-95,behavior:'instant'}));
   const file=`output/playwright/seed-video-formal-v1/visual/${slug}-${width}-${dark?'dark':'light'}.png`;
   await page.screenshot({path:file,animations:'disabled'});screenshots.push(file);
   const colors=[];for(const selector of ['.seed-video-lab header','.sv-verdict strong','.sv-note','.seed-video-lab label']){
    const c=await contrast(selector);assert(c.ratio>=4.5,'contrast '+selector+' '+c.ratio);colors.push({selector,...c});}
   rows.push({slug,width,dark,colors});
  }
 }
 await page.setViewportSize({width:390,height:844});await page.locator('[data-evidence-example]').selectOption('empty');await page.locator('[data-evidence-profile]').selectOption('t2v');await page.locator('[data-evidence-population]').uncheck();
 await page.locator('[data-evidence-bounds]').scrollIntoViewIfNeeded();
 const empty='output/playwright/seed-video-formal-v1/visual/unknown-population-dark.png';await page.screenshot({path:empty,animations:'disabled'});screenshots.push(empty);
 const warning=await contrast('.sv-verdict.warning strong');assert(warning.ratio>=4.5,'unknown contrast');
 await page.goto(base+'papers/seedance-audio-video');await page.locator('[data-av-timeline]').waitFor();await page.locator('[data-av-correct]').check();await page.locator('[data-av-swap]').check();
 const table=page.locator('.sv-scroll').last();await table.evaluate(e=>{e.scrollLeft=e.scrollWidth;window.scrollTo({top:e.getBoundingClientRect().top+scrollY-95,behavior:'instant'})});
 const mobile='output/playwright/seed-video-formal-v1/visual/event-table-mobile-dark.png';await page.screenshot({path:mobile,animations:'disabled'});screenshots.push(mobile);
 const fail=await contrast('.sv-caution'),pass=await contrast('.sv-good');assert(fail.ratio>=4.5&&pass.ratio>=4.5,'table contrast');
 return {passed:true,contrast_cases:51,rows,warning,fail,pass,screenshots,audit:page.__seedVideoAudit};
}
"""
(D/'browser-visual.js').write_text(script,encoding='utf8',newline='\n')
for p in [R/'output/playwright/seed-video-formal-v1/layout',R/'output/playwright/seed-video-formal-v1/visual']:p.mkdir(parents=True,exist_ok=True)
print('Prepared layout and visual checks.')
