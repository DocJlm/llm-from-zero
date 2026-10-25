async page => {
 const shots=[];
 for(const [selector,name] of [['[data-audio-clock]','clock'],['[data-audio-evidence]','evidence']]){
  await page.goto('http://127.0.0.1:4213/llm-from-zero/zh-cn/labs/beat-preservation');await page.locator('[data-curve-id]').waitFor();
  await page.getByRole('button',{name:'阅读设置',exact:true}).click();await page.getByRole('button',{name:'恢复默认',exact:true}).click();await page.keyboard.press('Escape');
  for(const [width,dark] of [[390,false],[390,true],[1100,false]]){
   await page.setViewportSize({width,height:3600});await page.evaluate(d=>document.documentElement.classList.toggle('dark',d),dark);
   const panel=page.locator(selector);
   if(name==='evidence'){const variant=dark?'timed':'copy';await panel.getByLabel('拿哪条输出来检查').selectOption(variant);await page.waitForFunction(id=>document.querySelector('[data-curve-id]')?.getAttribute('data-curve-id')===id,'t3-'+variant)}
   await panel.evaluate(el=>window.scrollTo(0,scrollY+el.getBoundingClientRect().top-90));await page.mouse.move(0,0);await page.waitForTimeout(250);
   const file=`output/playwright/hunyuan-audio-formal/widget-${name}-${width}-${dark?'dark':'light'}.png`;await panel.screenshot({path:file,animations:'disabled'});shots.push({file,width,dark,case:name==='evidence'?(dark?'t3-timed':'t3-copy'):null});
  }
 }
 return {passed:true,reason:'Tall viewport puts sticky navigation and progress bubble outside the component crop; no product styles or source data changed',shots};
}
