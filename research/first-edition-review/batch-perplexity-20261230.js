async page=>{
  const {base,routes,samples,folder}=__CONFIG__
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
      const jump=async (idx,part)=>{
        const target=base+routes[idx]+'#'+part
        const link=p.locator('main a[href$="#'+part+'"]').first()
        ok(await link.evaluate(a=>a.href)===target,target)
        await press(link)
        await p.waitForURL(target)
        await p.locator('main #'+part).waitFor()
        await apply()
      }
      const details=async (needle,phrase)=>{
        const summary=p.locator('main summary').filter({hasText:needle})
        await press(summary)
        const state=await summary.evaluate(e=>[e.parentElement.open,e.parentElement.innerText,
          document.documentElement.scrollWidth-innerWidth])
        ok(state[0]&&state[1].includes(phrase)&&state[2]<=1,[needle,state])
        return summary
      }
      const open=async (index,tag)=>{
        const response=await p.goto(base+routes[index]+'#'+tag,{waitUntil:'networkidle',timeout:45000})
        ok(response.ok(),tag)
        await apply()
      }
      await open(0,'three-environment-records')
      await press(await details('为什么 Windows 上只有 61 行适用','aarch64'))
      await open(2,'one-size-many-points')
      await details('40,960 个编号','AttributeError')
      await jump(1,'last-batch-rank')
      const lab=p.locator('main .ppl-order')
      await lab.waitFor()
      const button=name=>lab.getByRole('button',{name,exact:true})
      const slider=lab.getByRole('slider')
      const row=lab.locator('.method .number').first()
      const shot=async name=>lab.screenshot({path:folder+'/'+width+'-'+font+'-'+name+'.png',animations:'disabled'})
      ok(await row.innerText()==='3.482',await row.innerText())
      await shot('last')
      await press(button('最前'))
      ok(await row.innerText()==='2.071',await row.innerText())
      await shot('first')
      await slider.press('End')
      ok(await slider.inputValue()==='65'&&await row.innerText()==='3.482','end')
      await slider.press('ArrowLeft')
      ok(await slider.inputValue()==='64'&&await row.innerText()==='2.071','left')
      await slider.press('Home')
      await press(button('最后'))
      const state={width,font,states:0,swaps:0,overflow:0}
      for(const example of samples){
        const n=example.size
        const target=button(String(n))
        await press(target)
        ok(await target.getAttribute('aria-pressed')==='true',n)
        const found=await lab.evaluate(async (el,{size:n,first,last})=>{
          const input=el.querySelector('input[type=range]')
          const one=selector=>el.querySelector(selector)
          const all=selector=>[...el.querySelectorAll(selector)]
          const check=(v,item)=>{if(!v)throw Error(JSON.stringify(item))}
          const result={states:0,swaps:0,overflow:0}
          const expectedSize=getComputedStyle(one('.caption')).fontSize
          result.font=expectedSize
          for(let i=1;i<=65;i++){
            input.value=i
            input.dispatchEvent(new Event('input',{bubbles:true}))
            await Promise.resolve()
            const index=Math.floor((i-1)/n)
            const group=Math.min(n,65-index*n)
            const chunks=Math.ceil(65/n)
            const den=chunks*group
            const byBatch=2**(1+4/den)
            const byTarget=2**(69/65)
            const scores=all('.method .number').map(s=>s.textContent)
            check(scores[0]===byBatch.toFixed(3)&&scores[1]===byTarget.toFixed(3),[n,i,scores])
            if(i===1||i===65)check(scores[0]===(i===1?first:last)[4].toFixed(3),[n,i])
            const weights=all('.detail span b').map(s=>s.textContent)
            check(weights.join(',')==='1/'+den+',1/65',[n,i,weights])
            check(one('.where .number').textContent===i+' / 65',[n,i])
            check(all('.strip i').length===65&&all('.strip i')[i-1].classList.contains('hard'),[n,i,'hard'])
            check(all('.block').length===chunks&&all('.active i').length===group,[n,i,'batch'])
            check(all('.move button')[0].disabled===(i===1)&&all('.move button')[1].disabled===(i===65),[n,i,'ends'])
            const winners=all('.detail > b').map(s=>s.textContent)
            check(winners[0]===(byBatch>3?'乙更好':'甲更好')&&winners[1]==='甲更好',[n,i,winners])
            const bars=all('.bar')
            for(const [j,v] of [byBatch,byTarget].entries()){
              const ratio=bars[j].getBoundingClientRect().width/bars[j].parentElement.getBoundingClientRect().width
              check(Math.abs(ratio-v/8)<.001,[n,i,j,ratio])
            }
            result.overflow=Math.max(result.overflow,document.documentElement.scrollWidth-innerWidth,el.scrollWidth-el.clientWidth)
            result.states++
            result.swaps+=Number(byBatch>3)
          }
          return result
        },example)
        ok(found.states===65&&found.swaps===example.reversed&&found.overflow<=1,[width,font,n,found])
        ok(found.font===font+'px',[width,font,found])
        state.states+=found.states
        state.swaps+=found.swaps
        state.overflow=Math.max(state.overflow,found.overflow)
      }
      await press(await details('把每批改为 8 条','2.722'))
      await jump(2,'one-size-many-points')
      checks.push(state)
    }finally{await ctx.close()}
  }
  return {checks,errors}
}
