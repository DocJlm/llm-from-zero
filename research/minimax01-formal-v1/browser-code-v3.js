async page => {
 const expected=["python -B -X utf8 run.py --out my-run", "python -B -X utf8 resource-budget.py --out my-budget", "python -B -X utf8 make-requests.py --dataset path/to/2048_tokens.jsonl --out my-requests", "python -B -X utf8 score-responses.py --dataset path/to/2048_tokens.jsonl --responses path/to/responses.jsonl --upstream-score path/to/score.py --language english --response-kind model_output --out my-scores"],shots=[],checks=[];await page.waitForLoadState('networkidle');
 const blocks=page.locator('.vp-doc div.language-bash');if(await blocks.count()!==4)throw new Error('code blocks');
 await page.context().grantPermissions(['clipboard-read','clipboard-write']);
 for(let i=0;i<4;i++){
  const b=blocks.nth(i);const actual=(await b.locator('pre code').innerText()).trim();if(actual!==expected[i])throw new Error('command changed '+i);
  await b.locator('button.copy').click();await page.waitForFunction(expected=>navigator.clipboard.readText().then(x=>x.trim()===expected),expected[i]);checks.push({index:i,command:actual,copy_matches:true});
 }
 async function shot(name,target){await target.evaluate(el=>scrollTo(0,scrollY+el.getBoundingClientRect().top-110));await page.mouse.move(1,1);await page.waitForFunction(()=>document.getAnimations().filter(a=>Number.isFinite(a.effect?.getTiming().iterations)).every(a=>a.playState!=='running'));const path='output/playwright/minimax01-formal/v3/'+name+'.png';await page.screenshot({path});shots.push(path)}
 const widths=[];
 for(const width of [1365,390,320]){
  await page.setViewportSize({width,height:width===1365?1000:844});await page.emulateMedia({colorScheme:width===320?'dark':'light'});
  const pre=blocks.nth(3).locator('pre');const state=await pre.evaluate(el=>({client:el.clientWidth,scroll:el.scrollWidth,overflow:getComputedStyle(el).overflowX,tabindex:el.getAttribute('tabindex')}));
  if(state.scroll<=state.client||!['auto','scroll'].includes(state.overflow))throw new Error('not local scroll '+width);
  await pre.evaluate(el=>el.scrollLeft=0);await shot('code-'+width+'-left',blocks.nth(3));await pre.focus();await page.keyboard.press('ArrowRight');await page.waitForFunction(()=>document.activeElement?.scrollLeft>0);
  const moved=await pre.evaluate(el=>el.scrollLeft);await pre.evaluate(el=>el.scrollLeft=el.scrollWidth);await shot('code-'+width+'-right',blocks.nth(3));
  if(await page.evaluate(()=>document.documentElement.scrollWidth>document.documentElement.clientWidth+1))throw new Error('page overflow');widths.push({width,...state,keyboard_moved:moved});
 }
 await page.setViewportSize({width:1365,height:1000});await page.emulateMedia({colorScheme:'light'});
 const report={passed:true,commands:checks,widths,screenshots:shots};page.__mmAudit.codesV3=report;return report;
}