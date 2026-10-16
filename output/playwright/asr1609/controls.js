async page => {
 const checks=[],w=m=>page.locator('[data-asr-mode="'+m+'"]');
 const raw=async m=>JSON.parse(await w(m).locator('.raw-record pre').textContent());
 const near=(a,b)=>{if(Math.abs(a-b)>1e-11)throw Error(a+' != '+b)};
 const button=(m,name)=>w(m).getByRole('button',{name,exact:true});
 const select=async(m,name,value)=>{await w(m).getByRole('combobox',{name,exact:true}).selectOption(value);};
 const stat=async m=>await w(m).locator('.stats').innerText();
 try {
 await page.setViewportSize({width:1440,height:1000});
 for(const d of await page.locator('.speech-lab .raw-record[open] summary').all())await d.click();
 await button('collapse','清空').click();
 for(const name of ['追加 看','追加 _','追加 看'])await button('collapse',name).click();
 let r=await raw('collapse');if(JSON.stringify(r.label)!=='[1,1]'||JSON.stringify(r.wrong_order)!=='[1]')throw Error('collapse order');
 await button('collapse','载入练习甲').click();r=await raw('collapse');if(JSON.stringify(r.label)!=='[1,1,2]')throw Error('exercise A');
 await button('collapse','撤回一帧').click();await button('collapse','追加 ␠').click();r=await raw('collapse');if(r.label.at(-1)!==3)throw Error('ordinary space');checks.push({collapse:r});
 for(const m of ['paths','posterior'])for(const steps of ['2','3'])for(const target of ['0','1','2','3']){
  await select(m,'有效步数',steps);await select(m,'目标',target);r=await raw(m);near(r.mass,r.dpMass);
  if(steps==='2'&&target==='1'){if(r.mass!==0||r.posterior!==null||!((await stat(m)).includes('+∞')))throw Error('impossible');}
  if(steps==='3'&&target==='0')near(r.mass,.42);
  if(steps==='3'&&target==='3')near(r.mass,.02);
  checks.push({mode:m,steps,target,mass:r.mass});
 }
 await select('posterior','目标','0');await select('posterior','查看时间','2');await select('posterior','有效步数','2');if(await w('posterior').getByRole('combobox',{name:'查看时间',exact:true}).inputValue()!=='1')throw Error('time clamp');
 await select('paths','有效步数','3');await select('paths','目标','0');await select('posterior','有效步数','3');
 for(const key of ['greedy_misses','beam1_differs']){
  await select('search','两步算例',key);
  const values=await w('search').getByRole('combobox',{name:'保存的搜索策略',exact:true}).locator('option').evaluateAll(es=>es.map(e=>e.value));
  for(const value of values){await select('search','保存的搜索策略',value);r=await raw('search');checks.push({search:key,width:value,stats:await stat('search'),best:r.saved_search.best});}
 }
 await select('search','两步算例','beam1_differs');await select('search','保存的搜索策略','beam1');
 for(let i=0;i<4;i++){await select('tokens','原文',String(i));r=await raw('tokens');if(!r.tokenizer.ok)throw Error('token roundtrip');checks.push({token:i,text:r.tokenizer.text,count:r.tokenizer.tokens.length});}
 const slider=w('tokens').getByRole('slider');await slider.press('End');r=await raw('tokens');near(r.absolute_time.start,61.08);await slider.press('Home');r=await raw('tokens');near(r.absolute_time.start,1.08);for(let i=0;i<3;i++)await slider.press('ArrowRight');await select('tokens','原文','0');
 const expected={L06:['65秒','65秒','3'],L07:['65秒','45秒','3'],L08:['40秒','40秒','2'],L09:['40秒','30秒','2'],L01:['10秒','10秒','3'],L12a:['12秒','12秒','2'],L15:['65秒','35秒','4']};
 for(const [key,values]of Object.entries(expected)){await select('windows','场景',key);const actual=await w('windows').locator('.stats strong').allTextContents();if(JSON.stringify(actual)!==JSON.stringify(values))throw Error(key+JSON.stringify(actual));checks.push({control:key,stats:actual});}
 await select('windows','场景','L15');
 let comparisons=0;
 for(let i=1;i<=12;i++){
  const key='T'+String(i).padStart(2,'0');await select('metrics','作者文字对',key);
  const values=await w('metrics').getByRole('combobox',{name:'已保存的评分政策',exact:true}).locator('option').evaluateAll(es=>es.map(e=>e.value));
  for(const value of values){await select('metrics','已保存的评分政策',value);r=await raw('metrics');const a=r.alignment,display=await w('metrics').locator('.stats strong').last().textContent(),expect=a.rate===null?'未定义':(a.rate*100).toFixed(2)+'%';if(display!==expect)throw Error('metric display '+key);checks.push({pair:key,policy:value,N:a.N,S:a.S,D:a.D,I:a.I,display});comparisons++;}
 }
 if(comparisons!==25)throw Error('metric combination count '+comparisons);
 await select('metrics','作者文字对','T01');await select('metrics','已保存的评分政策','whisper_basic_no_space_codepoints');
 for(const [key,rate]of [['first_success',3/11],['last_success',2/11],['explicit_failure_E',3/11],['actual_empty_E',7/15]]){await select('coverage','记录与选择政策',key);r=await raw('coverage');near(r.scored_subset.rate,rate);checks.push({corpus:key,stats:await stat('coverage'),E:r.rows.at(-1)});}
 await select('coverage','记录与选择政策','first_success');
 await page.context().grantPermissions(['clipboard-read','clipboard-write']);
 for(const mode of ['collapse','paths','posterior','search','tokens','windows','metrics','coverage']){
  await w(mode).locator('.raw-record summary').click();const expected=await w(mode).locator('.raw-record pre').textContent();await button(mode,'复制当前记录').click();const copied=await page.evaluate(()=>navigator.clipboard.readText());if(copied.replaceAll('\r\n','\n')!==expected)throw Error('copy '+mode);await w(mode).locator('.raw-record summary').click();checks.push({copy:mode,characters:copied.length});
 }
 await page.evaluate(()=>{window.originalASRWrite=navigator.clipboard.writeText.bind(navigator.clipboard);navigator.clipboard.writeText=()=>Promise.reject(new Error('intentional QA denial'));});
 await button('collapse','复制当前记录').click();const fallback=await w('collapse').getByRole('status').textContent();if(!fallback.includes('手动复制'))throw Error('clipboard fallback');await page.evaluate(()=>{navigator.clipboard.writeText=window.originalASRWrite;delete window.originalASRWrite;});
 checks.push({clipboardFailureFallback:fallback});return{passed:true,checks};
 }catch(e){console.log(JSON.stringify({passed:false,checks,error:String(e)}));throw e;}
}
