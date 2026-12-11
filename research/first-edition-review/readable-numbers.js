async page => {
  const { base, work, examples, titles } = __CONFIG__
  const errors=[], layouts=[], marks=[], inline=[]
  page.on('pageerror',error=>errors.push(error.message))
  page.on('console',m=>{if(/hydration.*mismatch/i.test(m.text()))errors.push(m.text())})
  const visit = async path => {
    await page.goto(base+path)
    await page.waitForFunction(()=>Boolean(document.querySelector('#app')?.__vue_app__))
  }
  for(const width of [320,390,1280]) {
    await page.setViewportSize({width,height:900})
    await page.emulateMedia({reducedMotion:'reduce',colorScheme:width===320?'dark':'light'})
    await visit('course/13-inference-deployment/affine-quantization#small-weights')
    const panel=page.getByRole('region',{name:'量化乘数的精度对照'})
    for(const size of [16,19,22]) {
      await page.evaluate(n=>document.documentElement.style.setProperty('--ev-doc-font-size',n+'px'),size)
      for(const row of examples){
        await panel.locator('select').selectOption(String(row.power))
        const result=await panel.evaluate(node=>{
          const positions=[...node.querySelectorAll('.inputs b span')].map(el=>{
            const range=document.createRange()
            range.selectNodeContents(el)
            const rects=[...range.getClientRects()]
            return {lines:new Set(rects.map(r=>Math.round(r.top))).size,top:Math.round(rects[0].top),
                    value:Number(el.textContent.replace('，',''))}
          })
          const bad=[node,...node.querySelectorAll('div,b,span,label,select')].some(
            el=>el.clientWidth>0 && el.scrollWidth>el.clientWidth+1)
          return {positions,bad,width:document.documentElement.scrollWidth,font:getComputedStyle(node).fontSize,
                  codes:[...node.querySelectorAll('.codes')].map(el=>[...el.children].map(b=>Number(b.textContent))),
                  decoded:[...node.querySelectorAll('.decoded')].map(el=>Number(el.textContent))}
        })
        const paths=[row.binary16,row.binary32]
        if(result.width!==width || result.font!==size+'px' || result.bad ||
           result.positions.length!==3 || result.positions.some((p,i)=>p.lines!==1 || p.value!==row.values[i]) ||
           paths.some((p,i)=>String(result.codes[i])!==String(p.codes)||result.decoded[i]!==p.decoded[0]))
          throw Error(JSON.stringify({width,size,row,result}))
        layouts.push({width,size,power:row.power,rows:new Set(result.positions.map(p=>p.top)).size})
        if(row.power===10 && (size===16||size===22)) {
          // Give a tall panel room below the sticky navigation for a full screenshot.
          await page.setViewportSize({width,height:1450})
          await panel.evaluate(node=>window.scrollBy({top:node.getBoundingClientRect().top-155,behavior:'instant'}))
          await panel.locator('select').click({trial:true,timeout:5000})
          await panel.screenshot({path:work+'/scale-'+width+'-'+size+'.png'})
          await page.setViewportSize({width,height:900})
        }
      }
    }
    await visit('models/magistral')
    const summary=page.locator('main summary').filter({hasText:'拿到纯文本输出里的'})
    if((await summary.locator('code').textContent())!=='[THINK]'||(await summary.textContent()).includes(String.fromCharCode(96)))
      throw Error('summary markup')
    await summary.focus()
    await summary.press('Enter')
    const answer=page.locator('main details[open]').filter({hasText:'结构化 thinking 块的开始是 34'})
    await answer.waitFor()
    if(await page.evaluate(()=>document.documentElement.scrollWidth)!==width)throw Error('summary overflow')
    if(width===320)await answer.screenshot({path:work+'/thinking.png'})
    marks.push(width)
    await visit('course/16-multimodal/multimodal-evidence-assistant')
    const found=await page.locator('main h3').evaluateAll(nodes=>nodes
      .filter(n=>/^8\.(15|16|17|18|19|20) 练习/.test(n.textContent))
      .map(n=>[n.id,n.textContent.split('：')[1].replace(/\u200b/g,'').trim(),n.nextElementSibling.textContent.startsWith('题目。')]))
    if(found.length!==6||found.some(([id,title,ok],i)=>!id||title!==titles[i]||!ok))throw Error(JSON.stringify(found))
    inline.push({width,count:found.length})
  }
  if(errors.length)throw Error(JSON.stringify(errors))
  return {layouts,marks,inline,errors}
}
