async page => {
 const expected=["python -B build-data.py --output my-data\npython -B check-data.py --data my-data --output my-data-check\npython -B run-reference.py --output my-reference\npython -B resource-budget.py --output my-budget", "python -m pip install numpy==2.3.5\npython -B fit-codebooks.py --data my-data --output my-codebooks\npython -B check-codebooks.py --data my-data --codebooks my-codebooks --output my-codebook-check", "python -m pip install -r requirements-cpu.txt\npython -B check-model.py --data my-data --codebooks my-codebooks --output my-model-check", "python -m pip install -r requirements-media.txt\npython -B render-material.py --data my-data --world 0 --output my-material\npython -B check-material.py --material my-material --output my-material-check", "python -B train.py --data my-data --codebooks my-codebooks --stage AR --steps 2000 --seed 142 --output my-AR\npython -B train.py --data my-data --codebooks my-codebooks --stage Flow --ar-checkpoint my-AR/checkpoint.pt --steps 1000 --seed 142 --output my-Flow\npython -B sample.py --data my-data --codebooks my-codebooks --ar-checkpoint my-AR/checkpoint.pt --flow-checkpoint my-Flow/checkpoint.pt --world 0 --frames 267 --steps 20 --output my-sample\npython -B score-samples.py --data my-data --samples my-sample/sample.json --output my-score"];
 const blocks=page.locator('.vp-doc div.language-bash'),checks=[];if(await blocks.count()!==5)throw new Error('code blocks');await page.context().grantPermissions(['clipboard-read','clipboard-write']);
 for(let i=0;i<5;i++){const b=blocks.nth(i),text=(await b.locator('pre code').innerText()).trim();if(text!==expected[i])throw new Error('command '+i);await b.locator('button.copy').click();await page.waitForFunction(x=>navigator.clipboard.readText().then(y=>x===y.trim()),text);checks.push({index:i,copy_matches:true,commands:text})}
 const geometry=[];
 for(const width of [390,320]){
  await page.setViewportSize({width,height:900});
  for(const [name,el]of [['code',blocks.last().locator('pre')],['formula',page.locator('.vp-doc .katex-display').first()]]){
   const g=await el.evaluate(e=>({client:e.clientWidth,scroll:e.scrollWidth,overflow:getComputedStyle(e).overflowX,tabindex:e.getAttribute('tabindex')}));let moved=0;
   if(g.scroll>g.client){if(!['auto','scroll'].includes(g.overflow))throw new Error('clipped '+name);await el.evaluate(e=>e.scrollLeft=0);await el.focus();await el.press('ArrowRight');await page.waitForFunction(()=>document.activeElement.scrollLeft>0);moved=await el.evaluate(e=>e.scrollLeft)}geometry.push({width,name,...g,keyboard_moved:moved});
  }
  if(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1))throw new Error('page overflow');
 }
 await page.setViewportSize({width:1365,height:1000});const report={passed:true,checks,geometry};page.__musicAudit.code=report;return report;
}
