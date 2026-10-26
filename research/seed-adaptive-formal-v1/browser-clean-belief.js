async page => {
 await page.goto('http://127.0.0.1:4219/llm-from-zero/zh-cn/papers/seed-adaptive');const widget=page.locator('[data-belief-evidence]');await widget.waitFor();
 const screenshots=[];
 for(const dark of [false,true]){
  await page.setViewportSize({width:1365,height:1600});await page.evaluate(v=>{document.documentElement.classList.toggle('dark',v);const e=document.querySelector('[data-belief-evidence]');window.scrollTo(0,e.getBoundingClientRect().top+scrollY-120)},dark);
  const bounds=await widget.boundingBox();if(bounds.y<100||bounds.y+bounds.height>1600)throw Error('widget not clear of fixed navigation');
  const file=`output/playwright/seed-adaptive-formal-v2/clean-belief-1365-${dark?'dark':'light'}.png`;await widget.screenshot({path:file,animations:'disabled'});screenshots.push(file);
 }
 return {passed:true,screenshots,viewport:{width:1365,height:1600},method:'taller viewport, widget fully visible below fixed header; no page CSS hidden and no pixels edited'};
}
