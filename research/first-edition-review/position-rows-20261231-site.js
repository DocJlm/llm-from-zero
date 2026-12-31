async page => {
  const {base,first,second,folder,runs}=__CONFIG__
  const cases=[],errors=[]
  const ok=(v,msg)=>{if(!v)throw Error(JSON.stringify(msg).slice(0,300))}
  for (const width of [320,390,768,1280]) for(const font of [17,22]){
    const mobile=width<768
    const ctx=await page.context().browser().newContext({
      viewport:{width,height:1000},hasTouch:mobile,colorScheme:font===22?'dark':'light',
      reducedMotion:'reduce',locale:'zh-CN'})
    try{
      const p=await ctx.newPage()
      p.setDefaultTimeout(12000)
      p.on('pageerror',e=>errors.push(e.message.slice(0,120)))
      p.on('response',res=>{if(res.status()>=400)errors.push([res.status(),res.url().split('/').at(-1)])})
      p.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text().slice(0,132))})
      p.on('request',r=>{if(/^https?:/.test(r.url())&&(!r.url().startsWith(base)||r.method()!=='GET'))errors.push('external')})
      const press=async (control,key='Enter')=>{
        await control.evaluate(el=>el.scrollIntoView({behavior:'instant',block:'center'}))
        if(mobile)await control.tap()
        else await control.press(key)
      }
      const zoom=()=>p.evaluate(async n=>{
        document.documentElement.style.setProperty('--ev-doc-font-size',n+'px')
        await document.fonts.ready
      },font)
      const follow=async to=>{
        await press(p.locator('main a[href$="#'+to.split('#')[1]+'"]:not(.header-anchor)').first())
        await p.waitForURL(base+to)
        await p.locator('main #'+to.split('#')[1]).waitFor()
        await zoom()
      }
      ok((await p.goto(base+first,{waitUntil:'networkidle'})).ok(),width)
      await zoom()
      const question=p.locator('main summary').filter({hasText:'去掉位置 9'})
      await press(question)
      ok((await question.evaluate(el=>el.parentNode.innerText)).includes('第一条也交不出去'),width)
      const firstOverflow=await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth)
      await follow(second)
      const card=p.locator('main .position-rows')
      const button=card.locator('.slots button')
      const output=card.locator('.answer dd')
      const sw=card.getByRole('checkbox')
      ok(await output.innerText()==='8'&&await button.count()===8,width)
      await press(sw,'Space')
      ok(await output.innerText()==='7.75',width)
      const layout=await card.evaluate(el=>[el.clientWidth,el.clientHeight,
         parseFloat(getComputedStyle(el).fontSize),el.querySelector('.slots button').clientWidth])
      const metrics=await button.first().evaluate(el=>[el.offsetHeight,parseFloat(getComputedStyle(el).fontSize)])
      ok(layout[2]===font&&layout[3]>=44&&metrics[0]>=44&&metrics[1]===font,[layout,metrics])
      await card.evaluate(el=>el.scrollIntoView({behavior:'instant',block:'center'}))
      await p.evaluate(()=>new Promise(f=>requestAnimationFrame(()=>requestAnimationFrame(()=>f()))))
      const image=width+'-'+font+'.png'
      await card.screenshot({path:folder+'/'+image,animations:'disabled'})
      await press(button.nth(3))
      ok(await output.innerText()==='0.044665',[width,await output.innerText()])
      const choices=card.locator('select')
      await choices.nth(1).selectOption('3')
      ok(await card.locator('dd').nth(1).innerText()==='0',width)
      await press(card.locator('.again'))
      await choices.first().selectOption('4')
      ok(await button.count()===4&&await button.nth(3).getAttribute('aria-pressed')==='true','out of range')
      const grid=await card.evaluate(async (el,runs)=>{
        const [size,length]=el.querySelectorAll('select')
        const sw=el.querySelector('input[type=checkbox]')
        const number=v=>Number(v.toFixed(6)).toString()
        function check(value,what){if(!value)throw Error(what)}
        const choose=async (input,val)=>{
          input.value=String(val)
          input.dispatchEvent(new Event('change',{bubbles:true}))
          await Promise.resolve()
        }
        let count=0,worst=0
        for (const capacity of [4,8]) {
          await choose(size,capacity)
          for (const sample of runs.samples){
            await choose(length,sample.length)
            const buttons=Array.from(el.querySelectorAll('.slots button'))
            check(buttons.length===capacity,'capacity')
            check(el.querySelector('.budget strong').textContent.replace(',','')===String(1872+8*capacity),'count')
            check(el.querySelector('.budget code').textContent==='['+sample.shape.join(', ')+']','shape')
            for(const [n,btn] of buttons.entries()){
              btn.click()
              await Promise.resolve()
              check(btn.getAttribute('aria-pressed')==='true'&&buttons.filter(b=>b.getAttribute('aria-pressed')==='true').length===1,'selection')
              check(btn.querySelector('span').innerText===(n<sample.length?'已查':'未查'),'lookup')
              for(const flag of [false,true]){
                if(sw.checked!==flag)sw.click()
                await Promise.resolve()
                const q=sample.rows[n]
                const out=Array.from(el.querySelectorAll('dd'),d=>d.textContent)
                const expect=[number(q[0]),number(q[1]),flag?'1/4':'0',number(q[flag?3:2])]
                check(out.join('|')===expect.join('|'),'numbers '+out)
                count++
                worst=Math.max(worst,el.scrollWidth-el.clientWidth,document.documentElement.scrollWidth-innerWidth,
                  ...[...el.querySelectorAll('.slots button, .row-report, dd')].map(v=>v.scrollWidth-v.clientWidth))
              }
            }
          }
        }
        return {count,worst}
      },runs)
      await press(card.locator('.again'))
      ok(await output.innerText()==='8'&&!await sw.isChecked()&&await button.nth(6).getAttribute('aria-pressed')==='true','reset')
      const answer=p.locator('main summary').filter({hasText:'为什么 8 变成了 7.75'})
      await press(answer)
      const tip=await answer.evaluate(el=>[el.parentElement.innerText.includes('过去的更新'),el.parentElement.querySelectorAll('.katex').length])
      ok(tip[0]&&tip[1]>0,tip)
      ok(Math.max(firstOverflow,grid.worst)<=1&&grid.count===96,[width,font,firstOverflow,grid])
      await follow(first)
      cases.push({width,font,layout,metrics,firstOverflow,...grid,tip,image,back:p.url()===base+first})
    }finally{await ctx.close()}
  }
  return {cases,errors}
}
