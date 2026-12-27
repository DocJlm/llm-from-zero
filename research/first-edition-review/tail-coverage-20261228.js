async page=>{
  const {base,rows}=__CONFIG__
  const context=await page.context().browser().newContext({viewport:{width:390,height:900},reducedMotion:'reduce',hasTouch:true})
  const errors=[]
  let checked=0
  try {
    const p=await context.newPage()
    p.on('pageerror',e=>errors.push(e.message))
    p.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text().slice(0,120))})
    p.on('response',r=>{if(r.status()>=400)errors.push(r.status())})
    p.on('request',r=>{if(/^https?:/.test(r.url())&&!r.url().startsWith(base))errors.push('external')})
    await p.goto(base+'zh-cn/labs/stream-tail',{waitUntil:'networkidle'})
    const card=p.locator('main .stream-tail')
    await card.scrollIntoViewIfNeeded()
    const selects=card.getByRole('combobox')
    const extend=card.getByRole('checkbox')
    let old={}
    for(const row of rows){
      for(const [i,k] of ['samples','delay_ms','packet'].entries()){
        if(old[k]!==row[k])await selects.nth(i).selectOption(String(row[k]))
      }
      if((await extend.isChecked())!==row.extend)await extend.tap()
      const state=await card.evaluate(el=>({
        text:Array.from(el.querySelectorAll('.stream-result p'),n=>n.innerText),
        fraction:parseFloat(el.querySelector('.marker span').style.width),
        overflow:document.documentElement.scrollWidth-innerWidth
      }))
      const ready=row.first_packet_sample===null?'结束时仍未凑齐。':'累计收到 '+row.first_packet_sample+' 点时，首窗就绪。'
      const expected=[
        '首窗需要 '+row.first_required+' 点。'+ready,
        '本次送入 '+row.packets+' 包，补零 '+row.appended_silence+' 点，共交出 '+row.window_count+' 个窗口。',
        '录音中还有 '+row.unwindowed_original_samples+' 个原始点没有进窗。',
        '末尾标记进窗 '+row.marker_samples_in_windows+' / 64 点'
      ]
      if(state.overflow||state.fraction!==row.marker_samples_in_windows/64*100||
         JSON.stringify(state.text)!==JSON.stringify(expected))throw Error(JSON.stringify({row,state,expected}))
      old=row
      checked++
    }
  }finally{await context.close()}
  return {checked,width:390,errors}
}
