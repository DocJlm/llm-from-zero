async (page) => {
  const report={passed:false,scope:'short-viewport layout and real keyboard focus/scroll; screenshots separately use tall viewports',layouts:[{"width": 1440, "height": 1000, "document_width": 1440, "components": [{"mode": "representation", "width": 688, "scroll_width": 686, "client_width": 686}, {"mode": "vocabulary", "width": 688, "scroll_width": 686, "client_width": 686}, {"mode": "attention", "width": 688, "scroll_width": 686, "client_width": 686}, {"mode": "sampling", "width": 688, "scroll_width": 686, "client_width": 686}, {"mode": "reduction", "width": 688, "scroll_width": 686, "client_width": 686}, {"mode": "evaluation", "width": 688, "scroll_width": 686, "client_width": 686}], "controls": [{"tag": "SELECT", "height": 44}, {"tag": "BUTTON", "height": 44}, {"tag": "BUTTON", "height": 44}, {"tag": "SELECT", "height": 44}, {"tag": "BUTTON", "height": 44}, {"tag": "BUTTON", "height": 44}, {"tag": "SELECT", "height": 44}, {"tag": "SELECT", "height": 44}, {"tag": "BUTTON", "height": 44}, {"tag": "BUTTON", "height": 44}, {"tag": "SELECT", "height": 44}, {"tag": "SELECT", "height": 44}, {"tag": "SELECT", "height": 44}, {"tag": "BUTTON", "height": 44}, {"tag": "BUTTON", "height": 44}, {"tag": "SELECT", "height": 44}, {"tag": "BUTTON", "height": 44}, {"tag": "BUTTON", "height": 44}, {"tag": "SELECT", "height": 44}, {"tag": "SELECT", "height": 44}, {"tag": "SELECT", "height": 44}, {"tag": "SELECT", "height": 44}, {"tag": "SELECT", "height": 44}, {"tag": "BUTTON", "height": 44}, {"tag": "BUTTON", "height": 44}], "wide_regions": [{"label": "混合序列允许矩阵", "focusable": true}], "dark": false}, {"width": 390, "height": 844, "document_width": 390, "components": [{"mode": "representation", "width": 342, "scroll_width": 340, "client_width": 340}, {"mode": "vocabulary", "width": 342, "scroll_width": 340, "client_width": 340}, {"mode": "attention", "width": 342, "scroll_width": 340, "client_width": 340}, {"mode": "sampling", "width": 342, "scroll_width": 340, "client_width": 340}, {"mode": "reduction", "width": 342, "scroll_width": 340, "client_width": 340}, {"mode": "evaluation", "width": 342, "scroll_width": 340, "client_width": 340}], "controls": [{"tag": "SELECT", "height": 44}, {"tag": "BUTTON", "height": 44}, {"tag": "BUTTON", "height": 44}, {"tag": "SELECT", "height": 44}, {"tag": "BUTTON", "height": 44}, {"tag": "BUTTON", "height": 44}, {"tag": "SELECT", "height": 44}, {"tag": "SELECT", "height": 44}, {"tag": "BUTTON", "height": 44}, {"tag": "BUTTON", "height": 44}, {"tag": "SELECT", "height": 44}, {"tag": "SELECT", "height": 44}, {"tag": "SELECT", "height": 44}, {"tag": "BUTTON", "height": 44}, {"tag": "BUTTON", "height": 44}, {"tag": "SELECT", "height": 44}, {"tag": "BUTTON", "height": 44}, {"tag": "BUTTON", "height": 44}, {"tag": "SELECT", "height": 44}, {"tag": "SELECT", "height": 44}, {"tag": "SELECT", "height": 44}, {"tag": "SELECT", "height": 44}, {"tag": "SELECT", "height": 44}, {"tag": "BUTTON", "height": 44}, {"tag": "BUTTON", "height": 44}], "wide_regions": [{"label": "联合词表概率与梯度", "focusable": true}, {"label": "混合序列允许矩阵", "focusable": true}, {"label": "前一步状态的后验", "focusable": true}, {"label": "每样本的有效梯度权重", "focusable": true}], "dark": false}, {"width": 320, "height": 760, "document_width": 320, "components": [{"mode": "representation", "width": 272, "scroll_width": 270, "client_width": 270}, {"mode": "vocabulary", "width": 272, "scroll_width": 270, "client_width": 270}, {"mode": "attention", "width": 272, "scroll_width": 270, "client_width": 270}, {"mode": "sampling", "width": 272, "scroll_width": 270, "client_width": 270}, {"mode": "reduction", "width": 272, "scroll_width": 270, "client_width": 270}, {"mode": "evaluation", "width": 272, "scroll_width": 270, "client_width": 270}], "controls": [{"tag": "SELECT", "height": 44}, {"tag": "BUTTON", "height": 44}, {"tag": "BUTTON", "height": 44}, {"tag": "SELECT", "height": 44}, {"tag": "BUTTON", "height": 44}, {"tag": "BUTTON", "height": 44}, {"tag": "SELECT", "height": 44}, {"tag": "SELECT", "height": 44}, {"tag": "BUTTON", "height": 44}, {"tag": "BUTTON", "height": 44}, {"tag": "SELECT", "height": 44}, {"tag": "SELECT", "height": 44}, {"tag": "SELECT", "height": 44}, {"tag": "BUTTON", "height": 44}, {"tag": "BUTTON", "height": 44}, {"tag": "SELECT", "height": 44}, {"tag": "BUTTON", "height": 44}, {"tag": "BUTTON", "height": 44}, {"tag": "SELECT", "height": 44}, {"tag": "SELECT", "height": 44}, {"tag": "SELECT", "height": 44}, {"tag": "SELECT", "height": 44}, {"tag": "SELECT", "height": 44}, {"tag": "BUTTON", "height": 44}, {"tag": "BUTTON", "height": 44}], "wide_regions": [{"label": "联合词表概率与梯度", "focusable": true}, {"label": "混合序列允许矩阵", "focusable": true}, {"label": "前一步状态的后验", "focusable": true}, {"label": "每样本的有效梯度权重", "focusable": true}], "dark": false}],screenshots:[],reused_light_layouts:3,prior:'visual-v1.json'}
  const modes=['representation','vocabulary','attention','sampling','reduction','evaluation']
  const root=mode=>page.locator('[data-unified-mode="'+mode+'"]')
  const assert=(ok,msg)=>{if(!ok)throw new Error(msg)}
  async function theme(dark){
    await page.setViewportSize({width:1440,height:1000})
    const current=await page.locator('html').getAttribute('class')
    if(Boolean(current?.split(' ').includes('dark'))!==dark)
      await page.getByRole('switch',{name:dark?'Switch to dark theme':'Switch to light theme',exact:true}).click()
    await page.locator(dark?'html.dark':'html:not(.dark)').waitFor()
  }
  async function capture(mode,width,label){
    await page.setViewportSize({width,height:1000})
    const size=await root(mode).boundingBox(),height=Math.ceil(size.height)+200
    await page.setViewportSize({width,height})
    await root(mode).evaluate(e=>window.scrollTo(0,window.scrollY+e.getBoundingClientRect().top-120))
    const box=await root(mode).boundingBox()
    assert(box.y>=110&&box.y+box.height<=height,'full card fits below navigation')
    const path='output/playwright/unified1617/content-'+label+'-'+mode+'.png'
    await root(mode).screenshot({path})
    report.screenshots.push({path,width,height,card_top:box.y,card_height:box.height,scope:'whole component in tall viewport, not one phone screen'})
  }
  try{
    for(const dark of [true]){
      await theme(dark)
      for(const [width,height] of [[1440,1000],[390,844],[320,760]]){
        await page.setViewportSize({width,height})
        const row=await page.evaluate(()=>{
          const width=innerWidth
          return {width,height:innerHeight,document_width:document.documentElement.scrollWidth,
            components:Array.from(document.querySelectorAll('.um-lab')).map(e=>({mode:e.dataset.unifiedMode,width:e.getBoundingClientRect().width,scroll_width:e.scrollWidth,client_width:e.clientWidth})),
            controls:Array.from(document.querySelectorAll('.um-lab button,.um-lab select')).filter(e=>e.getClientRects().length).map(e=>({tag:e.tagName,height:e.getBoundingClientRect().height})),
            wide_regions:Array.from(document.querySelectorAll('.um-lab .scroll')).filter(e=>e.scrollWidth>e.clientWidth+1).map(e=>({label:e.getAttribute('aria-label'),focusable:e.tabIndex===0}))}
        })
        row.dark=dark
        assert(row.document_width<=width+1,'page horizontal overflow')
        for(const component of row.components)assert(component.scroll_width<=component.client_width+1,'component horizontal overflow: '+component.mode)
        assert(row.controls.every(c=>c.height>=44),'visible select/button touch size')
        assert(row.wide_regions.every(r=>r.focusable),'wide region keyboard access')
        report.layouts.push(row)
      }
    }
    await theme(false);await page.setViewportSize({width:390,height:844})
    const slider=root('representation').getByRole('slider',{name:/原件A的概率/})
    await slider.focus();await slider.press('ArrowRight')
    report.focus=await slider.evaluate(e=>({active:document.activeElement===e,visible:e.matches(':focus-visible'),outline:getComputedStyle(e).outlineStyle,width:getComputedStyle(e).outlineWidth}))
    assert(report.focus.active&&report.focus.visible&&report.focus.outline==='solid'&&report.focus.width==='2px','real keyboard focus ring')
    await root('representation').getByRole('button',{name:'复位本例',exact:true}).click()
    const matrix=root('attention').getByRole('region',{name:'混合序列允许矩阵',exact:true})
    await matrix.focus();await matrix.press('ArrowRight');await page.waitForTimeout(180)
    report.scroll=await matrix.evaluate(e=>({left:e.scrollLeft,active:document.activeElement===e,visible:e.matches(':focus-visible')}))
    assert(report.scroll.left>0&&report.scroll.active&&report.scroll.visible,'keyboard table scroll')
    await matrix.evaluate(e=>{e.scrollLeft=0})
    for(const mode of modes)await capture(mode,1440,'desktop-light')
    for(const mode of modes)await capture(mode,390,'mobile-light')
    await theme(true)
    await capture('vocabulary',1440,'desktop-dark')
    await root('attention').getByRole('combobox',{name:'可见范围',exact:true}).selectOption('merged')
    await capture('attention',390,'mobile-dark-wrong-mask')
    await root('attention').getByRole('button',{name:'复位本例',exact:true}).click()
    await root('evaluation').locator('details.resource > summary').click()
    await capture('evaluation',320,'narrow-dark-KV')
    await root('evaluation').locator('details.resource > summary').click()
    await theme(false);await page.setViewportSize({width:1440,height:1000})
    report.passed=true
  }catch(error){report.error=String(error.stack)}
  return report
}
