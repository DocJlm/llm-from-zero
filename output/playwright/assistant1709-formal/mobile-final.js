async page => {
 const shots=[],checks=[],a=page.getByRole('region',{name:'补上相邻段，关键数字还在吗？',exact:true}),b=page.getByRole('region',{name:'只看成功文件，会漏掉多少任务？',exact:true});
 const snap=async(name)=>{const path='output/playwright/assistant1709-formal/'+name;await page.screenshot({path,animations:'disabled'});shots.push(name)};
 const align=async locator=>locator.evaluate(el=>window.scrollTo({top:el.getBoundingClientRect().top+window.scrollY-110,behavior:'instant'}));
 for(const c of [{width:390,dark:false},{width:320,dark:true}]){
  await page.setViewportSize({width:1280,height:960});
  if(await page.evaluate(()=>document.documentElement.classList.contains('dark'))!==c.dark)await page.getByRole('switch',{name:/切换为/}).click();
  await page.setViewportSize({width:c.width,height:844});
  await page.waitForFunction(()=>{const s=document.querySelector('.VPSidebar');return !s||getComputedStyle(s).display==='none'||s.getBoundingClientRect().right<=1},{},{timeout:5000});
  const accent=await a.evaluate(el=>getComputedStyle(el).getPropertyValue('--ar-accent').trim());
  if(accent!==(c.dark?'#80c8bb':'#17645b'))throw Error('incorrect theme accent '+accent);
  await a.getByRole('button',{name:'复位本例',exact:true}).click();await align(a);await snap('final-mobile-'+c.width+'-selection-top.png');
  await a.getByRole('combobox',{name:'选择问题',exact:true}).selectOption('P05-comparison');
  await align(a.locator('.ar-columns'));await snap('final-mobile-'+c.width+'-selection-evidence.png');
  if(!(await a.locator('[data-value="coverage"]').textContent()).includes('3 / 3'))throw Error('mobile selection result');
  await b.getByRole('button',{name:'复位本例',exact:true}).click();await align(b);await snap('final-mobile-'+c.width+'-state-top.png');
  await align(b.locator('.ar-answer'));await snap('final-mobile-'+c.width+'-state-note.png');
  await b.getByRole('combobox',{name:'设备计划',exact:true}).selectOption('gpu-fp32');
  await align(b.locator('.ar-controls'));await snap('final-mobile-'+c.width+'-state-empty.png');
  const layout=await page.evaluate(()=>({viewport:innerWidth,width:document.documentElement.scrollWidth,
    controls:[...document.querySelectorAll('.assistant-research input,.assistant-research select,.assistant-research button')].map(e=>({tag:e.tagName,height:e.getBoundingClientRect().height,width:e.getBoundingClientRect().width})),
    dark:document.documentElement.classList.contains('dark')}));
  if(layout.width>layout.viewport+1||layout.dark!==c.dark||layout.controls.some(e=>e.height<43))throw Error('mobile layout '+JSON.stringify(layout));
  checks.push(layout);
 }
 await page.setViewportSize({width:1280,height:960});
 if(await page.evaluate(()=>document.documentElement.classList.contains('dark')))await page.getByRole('switch',{name:/切换为/}).click();
 await a.getByRole('button',{name:'复位本例',exact:true}).click();await b.getByRole('button',{name:'复位本例',exact:true}).click();
 return {passed:true,counts:{viewports:checks.length},checks,shots,diagnostics:page.assistantQA};
}
