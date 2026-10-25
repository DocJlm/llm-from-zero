async page => {
 const assert=(ok,m)=>{if(!ok)throw Error(m)},base='http://127.0.0.1:4215/llm-from-zero',root=page.locator('[data-hidden-branch]'),states=[];
 await page.goto(base+'/zh-cn/labs/doorway-world');await root.locator('[data-control="hidden-camera"]').waitFor();
 if(!page.__worldAudit){page.__worldAudit={errors:[],console:[],failed:[],badResponses:[]};page.on('pageerror',e=>page.__worldAudit.errors.push(String(e)));page.on('console',m=>{if(m.type()==='error')page.__worldAudit.console.push(m.text())});page.on('requestfailed',r=>page.__worldAudit.failed.push({url:r.url(),failure:r.failure()}));page.on('response',r=>{if(r.status()>=400)page.__worldAudit.badResponses.push({url:r.url(),status:r.status()})})}
 const data=await (await page.request.get(base+'/labs/155-doorway-world/interactive/index.json')).json();
 for(const v of data.views){
  await root.locator('[data-control="hidden-camera"]').selectOption(v.id);
  const expected=[...data.truths.map(t=>'/llm-from-zero'+t.frames[v.id]),'/llm-from-zero'+data.truths[1].frames[v.id]];
  await page.waitForFunction(urls=>{const imgs=[...document.querySelectorAll('[data-hidden-branch] img')];return imgs.length===3&&imgs.every((im,i)=>im.getAttribute('src')===urls[i]&&im.complete&&im.naturalWidth===96&&!im.classList.contains('pending'))},expected);
  states.push({camera:v.id,images:expected,evidence:await root.locator('[data-value="hidden-evidence"]').innerText()});
 }
 const range=root.locator('[data-control="hidden-probability"]'),math=[];
 for(const p of [0,25,50,75,100]){
  await range.evaluate((el,value)=>{el.value=String(value);el.dispatchEvent(new Event('input',{bubbles:true}))},p);
  const q=p/100,brier=((q*q+(1-q)*(1-q))/2).toFixed(4),bce=p===0||p===100?'∞':(-(Math.log(q)+Math.log1p(-q))/2).toFixed(4);
  await page.waitForFunction(({brier,bce})=>document.querySelector('[data-value="hidden-brier"]').textContent===brier&&document.querySelector('[data-value="hidden-bce"]').textContent===bce,{brier,bce});
  assert((await root.locator('[data-value="hidden-accuracy"]').innerText())==='50%','paired hard accuracy');math.push({p,brier,bce});
 }
 // Exercise actual keyboard controls as well as native input events used above.
 await range.focus();await range.press('Home');assert(await range.inputValue()==='0','keyboard Home');await range.press('End');assert(await range.inputValue()==='100','keyboard End');
 assert((await root.locator('[data-value="hidden-saved"]').innerText())==='有书架','saved hypothesis did not follow p changes');
 await range.evaluate(el=>{el.value='50';el.dispatchEvent(new Event('input',{bubbles:true}))});
 const draws=[];
 for(let i=0;i<16;i++){
  await root.locator('[data-control="hidden-draw"]').selectOption(String(i));await root.locator('[data-action="save-world"]').click();
  const label=i<8?'有书架':'空墙';assert((await root.locator('[data-value="hidden-saved"]').innerText())===label,'fixed draw '+i);draws.push({i,label});
 }
 await root.getByRole('button',{name:'补看侧面 C1',exact:true}).click();assert((await root.locator('[data-value="hidden-saved"]').innerText())==='空墙','camera cannot resample');
 await root.getByRole('button',{name:'站回入口 C0',exact:true}).click();assert((await root.locator('[data-value="hidden-saved"]').innerText())==='空墙','revisit cannot resample');
 await root.getByRole('button',{name:'恢复入口与50%起点',exact:true}).click();assert(await range.inputValue()==='50'&&(await root.locator('[data-value="hidden-saved"]').innerText())==='有书架','reset');
 await root.locator('.camera-map summary').click();assert(await root.locator('svg').isVisible(),'camera map');
 return {passed:true,camera_states:states.length,math_states:math.length,sample_states:draws.length,keyboard:true,saved_branch_preserved:true,states,math,draws,errors:page.__worldAudit};
}
