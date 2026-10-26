async page => {
 const assert=(v,m)=>{if(!v)throw Error(m)},base='http://127.0.0.1:4226/llm-from-zero/zh-cn/',rewardRows=[],gsbRows=[],costRows=[];
 const range=async(selector,value)=>{await page.locator(selector).evaluate((e,v)=>{e.value=String(v);e.dispatchEvent(new Event('input',{bubbles:true}));e.dispatchEvent(new Event('change',{bubbles:true}))},value);await page.waitForTimeout(30)};
 await page.setViewportSize({width:1365,height:900});await page.goto(base+'papers/rewarddance');await page.locator('[data-reward-contract]').waitFor();
 for(const yes of [0,19,20,21,40,60,90])for(const mode of ['raw','binary']){
  await range('[data-reward-yes]',yes);await page.locator('[data-reward-mode]').selectOption(mode);
  const expected=mode==='raw'?yes/100:yes/(yes+10),other=mode==='raw'?.6:2/3;
  const wanted=Math.abs(expected-other)<1e-10?'两者同分':expected>other?'候选 A 更高':'候选 B 更高';
  await page.waitForFunction(t=>document.querySelector('[data-reward-winner]')?.textContent===t,wanted);
  const scores=await page.locator('[data-reward-score]').allTextContents();assert(scores[0]===(expected*100).toFixed(1)+'%'&&scores[1]===(other*100).toFixed(1)+'%','score rendering');
  rewardRows.push({yes,mode,scores,winner:wanted});
 }
 await page.locator('[data-reward-empty]').click();await page.waitForFunction(()=>document.querySelector('[data-reward-winner]')?.textContent.includes('无法二类归一化'));
 assert((await page.locator('[data-reward-score]').allTextContents()).every(x=>x==='无定义'),'empty binary');
 await page.locator('[data-reward-mode]').selectOption('raw');await page.waitForFunction(()=>document.querySelector('[data-reward-winner]')?.textContent==='两者同分');
 assert((await page.locator('[data-reward-score]').allTextContents()).every(x=>x==='0.0%'),'empty raw');
 await page.locator('[data-reward-reset]').click();await page.locator('[data-reward-yes]').focus();await page.locator('[data-reward-yes]').press('ArrowRight');assert(await page.locator('[data-reward-yes]').inputValue()==='41','keyboard range');
 for(const [g,s,b] of [[60,29,11],[49,51,0],[74,1,25],[0,100,0],[0,0,0],[0,0,100],[100,0,0]]){
  for(const [selector,value] of [['good',g],['same',s],['bad',b]])await range('[data-reward-'+selector+']',value);
  const n=g+s+b,net=n?((g-b)/n*100).toFixed(1)+'%':'无定义',win=n?(g/n*100).toFixed(1)+'%':'无定义';
  assert(await page.locator('[data-reward-total]').innerText()===String(n),'GSB denominator');assert(await page.locator('[data-reward-net]').innerText()===net,'GSB net');assert(await page.locator('[data-reward-win]').innerText()===win,'GSB win');gsbRows.push({g,s,b,n,net,win});
 }
 await page.locator('[data-reward-ties]').click();assert(await page.locator('[data-reward-total]').innerText()==='100','ties preset');
 await page.locator('[data-reward-mixed]').click();assert(await page.locator('[data-reward-win]').innerText()==='74.0%','mixed preset');
 await page.locator('[data-reward-zero]').click();assert(await page.locator('[data-reward-net]').innerText()==='无定义','zero preset');
 await page.locator('[data-reward-reset]').click();assert(await page.locator('[data-reward-net]').innerText()==='49.0%','reward reset');
 await page.goto(base+'papers/hyper-bagel');await page.locator('[data-image-acceleration]').waitFor();
 const expectedTables={generation:{base:[.9875,.9520,.8281,.9415,.7400,.7350,.8640],six:[.9938,.9394,.8562,.9388,.7175,.7425,.8647],one:[.9719,.8586,.7500,.9043,.6725,.6200,.7962]},editing:{base:[7.506,6.808,6.602,7.533,6.849,6.610],six:[7.448,6.757,6.612,7.568,6.808,6.671],one:[7.069,5.969,5.975,6.997,6,5.966]}};
 let qualityCells=0;
 for(const task of ['generation','editing'])for(const calls of [1,6]){
  await page.locator('[data-image-task]').selectOption(task);await page.locator('[data-image-calls]').selectOption(String(calls));
  const table=expectedTables[task],current=calls===6?table.six:table.one,digits=task==='generation'?4:3;
  const rendered=await page.locator('[data-image-quality]').evaluateAll(rows=>rows.map(row=>[...row.querySelectorAll('td')].map(x=>x.textContent)));
  assert(rendered.length===current.length,'quality rows');
  for(let i=0;i<current.length;i++){
   const difference=current[i]-table.base[i];assert(rendered[i][0]===table.base[i].toFixed(digits)&&rendered[i][1]===current[i].toFixed(digits)&&rendered[i][2]===(difference>0?'+':'')+difference.toFixed(digits),'quality cell '+task+i);qualityCells+=3;
  }
  for(const c of [1,3,10])for(const a of [0,20,200]){
   await range('[data-image-unit]',c);await range('[data-image-fixed]',a);const before=task==='generation'?100:132;
   const expected=((a+before*c)/(a+calls*c)).toFixed(2)+'×';assert(await page.locator('[data-image-request-ratio]').innerText()===expected,'complete cost ratio');assert(await page.locator('[data-image-nfe-ratio]').innerText()===(before/calls).toFixed(2)+'×','NFE ratio');assert(await page.locator('[data-image-new-cost]').innerText()===String(a+calls*c),'total cost');costRows.push({task,calls,c,a,expected});
  }
 }
 await page.locator('[data-image-reset]').click();assert(await page.locator('[data-image-request-ratio]').innerText()==='4.62×','cost reset');
 await page.locator('[data-image-no-fixed]').click();assert(await page.locator('[data-image-request-ratio]').innerText()==='16.67×','zero overhead');
 await page.locator('[data-image-fixed]').focus();await page.locator('[data-image-fixed]').press('ArrowRight');assert(await page.locator('[data-image-fixed]').inputValue()==='10','cost keyboard');
 await page.locator('[data-image-reset]').click();
 return {passed:true,reward_cases:rewardRows.length,empty_judgment_modes:2,GSB_cases:gsbRows.length,cost_cases:costRows.length,quality_numeric_cells:qualityCells,keyboard_ranges:2,resets:true,rewardRows,gsbRows,costRows,audit:page.__seedImageAudit};
}
