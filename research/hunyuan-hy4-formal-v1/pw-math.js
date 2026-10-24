async page=>{
 const rows=[],screenshots=[];await page.setViewportSize({width:320,height:844});
 for(const slug of ['models/hunyuan-hy4','papers/hunyuan-hy4','labs/index-reuse']){
  await page.goto('http://127.0.0.1:4210/llm-from-zero/zh-cn/'+slug);await page.locator('[data-hy4-index]').waitFor();const formulas=page.locator('.vp-doc .katex-display');for(let i=0;i<await formulas.count();i++){
   const row=await formulas.nth(i).evaluate(e=>{const r=e.getBoundingClientRect(),clipped=e.scrollWidth>e.clientWidth+1,old=e.scrollLeft;e.scrollLeft=100;const moved=e.scrollLeft>0;e.scrollLeft=old;return {client:e.clientWidth,scroll:e.scrollWidth,height:r.height,clipped,moved,overflowX:getComputedStyle(e).overflowX}});if(row.height<10||row.clipped&&!row.moved)throw Error('Unreadable formula '+JSON.stringify({slug,i,row}));rows.push({slug,i,...row})
  }
  if(slug==='models/hunyuan-hy4'){await formulas.nth(4).evaluate(e=>scrollTo(0,e.getBoundingClientRect().top+scrollY-160));const file='output/playwright/hunyuan-hy4-formal/mobile-formula-v1.png';await page.screenshot({path:file,animations:'disabled'});screenshots.push(file)}
 }
 return {passed:true,rows,screenshots,scope:'13 displayed equations at320px; overflowing equations can be horizontally scrolled'}
}
