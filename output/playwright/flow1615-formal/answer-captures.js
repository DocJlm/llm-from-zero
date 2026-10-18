async page => {
  const shots=[];
  await page.setViewportSize({width:390,height:844});
  const answers=page.locator('summary').filter({hasText:'展开完整解答'});
  for(const index of [1,3]){
    const panel=answers.nth(index).locator('..');
    if(!await panel.evaluate(e=>e.open))await panel.locator('summary').click();
    await panel.locator('.katex-display').evaluateAll(es=>es.forEach(e=>e.scrollTo({left:0,behavior:'instant'})));
    await panel.evaluate(e=>scrollTo({top:scrollY+e.getBoundingClientRect().top-90,behavior:'instant'}));
    await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))));
    const path='output/playwright/flow1615-formal/mobile-answer'+(index+1)+'-left.png';await page.screenshot({path});shots.push(path);
  }
  return {passed:Object.values(page.formalFlowQA).every(a=>a.length===0),shots,diagnostics:page.formalFlowQA,
    scope:'replace two visual captures after restoring horizontal position; no product mutation or repeat of prior behavior matrix'};
}
