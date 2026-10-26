from pathlib import Path
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;old=R/'research/seed-video-formal-v1'
paths=['models/seed-audio','papers/seed-tts','papers/seed-asr','papers/clasi','papers/seed-liveinterpret','papers/seed-full-duplex','papers/seed-scene-audio']
for i,slug in enumerate(paths):
    text=(old/'browser-layout-0.js').read_text('utf8').replace('4227','4228').replace('seed-video-formal','seed-audio-formal').replace('seedVideo','seedAudio').replace('seed-video-lab','seed-audio-lab')
    text=text.replace("['models/seed-video']",repr([slug]))
    text=text.replace("if(slug.startsWith('papers/'))", "if(['papers/seed-asr','papers/clasi','papers/seed-liveinterpret'].includes(slug))")
    text=text.replace('waitForTimeout(250)','waitForTimeout(350)')
    (D/f'browser-layout-{i}.js').write_text(text,encoding='utf8',newline='\n')
text=(old/'browser-visual.js').read_text('utf8');contrast=text[text.index(' const contrast='):text.index('\n for(const [slug,widget]')] if '\n for(const [slug,widget]' in text else text[text.index(' const contrast='):text.index('\n for(const slug')]
script="""async page => {
 const assert=(v,m)=>{if(!v)throw Error(m)},base='http://127.0.0.1:4228/llm-from-zero/zh-cn/',rows=[],screenshots=[];
"""+contrast+"""
 for(const slug of ['seed-asr','clasi','seed-liveinterpret']){
  await page.goto(base+'papers/'+slug);await page.locator('.seed-audio-lab').waitFor();
  for(const width of [390,1365])for(const dark of [false,true]){
   await page.setViewportSize({width,height:900});await page.evaluate(v=>document.documentElement.classList.toggle('dark',v),dark);await page.waitForTimeout(350);
   await page.locator('.seed-audio-lab').evaluate(e=>window.scrollTo({top:e.getBoundingClientRect().top+scrollY-95,behavior:'instant'}));
   const file=`output/playwright/seed-audio-formal-v1/visual/${slug}-${width}-${dark?'dark':'light'}.png`;
   await page.screenshot({path:file,animations:'disabled'});screenshots.push(file);
   const colors=[];for(const selector of ['.seed-audio-lab header','.sa-note','.seed-audio-lab label',slug==='clasi'?'.sa-card b':'.sa-result strong']){
    const c=await contrast(selector);assert(c.ratio>=4.5,'contrast '+selector+' '+c.ratio);colors.push({selector,...c});}
   rows.push({slug,width,dark,colors});
  }
 }
 const set=async(s,v)=>{await page.locator(s).evaluate((e,v)=>{e.value=v;e.dispatchEvent(new Event('input',{bubbles:true}))},String(v));await page.waitForTimeout(50)};
 await page.setViewportSize({width:390,height:844});await set('[data-reward-gain]',6);await set('[data-reward-kl]',0);
 await page.locator('[data-reward-factor]').scrollIntoViewIfNeeded();
 const warning=await contrast('.sa-result.warning strong');assert(warning.ratio>=4.5,'reward warning');
 const warningFile='output/playwright/seed-audio-formal-v1/visual/reward-negative-mobile-dark.png';await page.screenshot({path:warningFile,animations:'disabled'});screenshots.push(warningFile);
 await page.goto(base+'papers/seed-asr');await page.locator('[data-context-speech]').waitFor();await page.evaluate(()=>document.documentElement.classList.add('dark'));await page.waitForTimeout(350);
 await set('[data-context-threshold]',.9);await page.locator('.sa-result.warning').scrollIntoViewIfNeeded();
 const empty=await contrast('.sa-result.warning strong');assert(empty.ratio>=4.5,'empty warning');
 const file='output/playwright/seed-audio-formal-v1/visual/empty-candidates-mobile-dark.png';await page.screenshot({path:file,animations:'disabled'});screenshots.push(file);
 await page.locator('[data-context-reset]').click();const scroll=page.locator('.sa-scroll');await scroll.evaluate(e=>{e.scrollLeft=e.scrollWidth;window.scrollTo({top:e.getBoundingClientRect().top+scrollY-95,behavior:'instant'})});
 const pass=await contrast('.sa-tag:not(.warning)'),fail=await contrast('.sa-tag.warning');assert(pass.ratio>=4.5&&fail.ratio>=4.5,'table status');
 const table='output/playwright/seed-audio-formal-v1/visual/context-table-mobile-dark.png';await page.screenshot({path:table,animations:'disabled'});screenshots.push(table);
 return {passed:true,contrast_cases:52,rows,warning,empty,pass,fail,screenshots,audit:page.__seedAudioAudit};
}
"""
(D/'browser-visual.js').write_text(script,encoding='utf8',newline='\n')
for p in [R/'output/playwright/seed-audio-formal-v1/layout',R/'output/playwright/seed-audio-formal-v1/visual']:p.mkdir(parents=True,exist_ok=True)
print('Prepared seven layout and three widget visual checks.')
