async page => {
  const checks=[],shots=[],assert=(v,m)=>{if(!v)throw Error(m)};
  try{
    const counts=await page.locator('.vp-doc details:not(.raw)').evaluateAll(es=>es.map(e=>({open:e.open,math:e.querySelectorAll('.katex').length,errors:e.querySelectorAll('.katex-error').length})));
    checks.push({counts});assert(JSON.stringify(counts.map(e=>e.math))===JSON.stringify([13,7,10,15,17,12]),'per-answer source counts');assert(counts.every(e=>e.open&&e.errors===0),'six open solutions');
    const total=await page.locator('.vp-doc').evaluate(e=>{let h=[...e.querySelectorAll('h2')].find(x=>x.textContent.startsWith('9 六道题'));let n=0;for(let x=h.nextElementSibling;x;x=x.nextElementSibling)n+=x.querySelectorAll('.katex').length;return n});
    assert(total===98,'exercise prompts plus solutions');checks.push({exerciseTotal:total,answerTotal:74,originalFailure:'layout used exercise total for details-only selector'});
    await page.locator('.vp-doc details:not(.raw)').last().evaluate(e=>scrollTo({top:scrollY+e.getBoundingClientRect().top-110,behavior:'instant'}));
    const shot='output/playwright/video-generation1616-formal/mobile320-dark-answer6.png';await page.screenshot({path:shot});shots.push(shot);
    for(const a of await page.getByText('展开完整解答',{exact:true}).all())await a.click();
    await page.evaluate(()=>document.documentElement.classList.remove('dark'));await page.setViewportSize({width:1440,height:1000});await page.evaluate(()=>scrollTo({top:0,behavior:'instant'}));
    return {passed:true,checks,shots,diagnostics:page.videoFormalQA};
  }catch(e){return {passed:false,error:String(e),checks,shots,diagnostics:page.videoFormalQA}}
}
