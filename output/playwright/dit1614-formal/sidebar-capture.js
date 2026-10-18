async page => {
  const shots=[],checks=[];
  try {
    await page.setViewportSize({width:390,height:844});
    await page.goto('http://127.0.0.1:4184/llm-from-zero/zh-cn/course/16-multimodal/diffusion-transformer');
    await page.waitForFunction(()=>document.querySelectorAll('[data-dit-mode]').length===6);
    const menu=page.getByRole('button',{name:'目录',exact:true});
    const sidebar=page.getByRole('navigation',{name:'Sidebar Navigation',exact:true});
    await menu.click();
    if(!(await sidebar.ariaSnapshot()).includes('把去噪网络换成Transformer'))throw Error('current item missing');
    await sidebar.getByRole('link',{name:'把去噪网络换成Transformer',exact:true}).click();
    await page.waitForFunction(()=>document.querySelector('button[aria-controls="VPSidebarNav"]')?.getAttribute('aria-expanded')==='false');
    await page.evaluate(async()=>{await Promise.all(document.getAnimations().map(a=>a.finished.catch(()=>{})))});
    const state=await sidebar.evaluate(e=>({right:e.getBoundingClientRect().right,visible:getComputedStyle(e).visibility}));
    if(state.visible!=='hidden'&&state.right>0)throw Error('sidebar still visible');
    await page.screenshot({path:'output/playwright/dit1614-formal/mobile-sidebar-settled.png',fullPage:false});
    shots.push('output/playwright/dit1614-formal/mobile-sidebar-settled.png');
    checks.push({animationCompleted:true,sidebarState:state,root:await page.evaluate(()=>document.documentElement.scrollWidth)});
    return {passed:true,checks,shots,diagnostics:page.formalDitQA};
  }catch(error){return {passed:false,error:String(error),checks,shots,diagnostics:page.formalDitQA}}
}
