async page => {
  const diagnostics={errors:[],console:[],failed:[]};page.on('pageerror',e=>diagnostics.errors.push(String(e)));page.on('console',m=>{if(['warning','error'].includes(m.type()))diagnostics.console.push(m.text())});page.on('requestfailed',r=>diagnostics.failed.push(r.url()));
  await page.reload();await page.setViewportSize({width:390,height:844});
  const menu=page.getByRole('button',{name:'目录',exact:true});await menu.click();
  const nav=page.getByRole('navigation',{name:'Sidebar Navigation',exact:true});
  const snapshot=await nav.ariaSnapshot();if(!snapshot.includes('从噪声到图片，扩散在学什么'))throw Error('current link missing');
  await nav.getByRole('link',{name:'从噪声到图片，扩散在学什么',exact:true}).click();
  await page.waitForFunction(()=>{const side=document.querySelector('.VPSidebar');const backdrop=document.querySelector('.VPBackdrop');return document.querySelector('button[aria-controls="VPSidebarNav"]')?.getAttribute('aria-expanded')==='false'&&side.getBoundingClientRect().right<=0&&(!backdrop||Number(getComputedStyle(backdrop).opacity)===0)});
  const state=await page.evaluate(()=>({expanded:document.querySelector('button[aria-controls="VPSidebarNav"]').getAttribute('aria-expanded'),sidebarRight:document.querySelector('.VPSidebar').getBoundingClientRect().right,backdropOpacity:document.querySelector('.VPBackdrop')?getComputedStyle(document.querySelector('.VPBackdrop')).opacity:null,root:document.documentElement.scrollWidth,width:innerWidth}));
  const path='output/playwright/diffusion1612-formal/stable-mobile-sidebar-fixed.png';await page.screenshot({path,fullPage:false});
  if(Object.values(diagnostics).some(a=>a.length))throw Error('diagnostics');
  return {passed:true,state,shots:[path],diagnostics,scope:'Actual sidebar transition completion; previous fixed screenshot caught animation'};
}
