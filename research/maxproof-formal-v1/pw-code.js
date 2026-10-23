async page => {
 const expected=["python -B build-data.py --out my-data\npython -B check-data.py --data my-data --out my-data-check\npython -B check-core.py --data my-data --out my-core-check --scratch my-core-scratch", "python -B search.py --data my-data --split test --limit 4 --config configs/search-small.json --out my-search\npython -B evaluate.py --data my-data --run my-search --out my-evaluation", "python -B neural/search-online.py --data data-v2 --config neural/configs/online-small.json --split test --limit 2 --g runs/g-144/checkpoint.pt --v runs/v-144/checkpoint.pt --f runs/f-144/checkpoint.pt --patch runs/patch-144/checkpoint.pt --rank runs/rank-144/checkpoint.pt --out searches/online-small\npython -B neural/evaluate-online.py --data data-v2 --run searches/online-small --out scores/online-small", "python -B neural/search-online.py --data data-v2 --config neural/configs/online-small.json --split test --limit 2 --replay neural/online-full-v2/checkpoint.json --out my-replay", "python -B check-reference.py --out my-reference"];
 const blocks=page.locator('.vp-doc div.language-bash'),checks=[];if(await blocks.count()!==5)throw new Error('code blocks');await page.context().grantPermissions(['clipboard-read','clipboard-write']);
 for(let i=0;i<5;i++){const b=blocks.nth(i),text=(await b.locator('pre code').innerText()).trim();if(text!==expected[i])throw new Error('command '+i);await b.locator('button.copy').click();await page.waitForFunction(x=>navigator.clipboard.readText().then(y=>x===y.trim()),text);checks.push({index:i,copy_matches:true,commands:text})}
 const geometry=[];
 for(const width of [390,320]){
  await page.setViewportSize({width,height:900});
  for(const [name,el]of [['code',blocks.last().locator('pre')],['formula',page.locator('.vp-doc .katex-display').last()]]){
   const g=await el.evaluate(e=>({client:e.clientWidth,scroll:e.scrollWidth,overflow:getComputedStyle(e).overflowX,tabindex:e.getAttribute('tabindex')}));let moved=0;
   if(g.scroll>g.client){if(!['auto','scroll'].includes(g.overflow))throw new Error('clipped '+name);await el.evaluate(e=>e.scrollLeft=0);await el.focus();await el.press('ArrowRight');await page.waitForFunction(()=>document.activeElement.scrollLeft>0);moved=await el.evaluate(e=>e.scrollLeft)}geometry.push({width,name,...g,keyboard_moved:moved});
  }
  if(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1))throw new Error('page overflow');
 }
 await page.setViewportSize({width:1365,height:1000});const report={passed:true,checks,geometry};page.__maxproofAudit.code=report;return report;
}
