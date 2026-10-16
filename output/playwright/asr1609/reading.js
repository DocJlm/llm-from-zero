async page => {
 const checks=[],shots=[],w=m=>page.locator('[data-asr-mode="'+m+'"]');
 const capture=async(mode,name,extra=0)=>{const e=w(mode);await e.evaluate(e=>e.scrollIntoView({block:'start',behavior:'instant'}));await page.evaluate(y=>window.scrollBy(0,y),-130+extra);await page.waitForTimeout(180);const path='output/playwright/asr1609/'+name+'.png';await page.screenshot({path,fullPage:false});shots.push({path,mode,box:await e.boundingBox()});};
 const layout=async label=>{
  const r=await page.evaluate(()=>({width:innerWidth,root:document.documentElement.scrollWidth,math:document.querySelectorAll('.vp-doc .katex').length,display:document.querySelectorAll('.vp-doc .katex-display').length,badMath:[...document.querySelectorAll('.vp-doc .katex')].filter(e=>e.getBoundingClientRect().width<=0||e.getBoundingClientRect().height<=0).length,widgets:[...document.querySelectorAll('.speech-lab')].map(e=>({mode:e.dataset.asrMode,client:e.clientWidth,scroll:e.scrollWidth}))}));
  if(r.root>r.width||r.math!==208||r.display!==72||r.badMath||r.widgets.some(w=>w.scroll>w.client+1))throw Error(label+JSON.stringify(r));checks.push({layout:label,...r});
 };
 try {
  const answers=page.locator('.vp-doc summary').filter({hasText:/^查看完整解答$/});if(await answers.count()!==6)throw Error('answers count');for(let i=0;i<6;i++){await answers.nth(i).click();if(await answers.nth(i).locator('..').getAttribute('open')===null)throw Error('answer '+i);}
  await layout('desktop1440x1000 answers open');
  for(const mode of ['collapse','paths','posterior','search','tokens','windows','metrics','coverage'])await capture(mode,'desktop-'+mode);
  await capture('windows','desktop-windows-bottom',630);
  await page.getByRole('switch',{name:'切换为深色',exact:true}).click();await capture('posterior','desktop-posterior-dark');await page.getByRole('switch',{name:'切换为浅色',exact:true}).click();
  await page.setViewportSize({width:390,height:844});await layout('mobile390x844 answers open');
  for(const mode of ['paths','windows','metrics','coverage']){await capture(mode,'mobile-'+mode);await capture(mode,'mobile-'+mode+'-bottom',610);}
  const overflowing=await page.locator('.vp-doc .katex-display').evaluateAll(es=>es.map((e,i)=>({i,width:e.clientWidth,scroll:e.scrollWidth,tab:e.tabIndex})).filter(x=>x.scroll>x.width+2));
  for(const x of overflowing){const el=page.locator('.vp-doc .katex-display').nth(x.i);if(x.tab!==0)throw Error('math focus');await el.focus();await el.press('ArrowRight');await page.waitForTimeout(170);const moved=await el.evaluate(e=>e.scrollLeft);if(moved<=0)throw Error('math move '+x.i);checks.push({mathScroll:x.i,moved});}
  for(const mode of ['paths','posterior','search','windows','metrics','coverage']){
   const tables=w(mode).locator('.scroll-table');for(let i=0;i<await tables.count();i++){const el=tables.nth(i);const over=await el.evaluate(e=>e.scrollWidth>e.clientWidth+2);if(!over)continue;await el.focus();await el.press('ArrowRight');await page.waitForTimeout(170);const moved=await el.evaluate(e=>e.scrollLeft);if(moved<=0)throw Error('table move '+mode);checks.push({tableScroll:mode,index:i,moved});}
  }
  return{passed:true,answersOpened:6,checks,screenshots:shots};
 }catch(e){console.log(JSON.stringify({passed:false,checks,shots,error:String(e)}));throw e;}
}
