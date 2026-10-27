async page => {
 const assert=(v,m)=>{if(!v)throw Error(m)},base='http://127.0.0.1:4230/llm-from-zero/zh-cn/';
 await page.goto(base+'papers/depth-anything-3');await page.locator('[data-spatial-camera]').waitFor();await page.locator('[data-spatial-evaluation]').waitFor();
 const set=async(s,v)=>{await page.locator(s).evaluate((e,v)=>{e.value=String(v);e.dispatchEvent(new Event('input',{bubbles:true}))},v);await page.waitForTimeout(40)};
 assert(await page.locator('[data-camera-local]').innerText()==='2，1，2','default point');assert(await page.locator('[data-camera-range]').innerText()==='3','default range');
 await page.locator('[data-camera-wrong]').check();assert((await page.locator('[data-camera-error]').innerText()).includes('相差1'),'wrong unit ray');
 await page.locator('[data-camera-advanced] summary').click();
 const cameraCases=[];
 for(const [yaw,tx,ty,tz,fx,fy,cx,cy,u,v,z] of [[30,2,-1,3,3,2,.5,1,2,3,2],[-90,-2,1,0,1,4,2,.5,6,0,3],[90,0,0,0,5,1,0,2,1,4,.5]]){
  for(const [key,value] of Object.entries({yaw,tx,ty,tz,fx,fy,cx,cy,u,v,depth:z}))await set('[data-camera-input="'+key+'"]',value);
  const c=[z*(u-cx)/fx,z*(v-cy)/fy,z],a=yaw*Math.PI/180,w=[Math.cos(a)*c[0]+Math.sin(a)*c[2]+tx,c[1]+ty,-Math.sin(a)*c[0]+Math.cos(a)*c[2]+tz];
  const parse=s=>s.split('，').map(Number),actual=parse(await page.locator('[data-camera-world]').innerText());assert(actual.every((x,i)=>Math.abs(x-w[i])<.0006),'world oracle');
  await page.locator('[data-camera-convention]').selectOption('w2c');const inverse=parse(await page.locator('[data-camera-world]').innerText());assert(inverse.every((x,i)=>Math.abs(x-actual[i])<.0006),'convention preserves point');
  cameraCases.push({input:{yaw,tx,ty,tz,fx,fy,cx,cy,u,v,z},actual,expected:w});await page.locator('[data-camera-convention]').selectOption('c2w');
 }
 await page.locator('[data-camera-reset]').click();await page.locator('[data-camera-input="u"]').focus();await page.keyboard.press('ArrowRight');assert(await page.locator('[data-camera-input="u"]').inputValue()==='2.25','native range keyboard');await page.locator('[data-camera-reset]').click();
 const metricCases=[];
 for(const [observation,p,r,f] of [['complete','100.0%','100.0%','100.0%'],['missing','100.0%','66.7%','80.0%'],['extra','75.0%','100.0%','85.7%']]){
  await page.locator('[data-eval-observation]').selectOption(observation);assert(await page.locator('[data-eval-precision]').innerText()===p,'precision '+observation);assert(await page.locator('[data-eval-recall]').innerText()===r,'recall '+observation);assert(await page.locator('[data-eval-f1]').innerText()===f,'F1 '+observation);metricCases.push({observation,p,r,f});
 }
 for(const observation of ['invalid','empty']){await page.locator('[data-eval-observation]').selectOption(observation);await page.locator('[data-eval-failure]').waitFor();assert(await page.locator('[data-eval-f1]').innerText()==='无有效分数','failure score');metricCases.push({observation,status:'failed'})}
 await page.locator('[data-eval-reset]').click();await page.locator('[data-eval-aligned]').uncheck();assert(Number((await page.locator('[data-eval-distance]').innerText()).replace(' 米',''))>.5,'raw mismatch');await page.locator('[data-eval-aligned]').check();
 await page.locator('[data-eval-observation]').selectOption('complete');await set('[data-eval-input="yaw"]',0);await set('[data-eval-input="scale"]',1);await set('[data-eval-input="tx"]',0);await set('[data-eval-input="noise"]',.25);assert(await page.locator('[data-eval-f1]').innerText()==='0.0%','strict equality endpoint');await set('[data-eval-input="threshold"]',.3);assert(await page.locator('[data-eval-f1]').innerText()==='100.0%','larger threshold');
 const aucCases=[];
 for(const [rotation,translation,t] of [[0,0,3],[3,0,3],[3.1,0,3],[2,4,5],[6,6,30]]){
  await set('[data-auc-rotation]',rotation);await set('[data-auc-translation]',translation);await page.locator('[data-auc-threshold]').selectOption(String(t));
  const es=[Math.max(rotation,translation),2.1,2.6];let value=0;for(const e of es)if(e<=t)value+=(t-Math.min(t-1,Math.floor(e)))/(3*t);
  const expected=(100*value).toFixed(1)+'%',actual=await page.locator('[data-auc-binned]').innerText();assert(actual===expected,'AUC '+expected+' '+actual);aucCases.push({rotation,translation,t,actual});
 }
 await page.locator('[data-eval-reset]').click();await page.setViewportSize({width:390,height:844});
 const scroll=page.locator('[data-spatial-camera] .ss-scroll');await scroll.scrollIntoViewIfNeeded();await scroll.evaluate(e=>{e.scrollLeft=0});await scroll.focus();await page.keyboard.press('ArrowRight');await page.keyboard.press('ArrowRight');await page.waitForTimeout(250);const moved=await scroll.evaluate(e=>({left:e.scrollLeft,max:e.scrollWidth-e.clientWidth}));assert(moved.max>0&&moved.left>0,'keyboard horizontal table');
 await page.screenshot({path:'output/playwright/seed-spatial-formal-v1/keyboard-table.png',animations:'disabled'});
 return {passed:true,cameraCases,metricCases,aucCases,native_keyboard_range:true,keyboard_table:moved,audit:page.__seedSpatialAudit};
}
