async page => {
 const base='http://127.0.0.1:4220/llm-from-zero/zh-cn/',assert=(ok,m)=>{if(!ok)throw Error(m)},rows=[];
 if(!page.__deliveryAudit){const a=page.__deliveryAudit={errors:[],console:[],failed:[],badResponses:[]};page.on('pageerror',e=>a.errors.push(String(e)));page.on('console',m=>{if(['error','warning'].includes(m.type()))a.console.push({type:m.type(),text:m.text()})});page.on('requestfailed',r=>a.failed.push({url:r.url(),failure:r.failure()}));page.on('response',r=>{if(r.status()>=400)a.badResponses.push({url:r.url(),status:r.status()})})}
 await page.goto(base+'models/seed-2x-agents');const widget=page.locator('[data-delivery-repeat]');await widget.waitFor();
 const verify=async(expected,label)=>{const text=await page.locator('[data-value="repeat-result"]').innerText();for(const item of expected)assert(text.includes(item),label+' '+text);rows.push({label,text})};
 await verify(['6 / 9','2 / 3'],'initial');await widget.getByRole('button',{name:'乙：每项成功两次',exact:true}).click();await verify(['6 / 9','3 / 3','0 / 3'],'variable');
 await widget.getByRole('button',{name:'全部失败',exact:true}).click();await verify(['0 / 9','0 / 3'],'all fail');
 const first=widget.getByRole('button',{name:'任务一，第1次：失败',exact:true});await first.click();await verify(['1 / 9','1 / 3','0 / 3'],'mouse');
 await widget.getByRole('button',{name:'任务一，第2次：失败',exact:true}).focus();await page.keyboard.press('Space');await verify(['2 / 9','1 / 3','0 / 3'],'space');
 await widget.getByRole('button',{name:'任务一，第3次：失败',exact:true}).focus();await page.keyboard.press('Enter');await verify(['3 / 9','1 / 3'],'enter');
 assert(await widget.getByRole('button',{pressed:true}).count()===3,'pressed state');
 await widget.getByRole('button',{name:'甲：两项始终成功',exact:true}).click();await page.reload();await widget.waitFor();await verify(['6 / 9','2 / 3'],'reload');
 await page.goto(base+'papers/seed-2x-evidence');const slider=page.locator('[data-control="delivery-threshold"]');await slider.waitFor();
 const checkThreshold=async(t,n)=>{assert(await slider.inputValue()===String(t),'slider '+t);const text=await page.locator('[data-value="rubric-result"]').innerText();assert(text.includes('26 / 40')&&text.includes('65.00%')&&text.includes('61.25%')&&text.includes(n+' / 4'),'threshold '+t+' '+text);rows.push({threshold:t,qualified:n,text})};
 await checkThreshold(70,2);await slider.focus();await slider.press('Home');await checkThreshold(0,4);
 for(const [t,n] of [[30,3],[50,3],[70,2],[90,2],[95,2],[100,1]]){await slider.press('Home');for(let i=0;i<t/5;i++)await slider.press('ArrowRight');await checkThreshold(t,n)}
 await page.reload();await slider.waitFor();await checkThreshold(70,2);
 return {passed:true,repeat_checks:7,threshold_checks:9,keyboard_mouse_and_reload:true,rows,audit:page.__deliveryAudit};
}
