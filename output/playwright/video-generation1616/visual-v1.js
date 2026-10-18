async (page) => {
  const report={passed:false,views:[],screenshots:[],scope:'local fixture viewport and theme inspection'}
  const modes=['joint','clocks','cost','latent','condition','denominator']
  const root=mode=>page.locator(`[data-video-generation-mode="${mode}"]`)
  const assert=(ok,message)=>{if(!ok)throw new Error(message)}
  async function layout(label){
    const data=await page.evaluate(()=>({viewport:innerWidth,pageWidth:document.documentElement.scrollWidth,
      cards:[...document.querySelectorAll('.vg-lab')].map(e=>({mode:e.dataset.videoGenerationMode,
        client:e.clientWidth,scroll:e.scrollWidth,right:e.getBoundingClientRect().right,
        color:getComputedStyle(e).color,background:getComputedStyle(e).backgroundColor,
        controls:[...e.querySelectorAll('button,select')].map(x=>({label:x.textContent.trim().slice(0,40),height:x.getBoundingClientRect().height}))}))}))
    assert(data.pageWidth<=data.viewport+1,label+' body horizontal overflow')
    for(const card of data.cards){assert(card.scroll<=card.client+1,label+' card overflow '+card.mode);assert(card.right<=data.viewport+1,label+' right overflow');assert(card.controls.every(c=>c.height>=43.5),'small control')}
    report.views.push({label,...data})
  }
  async function shot(mode,label){const path=`output/playwright/video-generation1616/${label}-${mode}.png`;await root(mode).screenshot({path});report.screenshots.push(path)}
  try{
    await page.setViewportSize({width:1440,height:1000})
    const returned=root('denominator').getByRole('slider',{name:/^有效返回/});await returned.press('ArrowLeft');await root('denominator').getByRole('button',{name:'复位本例',exact:true}).click()
    await layout('desktop-light')
    for(const mode of modes)await shot(mode,'desktop-light')
    await page.setViewportSize({width:390,height:844});await layout('mobile-light')
    for(const mode of modes)await shot(mode,'mobile-light')
    await page.setViewportSize({width:1440,height:1000})
    await page.getByRole('switch',{name:'Switch to dark theme',exact:true}).click()
    await page.locator('html.dark').waitFor();await layout('desktop-dark')
    for(const mode of ['joint','condition'])await shot(mode,'desktop-dark')
    await page.setViewportSize({width:390,height:844});await layout('mobile-dark')
    for(const mode of ['cost','latent','denominator'])await shot(mode,'mobile-dark')
    await page.setViewportSize({width:320,height:740});await layout('narrow-dark')
    await shot('denominator','narrow-dark')
    await page.setViewportSize({width:1440,height:1000})
    await page.getByRole('switch',{name:'Switch to light theme',exact:true}).click()
    await page.locator('html:not(.dark)').waitFor()
    const slider=root('joint').getByRole('slider',{name:/偏移\+1的概率/});await slider.focus()
    report.keyboard_focus=await slider.evaluate(e=>({active:document.activeElement===e,outlineStyle:getComputedStyle(e).outlineStyle,outlineWidth:getComputedStyle(e).outlineWidth}))
    assert(report.keyboard_focus.active && report.keyboard_focus.outlineStyle!=='none','visible keyboard focus')
    report.passed=true
  }catch(error){report.error=String(error.stack)}
  return report
}
