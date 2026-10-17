async page => {
  const checks=[],shots=[],assert=(ok,m)=>{if(!ok)throw Error(m)};
  try {
    await page.getByRole('button',{name:'这一页',exact:true}).click();
    const target=page.getByRole('link',{name:'8. 把公式接成一组完整实验',exact:true});
    let selected=null;
    for(const e of await target.all())if(await e.isVisible()){selected=e;break}
    assert(selected,'visible mobile outline section8');
    await selected.scrollIntoViewIfNeeded();
    await page.screenshot({path:'output/playwright/diffusion1612-formal/mobile-outline.png',fullPage:false});shots.push('output/playwright/diffusion1612-formal/mobile-outline.png');
    await selected.click();await page.waitForFunction(()=>location.hash.startsWith('#_8-'));
    await page.waitForFunction(()=>{const e=document.getElementById(decodeURIComponent(location.hash.slice(1)));return e&&e.getBoundingClientRect().top>=50&&e.getBoundingClientRect().top<300});
    const anchor=await page.evaluate(()=>({hash:location.hash,top:document.getElementById(decodeURIComponent(location.hash.slice(1))).getBoundingClientRect().top}));checks.push({mobileOutlineJump:anchor});
    await page.screenshot({path:'output/playwright/diffusion1612-formal/mobile-section8.png',fullPage:false});shots.push('output/playwright/diffusion1612-formal/mobile-section8.png');
    await page.getByRole('button',{name:'目录',exact:true}).click();
    assert(await page.getByRole('button',{name:'目录',exact:true}).getAttribute('aria-expanded')==='true','sidebar opens');
    const nav=page.getByRole('navigation',{name:'Sidebar Navigation',exact:true});
    const snapshot=await nav.ariaSnapshot();assert(snapshot.includes('从噪声到图片，扩散在学什么'),'fresh sidebar current chapter');
    await nav.getByRole('link',{name:'从噪声到图片，扩散在学什么',exact:true}).click();
    await page.waitForFunction(()=>[...document.querySelectorAll('button')].some(e=>e.textContent.trim()==='目录'&&e.getAttribute('aria-expanded')==='false'));
    assert(page.url().includes('/image-diffusion'),'current chapter retained');checks.push({mobileSidebarCurrentLink:true,closedAfterClick:true});
    assert(Object.values(page.formalDiffusionQA).every(a=>a.length===0),'diagnostics');return {passed:true,checks,shots,diagnostics:page.formalDiffusionQA};
  }catch(error){return {passed:false,error:String(error),checks,shots,diagnostics:page.formalDiffusionQA}}
}
