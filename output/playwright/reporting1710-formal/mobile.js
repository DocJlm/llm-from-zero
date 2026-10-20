async page => {
 const checks=[],shots=[];
 const a=page.getByRole('region',{name:'数字相符，这句话就成立了吗？',exact:true});
 const b=page.getByRole('region',{name:'“提高了多少”，究竟在数什么？',exact:true});
 const align=loc=>loc.evaluate(el=>window.scrollTo({top:el.getBoundingClientRect().top+scrollY-110,behavior:'instant'}));
 const shot=async name=>{shots.push(name);await page.screenshot({path:'output/playwright/reporting1710-formal/'+name,animations:'disabled'})};
 for(const c of [{width:390,dark:false},{width:320,dark:true}]){
  await page.setViewportSize({width:1280,height:960});
  if(await page.evaluate(()=>document.documentElement.classList.contains('dark'))!==c.dark)await page.getByRole('switch',{name:/切换为/}).click();
  await page.setViewportSize({width:c.width,height:844});
  await page.waitForFunction(()=>{const s=document.querySelector('.VPSidebar');return !s||getComputedStyle(s).display==='none'||s.getBoundingClientRect().right<=1},{},{timeout:5000});
  const accent=await a.evaluate(el=>getComputedStyle(el).getPropertyValue('--rr-accent').trim());
  if(accent!==(c.dark?'#8bcfc0':'#24615c'))throw Error('theme accent '+accent);
  await a.getByRole('combobox',{name:'选择待核句',exact:true}).selectOption('C10');
  await align(a);await shot('mobile-'+c.width+'-claim.png');
  await a.getByRole('button',{name:'展开作者讲评',exact:true}).click();
  await align(a.locator('.rr-review'));await shot('mobile-'+c.width+'-review.png');
  await b.getByRole('combobox',{name:'材料分区',exact:true}).selectOption('confirmation');
  await b.getByRole('combobox',{name:'统计口径',exact:true}).selectOption('complete');
  await align(b);await shot('mobile-'+c.width+'-denominators.png');
  const layout=await page.evaluate(()=>({viewport:innerWidth,width:document.documentElement.scrollWidth,dark:document.documentElement.classList.contains('dark'),
    controls:[...document.querySelectorAll('.research-reporting select,.research-reporting button,.research-reporting summary')].filter(e=>e.getBoundingClientRect().height).map(e=>({tag:e.tagName,height:e.getBoundingClientRect().height,width:e.getBoundingClientRect().width}))}));
  if(layout.width>layout.viewport+1||layout.dark!==c.dark||layout.controls.some(e=>e.height<43))throw Error('mobile layout '+JSON.stringify(layout));
  checks.push({...layout,accent});
  await a.getByRole('button',{name:'复位本例',exact:true}).click();
 }
 await page.setViewportSize({width:1280,height:960});
 if(await page.evaluate(()=>document.documentElement.classList.contains('dark')))await page.getByRole('switch',{name:/切换为/}).click();
 await b.getByRole('button',{name:'复位本例',exact:true}).click();
 return {passed:true,counts:{viewports:checks.length},checks,shots,diagnostics:page.reportingQA};
}
