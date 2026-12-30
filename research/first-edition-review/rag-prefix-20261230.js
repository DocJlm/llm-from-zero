async page=>{
  const {base,route,folder}=__CONFIG__
  const checks=[],errors=[]
  const ok=(condition,why)=>{if(!condition)throw Error(JSON.stringify(why).slice(0,600))}
  for(const width of [320,1280])for(const font of [17,22]){
    const touch=width===320
    const ctx=await page.context().browser().newContext({viewport:{width,height:898},hasTouch:touch,
      colorScheme:font===22?'dark':'light',reducedMotion:'reduce',locale:'zh-CN'})
    try{
      const p=await ctx.newPage()
      p.setDefaultTimeout(12500)
      p.on('pageerror',e=>errors.push(e.message.slice(0,150)))
      p.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text().slice(0,144))})
      p.on('response',r=>{if(r.status()>=400)errors.push([r.status(),r.url().slice(base.length)])})
      p.on('request',r=>{if(/^https?:/.test(r.url())&&!r.url().startsWith(base))errors.push('external request')})
      const apply=async()=>p.evaluate(async font=>{
        document.documentElement.style.setProperty('--ev-doc-font-size',font+'px')
        await document.fonts.ready
        await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))
      },font)
      const press=async loc=>{
        await loc.evaluate(el=>el.scrollIntoView({behavior:'instant',block:'center'}))
        if(touch)await loc.tap()
        else await loc.press('Enter')
      }
      const target=base+route+'#prefix-or-rerun'
      const response=await p.goto(target,{waitUntil:'networkidle',timeout:45000})
      ok(response.ok(),response.status())
      await apply()
      const section=p.locator('main #prefix-or-rerun')
      ok((await section.innerText()).includes('原来命中的页还会丢吗'),target)
      const questions=p.locator('main ul').filter({hasText:'甲要找第 8 页'})
      const prompt=await questions.evaluate(el=>({
        count:el.querySelectorAll('li').length,
        overflow:el.scrollWidth-el.clientWidth,
        visible:el.getBoundingClientRect().height>0&&!el.closest('details')
      }))
      ok(prompt.count===3&&prompt.visible&&prompt.overflow<=1,prompt)
      const summary=p.locator('main summary').filter({hasText:'这三题净增'})
      const box=summary.locator('..')
      ok((await box.count())===1&&!await box.evaluate(el=>el.open),'initial')
      await press(summary)
      await apply()
      const state=await box.evaluate(el=>({
        open:el.open,page:document.documentElement.scrollWidth-innerWidth,
        overflow:Math.max(...[el,...el.querySelectorAll('table,summary,p,li')].map(e=>e.scrollWidth-e.clientWidth)),
        text:el.innerText.replace(/\s+/g,''),
        font:getComputedStyle(el.querySelector('p')).fontSize,
        formulas:document.querySelectorAll('main .katex-html').length,
        errors:document.querySelectorAll('main .katex-error').length
      }))
      ok(state.open&&state.page<=1&&state.formulas>0&&!state.errors,state)
      ok(state.font===font+'px'&&state.text.includes('新命中2题，丢失1题')&&state.text.includes('需要新命中12题'),state)
      const image=width+'-'+font+'.png'
      await box.screenshot({path:folder+'/'+image,animations:'disabled'})
      await press(summary)
      ok(!await box.evaluate(el=>el.open),'close')
      const back=p.locator('main a[href$="#paired-hits"]').filter({hasText:'上面那张方法表'})
      await press(back)
      await p.waitForURL(base+route+'#paired-hits')
      const lab=p.locator('main .paired-hits')
      for(const [depth,count] of [[1,69],[3,76]]){
        await press(lab.getByRole('button',{name:'前 '+depth+' 条',exact:true}))
        ok((await lab.locator('.recorded').innerText()).includes(String(count)),[depth,count])
      }
      await p.goBack()
      await p.waitForURL(target)
      ok(await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth<=1),'return')
      delete state.text
      checks.push({width,font,image,prompt,state,depths:[1,3],returned:true})
    }finally{await ctx.close()}
  }
  return {checks,errors}
}
