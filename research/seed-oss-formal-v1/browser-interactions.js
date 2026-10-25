async page => {
 const assert=(v,m)=>{if(!v)throw Error(m)},base='http://127.0.0.1:4218/llm-from-zero/zh-cn/',results=[];
 if(!page.__ossAudit){page.__ossAudit={errors:[],console:[],badResponses:[],failed:[]};
 page.on('pageerror',e=>page.__ossAudit.errors.push(String(e)));
 page.on('console',m=>{if(['warning','error'].includes(m.type()))page.__ossAudit.console.push(m.text())});
 page.on('response',r=>{if(r.status()>=400)page.__ossAudit.badResponses.push({url:r.url(),status:r.status()})});
 page.on('requestfailed',r=>page.__ossAudit.failed.push({url:r.url(),failure:r.failure()}));}
 await page.goto(base+'models/seed-oss');await page.waitForFunction(()=>!!document.querySelector('#app')?.__vue_app__);await page.waitForTimeout(300);const shape=page.locator('[data-oss-shape]');await shape.waitFor();
 assert((await shape.locator('[data-value="oss-cache"]').innerText()).includes('128 GiB'),'official512K');
 await shape.locator('[data-control="oss-batch"]').selectOption('4');assert((await shape.locator('[data-value="oss-cache"]').innerText()).includes('512 GiB'),'batch4');
 await shape.locator('[data-control="oss-context"]').selectOption('131072');assert((await shape.locator('[data-value="oss-cache"]').innerText()).includes('128 GiB'),'128Kbatch4');
 await shape.locator('[data-control="oss-model"]').selectOption('teaching');await shape.locator('[data-control="oss-batch"]').selectOption('1');assert((await shape.locator('[data-value="oss-cache"]').innerText()).includes('131,072 字节'),'smallFP32');
 assert((await shape.locator('[data-value="oss-shape"]').innerText()).includes('Q权重64×32'),'queryexpansion');
 await page.goto(base+'labs/two-counter');await page.waitForFunction(()=>!!document.querySelector('#app')?.__vue_app__);await page.waitForTimeout(300);const b=page.locator('[data-oss-budget]');await b.waitFor();
 for(const mode of ['U','S','F','H'])for(const budget of [0,3,7,16,32,64])for(const reflection of [false,true]){
  await b.locator('[data-control="oss-mode"]').selectOption(mode);
  if(mode!=='U')await b.locator('[data-control="oss-budget"]').selectOption(String(budget));
  await b.locator('[data-control="oss-reflection"]').setChecked(reflection);await b.getByRole('button',{name:'看完整结果',exact:true}).click();
  const tokens=await b.locator('.token-tape li').evaluateAll(xs=>xs.map(x=>({kind:x.className,token:x.querySelector('code').textContent}))),counts=await b.locator('[data-value="oss-counts"]').innerText(),result=await b.locator('[data-value="oss-script-result"]').innerText();
  const generated=tokens.filter(x=>x.kind==='generated').length;assert(generated<=(mode==='H'?budget:128),'cap');
  if(mode==='H'&&budget===0)assert(tokens.length===0&&result.includes('没有提交完整答案'),'H0');
  if(mode==='S'&&budget===0)assert(tokens[0].kind==='prefill'&&tokens[1].kind==='prefill'&&generated===5,'S0');
  if(mode==='F'&&budget===0)assert(tokens[0].kind==='forced'&&generated===4,'F0');
  if(mode==='F'&&budget===3)assert(result.includes('未写完的STATE'),'partialSTATE');
  if(mode==='U'&&reflection)assert(result.includes('误差：3'),'selfreport');
  results.push({mode,budget:mode==='U'?null:budget,reflection,generated,counts,result});
 }
 await b.locator('[data-control="oss-mode"]').selectOption('F');await b.locator('[data-control="oss-budget"]').selectOption('3');await b.locator('[data-control="oss-reflection"]').uncheck();
 await b.getByRole('button',{name:'从头看',exact:true}).click();assert(await b.locator('.token-tape li').count()===0,'reset');await b.getByRole('button',{name:'下一枚事件',exact:true}).click();assert(await b.locator('.token-tape li').count()===1,'next');
 const slider=b.locator('[data-control="oss-cursor"]');await slider.focus();await slider.press('End');assert((await b.locator('[data-value="oss-script-result"]').innerText()).includes('完整答案通过'),'keyboardEnd');await slider.press('Home');assert(await b.locator('.token-tape li').count()===0,'keyboardHome');await slider.press('ArrowRight');assert(await b.locator('.token-tape li').count()===1,'keyboardStep');await b.getByRole('button',{name:'看完整结果',exact:true}).click();
 for(const condition of ['U','S-0','F-0','H-0','S-16','F-16','H-16','S-32','F-32','H-32','S-64','F-64','H-64']){await b.locator('[data-control="oss-actual"]').selectOption(condition);assert((await b.locator('[data-value="oss-real"]').innerText()).includes('完整正确0/16，格式通过0/16'),'realdenominator')}
 const recovery=page.locator('[data-oss-recovery]');for(const [key,forward,positions] of [['continuous',528,643],['split',528,669],['interrupted',529,790]]){await recovery.locator('[data-control="oss-recovery"]').selectOption(key);const values=await recovery.locator('[data-value="oss-recovery-cost"] strong').allTextContents();assert(values[0]===String(forward)&&values[1]===String(positions),'actualcost')}
 return {passed:true,shape_checks:5,scripted_control_checks:48,distinct_scripted_cases_exercised:38,note:'U ignores budget; repeated U checks deliberately share the same events',actual_conditions:13,recovery_records:3,keyboard_event_controls:true,results,audit:page.__ossAudit};
}
