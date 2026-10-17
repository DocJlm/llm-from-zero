async page => {
  await page.screenshot({path:'output/playwright/diffusion1612-formal/mobile-sidebar-after-timeout.png',fullPage:false});
  return {url:page.url(),buttons:await page.getByRole('button',{name:'目录',exact:true}).evaluateAll(es=>es.map(e=>({html:e.outerHTML,rect:{x:e.getBoundingClientRect().x,y:e.getBoundingClientRect().y}}))),sidebar:await page.getByRole('navigation',{name:'Sidebar Navigation',exact:true}).ariaSnapshot(),diagnostics:page.formalDiffusionQA};
}
