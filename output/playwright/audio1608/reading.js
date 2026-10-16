async (page) => {
 const checks=[],shots=[]; const w=m=>page.locator('.audio-input-lab[data-mode="'+m+'"]');
 const shot=async(m,name)=>{
   const node=w(m);await node.scrollIntoViewIfNeeded();await page.waitForTimeout(250);
   const path='output/playwright/audio1608/'+name+'.png';
   await node.screenshot({path,animations:'disabled',style:'.VPNav,.VPLocalNav,.reading-progress {visibility:hidden !important}'});shots.push(path);
 };
 const layout=async(label)=>{const r=await page.evaluate(()=>({width:innerWidth,root:document.documentElement.scrollWidth,math:document.querySelectorAll('.vp-doc .katex').length,displays:document.querySelectorAll('.vp-doc .katex-display').length,badMath:Array.from(document.querySelectorAll('.vp-doc .katex')).filter(e=>e.getBoundingClientRect().width<=0||e.getBoundingClientRect().height<=0).length,widgets:Array.from(document.querySelectorAll('.audio-input-lab')).map(e=>({mode:e.dataset.mode,width:e.getBoundingClientRect().width,scroll:e.scrollWidth,client:e.clientWidth}))}));if(r.root>r.width||r.badMath||r.math!==265||r.displays!==71||r.widgets.some(x=>x.scroll>x.client+1))throw Error(label+JSON.stringify(r));checks.push({label,...r});};
 try {
  const answers=page.locator('.vp-doc summary').filter({hasText:/^查看解答$/});if(await answers.count()!==6)throw Error('answers');
  for(let i=0;i<6;i++){await answers.nth(i).click();const detail=answers.nth(i).locator('..');if(!(await detail.getAttribute('open')!==null))throw Error('answer not open');checks.push({answer:i+1,characters:(await detail.innerText()).length});}
  await layout('desktop1440x1000 all answers open');
  await shot('timing','desktop-timing-clean');
  await w('codec').getByRole('button',{name:'逐层补残差',exact:true}).click();await shot('codec','desktop-rvq-clean');
  await page.getByRole('switch',{name:'切换为深色',exact:true}).click();
  if(!await page.locator('html').evaluate(e=>e.classList.contains('dark')))throw Error('dark');await shot('codec','desktop-rvq-dark');
  await page.getByRole('switch',{name:'切换为浅色',exact:true}).click();
  await page.setViewportSize({width:390,height:844});await layout('mobile390x844 all answers open');
  await w('trace').locator('details.raw summary').click();
  await w('resample').getByRole('button',{name:'48k降到16k',exact:true}).click();
  await w('channels').getByRole('combobox').selectOption('stereo');
  await w('masks').getByRole('button',{name:'窗口与卷积几何',exact:true}).click();
  for(const m of ['timing','resample','channels','windows','mel','codec','masks','trace'])await shot(m,'mobile-'+m);
  const overflow=await page.locator('.vp-doc .katex-display').evaluateAll(es=>es.map((e,i)=>({i,client:e.clientWidth,scroll:e.scrollWidth,tabindex:e.tabIndex})).filter(e=>e.scroll>e.client+2));
  for(const r of overflow){const el=page.locator('.vp-doc .katex-display').nth(r.i);if(r.tabindex!==0)throw Error('math not keyboard focusable');await el.focus();await el.press('ArrowRight');await page.waitForTimeout(180);const moved=await el.evaluate(e=>e.scrollLeft);if(moved<=0)throw Error('math scroll failed '+r.i);checks.push({mathScroll:r.i,moved});}
  for(const m of ['mel','codec','masks']){const region=w(m).locator('.scroll');const geometry=await region.evaluate(e=>({scroll:e.scrollWidth,client:e.clientWidth,tab:e.tabIndex}));if(geometry.scroll>geometry.client+2){await region.focus();await region.press('ArrowRight');await page.waitForTimeout(180);const moved=await region.evaluate(e=>e.scrollLeft);if(moved<=0)throw Error('table keyboard scroll '+m);checks.push({tableScroll:m,moved});}}
  await page.getByRole('button',{name:'阅读设置',exact:true}).click();const font=page.locator('#reading-preferences input').first();await font.press('End');
  if(await font.inputValue()!=='22')throw Error('font slider');await layout('mobile font22');
  await page.getByRole('button',{name:'恢复默认',exact:true}).click();await page.keyboard.press('Escape');
  const save=page.getByRole('button',{name:'收藏本篇',exact:true});await save.click();
  await page.evaluate(()=>window.scrollTo(0,20000));await page.waitForTimeout(400);
  const before=await page.evaluate(()=>({y:scrollY,bookmark:JSON.parse(localStorage.getItem('llm0-reading-bookmark:'+location.pathname)||'null')}));
  if(!before.bookmark||Math.abs(before.bookmark.scrollY-before.y)>2)throw Error('bookmark save');
  await page.reload();await page.waitForTimeout(600);
  const after=await page.evaluate(()=>({y:scrollY,bookmark:JSON.parse(localStorage.getItem('llm0-reading-bookmark:'+location.pathname)||'null')}));
  if(Math.abs(after.y-before.y)>3||!await page.getByRole('button',{name:'已收藏',exact:true}).count())throw Error('restore');checks.push({persistence:{before,after}});
  await page.getByRole('button',{name:'已收藏',exact:true}).click();
  const progress=page.locator('.reading-progress');await progress.press('Enter');await page.waitForTimeout(1500);const top=await page.evaluate(()=>scrollY);if(top!==0)throw Error('back to top '+top);checks.push({progressKeyboardTop:top});
  return {passed:true,checks,screenshots:shots,limits:'Screenshot-only style hides fixed navigation/progress overlays; no human listening or device hardware testing.'};
 }catch(error){console.log(JSON.stringify({passed:false,checks,shots,error:String(error)}));throw error;}
}
