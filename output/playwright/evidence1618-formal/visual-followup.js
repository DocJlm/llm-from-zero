async page => {
  const diagnostics={errors:[],console:[],badResponses:[]},checks=[];
  page.on('pageerror',e=>diagnostics.errors.push(String(e)));page.on('console',m=>{if(['error','warning'].includes(m.type()))diagnostics.console.push(m.text())});page.on('response',r=>{if(r.status()>=400)diagnostics.badResponses.push(r.url())});
  const settle=async()=>{await page.evaluate(()=>scrollTo({top:0,behavior:'instant'}));await page.evaluate(()=>document.fonts.ready);await page.waitForFunction(()=>scrollY===0&&document.querySelector('.VPNav').getBoundingClientRect().top===0&&document.querySelector('.vp-doc h1').getBoundingClientRect().top>100&&document.querySelector('.vp-doc h1').getBoundingClientRect().top<500,{},{timeout:10000});await page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))))};
  const metrics=()=>page.evaluate(()=>({y:scrollY,title:document.querySelector('.vp-doc h1').textContent,titleTop:document.querySelector('.vp-doc h1').getBoundingClientRect().top,navTop:document.querySelector('.VPNav').getBoundingClientRect().top,animations:document.getAnimations().map(a=>({state:a.playState,type:a.constructor.name}))}));
  await page.setViewportSize({width:1440,height:1000});await page.reload();await settle();checks.push({direct:await metrics()});
  await page.screenshot({path:'output/playwright/evidence1618-formal/lab-desktop-direct-v2.png',animations:'disabled'});
  const banner=await page.getByRole('banner').ariaSnapshot();if(!banner.includes('切换为深色'))throw Error('theme control absent');
  await page.getByRole('switch',{name:'切换为深色',exact:true}).click();await page.setViewportSize({width:320,height:900});await page.waitForFunction(()=>document.querySelector('.VPSidebar').getBoundingClientRect().right<=1,{},{timeout:10000});
  await page.setViewportSize({width:1440,height:1000});await page.getByRole('switch',{name:'切换为浅色',exact:true}).click();
  await page.locator('.vp-doc').getByRole('link',{name:'主线第8节',exact:true}).click();await page.waitForURL('**/course/16-multimodal/multimodal-evidence-assistant#*');
  await page.getByRole('navigation',{name:'相关讲解与实验',exact:true}).getByRole('link',{name:'做一份能回看原件的证据笔记',exact:true}).click();await page.waitForURL('**/labs/multimodal-evidence-assistant');await settle();checks.push({roundtrip:await metrics()});
  await page.screenshot({path:'output/playwright/evidence1618-formal/lab-desktop-roundtrip-v2.png',animations:'disabled'});
  page.evidenceFollowup=diagnostics;return {passed:Object.values(diagnostics).every(a=>!a.length),checks,diagnostics,scope:'fresh direct load and theme/viewport/anchor roundtrip; captured with finite animations fast-forwarded, no source edit'};
}
