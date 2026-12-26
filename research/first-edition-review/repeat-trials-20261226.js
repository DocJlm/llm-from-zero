async page=>{
  const {base,out,target,term,zip,reference}=__CONFIG__
  const results=[],errors=[],pages=[]
  const must=(flag,data)=>{if(!flag) throw Error(JSON.stringify(data))}
  const eq=(a,b)=>must(JSON.stringify(a)===JSON.stringify(b),{got:a,expected:b})
  const digest=async p=>p.locator('main a[href$="/repeat-trials.zip"]').first().evaluate(async a=>{
    const r=await fetch(a.href)
    if(!r.ok) throw Error(String(r.status))
    const bytes=await r.arrayBuffer()
    const sha=await crypto.subtle.digest('SHA-256',bytes)
    return [bytes.byteLength,[...new Uint8Array(sha)].map(x=>x.toString(16).padStart(2,'0')).join('')]
  })
  for(const width of [320,390,1440]){
    const mode=width===320?'dark':'light'
    const ctx=await page.context().browser().newContext({viewport:{width,height:820},colorScheme:mode,reducedMotion:'reduce'})
    try {
      const p=await ctx.newPage()
      p.setDefaultTimeout(16000)
      p.on('pageerror',e=>errors.push(e.message.slice(0,160)))
      p.on('console',e=>{if(e.type()==='error'||/hydration.*mismatch/i.test(e.text()))errors.push(e.text().slice(0,160))})
      p.on('response',r=>{if(r.status()>=400)errors.push([r.status(),r.url().slice(0,130)])})
      await p.goto(base+'zh-cn/resources/',{waitUntil:'domcontentloaded'})
      const settings=p.getByRole('button',{name:'阅读设置',exact:true})
      await settings.waitFor()
      await p.getByRole('button',{name:'搜索教程',exact:true}).click()
      const search=p.locator('.VPLocalSearchBox')
      await search.locator('input[type=search]').fill(term)
      const url=new URL(target,base).href
      await p.waitForFunction(link=>document.querySelector('.VPLocalSearchBox a.result')?.href===link,url,{timeout:24000})
      await search.locator('a.result').first().click()
      await p.waitForURL(url)
      const main=p.locator('main'),panel=main.locator('.trial-lab')
      await panel.waitFor()
      await p.waitForFunction(()=>{
        const h=document.querySelector('#move-one')?.getBoundingClientRect()
        return h?.top>=12 && h.top<innerHeight-10
      })
      eq(await digest(p),zip)
      const note=main.locator('details').filter({hasText:'为什么最左边'})
      const slider=panel.getByRole('slider',{name:'移动正确结果的次数'})
      const button=i=>panel.locator('.actions button').nth(i)
      const check=async n=>{
        const row=await panel.evaluate(box=>{
          const at=s=>box.querySelector(s)
          const bars=Array.from(box.querySelectorAll('.bin'),b=>Number(b.querySelector('b')?.textContent||0))
          const labels=Array.from(box.querySelectorAll('.bin span'),e=>Number(e.textContent))
          const stats=Array.from(box.querySelectorAll('.results strong'),e=>e.textContent)
          const button=Array.from(box.querySelectorAll('.actions button'),e=>e.getAttribute('aria-pressed'))
          const tag=at('input').getAttribute('aria-valuetext')
          const text=bars.map((v,k)=>v?v+' 题各对 '+k+' 次':'').filter(Boolean).join('，')
          const spoken=at('[role="status"]').textContent.includes(text)&&at('[role="img"]').getAttribute('aria-label')===text
          return {value:Number(at('input').value),bars,labels,stats,button,tag,spoken,score:at('.score').textContent}
        })
        const [step,a,b,...bars]=reference[n]
        eq([row.value,...row.stats,...row.bars],[step,a.toFixed(4),b.toFixed(4),...bars])
        eq(row.labels,Array.from({length:11},(_,i)=>i))
        eq(row.button,[0,55,110].map(k=>String(k===n)))
        eq(row.tag,n+' 次，共 110 次')
        must(row.spoken&&row.score.includes('555 / 700')&&row.score.includes('79.3%'),row)
      }
      for(const size of [17,22]){
        if(size===22){
          await settings.click()
          await p.getByRole('slider',{name:/字号/}).press('End')
          await settings.click()
        }
        await p.waitForFunction(n=>getComputedStyle(document.querySelector('.vp-doc p')).fontSize===n+'px',size)
        await p.evaluate(()=>document.fonts.ready.then(()=>true))
        eq(await main.locator('.katex-error').count(),0)
        must((await main.locator('annotation').allTextContents()).some(m=>m.includes('widehat')&&m.includes('n(n-1)')),'math')
        await button(0).click()
        await check(0)
        const steps=width===1440&&size===17?110:1
        for(let i=1;i<=steps;i++){await slider.press('ArrowRight');await check(i)}
        await slider.press('End');await check(110)
        await slider.press('Home');await check(0)
        await button(2).press('Space');await check(110)
        await button(1).click();await check(55)
        await note.locator('summary').press('Enter')
        must(await note.evaluate(e=>e.open&&e.innerText.includes('27 道全对')),'answer')
        await note.locator('summary').press('Space')
        must(!await note.evaluate(e=>e.open),'open')
        const data=await panel.evaluate(box=>{
          const all=s=>Array.from(box.querySelectorAll(s))
          const rect=e=>e.getBoundingClientRect()
          const chart=all('.histogram')[0]
          const heights=all('.bar').map(e=>Math.round(rect(e).height*70/((chart.clientHeight))))
          const ticks=all('.bin span'),bars=all('.bar b')
          const columns=[...ticks,...bars,...all('.results strong,.actions button,input')]
          const overflow=Math.max(...[box,...all('.histogram,.summary,.control,.actions,.results,.results > div,button')].map(e=>e.scrollWidth-e.clientWidth))
          const outside=columns.some(e=>rect(e).left<-1||rect(e).right>innerWidth+1)
          const clash=list=>list.some((e,i)=>i&&rect(e).left<rect(list[i-1]).right-0.5&&rect(e).top<rect(list[i-1]).bottom)
          return {width:Math.round(rect(box).width),height:Math.ceil(rect(box).height),heights,outside,overflow,
                  dark:document.documentElement.classList.contains('dark'),page:document.documentElement.scrollWidth-document.documentElement.clientWidth,
                  collision:clash(ticks)||clash(bars),touch:Math.min(...all('button').map(e=>rect(e).height))}
        })
        eq(data.heights,reference[55].slice(3))
        must(!data.outside&&data.overflow<=1&&data.page<=1&&!data.collision&&data.touch>=39,[width,size,data])
        eq(data.dark,mode==='dark')
        const file='trials-'+width+'-'+size+'.png'
        await p.setViewportSize({width,height:Math.max(1120,data.height+320)})
        await panel.evaluate(e=>e.scrollIntoView({block:'center',behavior:'instant'}))
        await panel.screenshot({path:out+'/'+file,animations:'disabled'})
        await p.setViewportSize({width,height:820})
        results.push({width,size,file,data,steps,zip})
      }
      const visit=async(suffix,id,fragment,question)=>{
        const link=main.locator('a[href$="'+suffix+'"]').first()
        const href=await link.evaluate(a=>a.href)
        await link.click()
        await p.waitForURL(href)
        await main.locator('#'+id).waitFor()
        await p.waitForFunction(t=>document.querySelector('main')?.innerText.includes(t),fragment)
        if(question){
          const answer=main.locator('details').filter({hasText:question}).first()
          if(!await answer.evaluate(e=>e.open))await answer.locator('summary').press('Enter')
          must(await answer.evaluate(e=>e.open),id)
        }
        const data=await main.evaluate(section=>({
          page:document.documentElement.scrollWidth-document.documentElement.clientWidth,
          errors:section.querySelectorAll('.katex-error').length,formulas:section.querySelectorAll('annotation').length,
          font:getComputedStyle(section.querySelector('p')).fontSize
        }))
        must(data.page<=1&&!data.errors&&data.font==='22px',[width,id,data])
        pages.push({width,id,data})
      }
      await visit('/papers/claude56-score-units','ten-runs','660','0.73 换成')
      await visit('/models/gpt6-factuality#astra63-judges','astra63-judges','771','找回 46 张')
      await visit('/papers/claude56-score-units#two-tables','two-tables','65.8%','稳定优势')
      await visit('/models/claude-repairs#pair','ten-trials','3.8 个百分点','过去十次都失败')
      await visit('/labs/repeat-trials#move-one','move-one','555','把正确结果往两头挪')
      await visit('/comparing-uncertain-scores#repeat-unit','repeat-unit','二十格','')
    }finally{await ctx.close()}
  }
  return {results,pages,errors}
}
