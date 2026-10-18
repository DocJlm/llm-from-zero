async (page) => {
  const report={passed:false,scope:'only reset feedback and horizontal-table affordance changes; earlier functional checks not repeated',views:[],screenshots:[]}
  const assert=(ok,message)=>{if(!ok)throw new Error(message)}
  const root=mode=>page.locator(`[data-video-generation-mode="${mode}"]`)
  async function capture(mode,width,label){
    await page.setViewportSize({width,height:1000});const r=root(mode);const box=await r.boundingBox()
    await page.setViewportSize({width,height:Math.ceil(box.height)+200})
    await r.evaluate(e=>scrollTo(0,scrollY+e.getBoundingClientRect().top-120))
    const path=`output/playwright/video-generation1616/final-${label}-${mode}.png`;await r.screenshot({path});report.screenshots.push(path)
  }
  try{
    await page.setViewportSize({width:1440,height:1000})
    await root('joint').getByRole('button',{name:'复制当前记录',exact:true}).click()
    await root('joint').getByRole('status').filter({hasText:'已复制当前记录'}).waitFor()
    await root('joint').getByRole('button',{name:'复位本例',exact:true}).click()
    assert((await root('joint').getByRole('status').innerText())==='','reset clears feedback without needing changed inputs')
    report.reset_feedback_cleared=true
    for(const width of [1440,390,320]){
      await page.setViewportSize({width,height:844})
      const view=await page.evaluate(()=>({width:innerWidth,pageWidth:document.documentElement.scrollWidth,cards:[...document.querySelectorAll('.vg-lab')].map(e=>({mode:e.dataset.videoGenerationMode,client:e.clientWidth,scroll:e.scrollWidth,hint:e.querySelector('footer').textContent.includes('宽表可横向滚动')}))}))
      assert(view.pageWidth===view.width && view.cards.every(c=>c.scroll<=c.client+1&&c.hint),'post-fix width/hint');report.views.push(view)
    }
    await page.setViewportSize({width:390,height:844})
    const table=root('cost').getByRole('region',{name:'注意力得分槽与载荷',exact:true})
    await table.focus();await table.press('ArrowRight')
    await page.waitForFunction(()=>document.querySelector('[data-video-generation-mode="cost"] .scroll').scrollLeft>0)
    report.table_scroll=await table.evaluate(e=>({left:e.scrollLeft,client:e.clientWidth,width:e.scrollWidth,active:document.activeElement===e}))
    assert(report.table_scroll.left>0 && report.table_scroll.active,'keyboard table scroll')
    await table.evaluate(e=>{e.scrollLeft=0})
    await capture('cost',390,'mobile-light')
    await page.setViewportSize({width:1440,height:1000})
    await page.getByRole('switch',{name:'Switch to dark theme',exact:true}).click();await page.locator('html.dark').waitFor()
    await capture('denominator',320,'narrow-dark')
    await page.setViewportSize({width:1440,height:1000})
    await page.getByRole('switch',{name:'Switch to light theme',exact:true}).click();await page.locator('html:not(.dark)').waitFor()
    report.passed=true
  }catch(error){report.error=String(error.stack)}
  return report
}
