async page=>{
  const {base,out,target,term,zip,reference}=__CONFIG__
  const results=[],errors=[],pages=[]
  const must=(flag,data)=>{if(!flag) throw Error(JSON.stringify(data))}
  const eq=(a,b)=>must(JSON.stringify(a)===JSON.stringify(b),{got:a,expected:b})
  const digest=async p=>p.locator('main a[href$="/tool-queues.zip"]').first().evaluate(async a=>{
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
      const main=p.locator('main'),panel=main.locator('.queue-lab')
      await panel.waitFor()
      await p.waitForFunction(()=>{
        const h=document.querySelector('#queue-demo')?.getBoundingClientRect()
        return h?.top>=12 && h.top<innerHeight-10
      })
      eq(await digest(p),zip)
      const slots=panel.getByRole('group',{name:'可用工位数'})
      const order=panel.getByRole('group',{name:'开工优先级'})
      const slider=panel.getByRole('slider',{name:'复算用时'})
      const button=(group,v)=>group.getByRole('button',{name:String(v),exact:true})
      const inspect=async (count,e,policy)=>{
        const [, , ,work,span,lower,fastest,finish,plan]=reference.find(r=>r[0]===count && r[1]===e && r[2]===policy)
        const dom=await panel.evaluate(box=>{
          const all=s=>Array.from(box.querySelectorAll(s))
          const rows=all('.job').map(r=>{
            const label=r.getAttribute('aria-label')
            const [slot,start,end,queue]=label.match(/[0-9]+/g).map(Number)
            const rail=r.querySelector('.rail').getBoundingClientRect()
            const measure=key=>{
              const rect=r.querySelector(key)?.getBoundingClientRect()
              return !rect?null:[Math.round((rect.left-rail.left)*26/rail.width), Math.round(rect.width*26/rail.width)]
            }
            return {slot,start,end,queue,bar:measure('.running'),delay:measure('.delay'),range:r.lastElementChild.innerText}
          })
          return {rows,choice:all('button[aria-pressed=true]').map(b=>b.innerText),
                  value:box.querySelector('input').getAttribute('aria-valuetext'),
                  clock:all('.q-top strong').map(e=>Number.parseInt(e.innerText)),
                  status:box.querySelector('[role=status]').textContent}
        })
        eq(dom.choice,[String(count), policy])
        eq(dom.clock,[finish,work-finish])
        eq(dom.value,e+' 分钟')
        must(dom.status.includes('用时 '+finish+' 分钟')&&dom.status.includes('最长依赖链 '+span+' 分钟')
             &&dom.status.includes('最快 '+fastest+' 分钟')&&fastest>=lower,dom)
        eq(dom.rows.map(r=>[r.slot,r.start,r.end]),plan)
        const [,b,c,d,a]=plan
        for (const [i,r] of dom.rows.entries()){
          const ready=[0,2,2,2,c[2],Math.max(b[2],d[2],a[2])][i]
          eq(r.queue,r.start-ready)
          eq(r.range,r.start+'–'+r.end)
          eq(r.bar,[r.start,r.end-r.start])
          eq(r.delay,r.queue?[ready,r.queue]:null)
        }
      }
      const summary=main.locator('details').filter({hasText:'为什么 C 有三分钟'}).locator('summary')
      const reset=panel.getByRole('button',{name:'重置',exact:true})
      for(const size of [17,22]){
        if(size===22){
          await settings.click()
          await p.getByRole('slider',{name:/字号/}).press('End')
          await settings.click()
        }
        await p.waitForFunction(n=>getComputedStyle(document.querySelector('.vp-doc p')).fontSize===n+'px',size)
        await p.evaluate(()=>document.fonts.ready.then(()=>true))
        eq(await main.locator('.katex-error').count(),0)
        must((await main.locator('annotation').allTextContents()).some(m=>m.includes('lceil')&&m.includes('max')),'lower bound')
        await reset.press('Enter')
        await inspect(2,5,'BCED')
        await button(order,'BDCE').press('Space')
        await inspect(2,5,'BDCE')
        await button(order,'BCDE').click()
        await slider.press('Home')
        await inspect(2,1,'BCDE')
        await slider.press('End')
        await inspect(2,9,'BCDE')
        let tested=0
        const exhaustive=width===1440&&size===17
        for(const n of [1,2,3,10]){
          await button(slots,n).click()
          for(const seq of ['BCED','BDCE','BCDE']){
            await button(order,seq).click()
            await slider.press('Home')
            for(let tick=1;tick<=(exhaustive?9:1);tick++){
              if(tick>1)await slider.press('ArrowRight')
              await inspect(n,tick,seq)
              tested++
            }
          }
        }
        await reset.click()
        await button(order,'BDCE').click()
        await inspect(2,5,'BDCE')
        await summary.press('Enter')
        must(await summary.evaluate(e=>e.parentElement.open&&e.parentElement.innerText.includes('第 9 分钟')),'answer')
        await summary.press('Space')
        must(!await summary.evaluate(e=>e.parentElement.open),'open answer')
        const data=await panel.evaluate(box=>{
          const rect=e=>e.getBoundingClientRect()
          const all=s=>Array.from(box.querySelectorAll(s))
          const elements=[box,...all('.q-line,.q-line > div,.job > span,.choice,.choice > div,.q-top,.analysis,button')]
          const outside=elements.some(e=>rect(e).left<-1||rect(e).right>innerWidth+1)
          const rail=box.querySelector('.axis .rail')
          const ticks=all('.axis .rail span')
          // The outer labels are centered at 0 and 25 on a 26-minute rail.
          // Check the text against the neighboring headings, including the overhang.
          const excess=Math.max(...elements.filter(e=>e!==rail).map(e=>e.scrollWidth-e.clientWidth))
          const textRect=e=>{
            const r=document.createRange()
            r.selectNodeContents(e)
            return r.getBoundingClientRect()
          }
          const railExcess=rail.scrollWidth-rail.clientWidth
          const bounds=rect(rail)
          const headings=all('.axis > span').map(textRect)
          const axisClear=headings[0].right<textRect(ticks[0]).left &&
            headings[1].left>textRect(ticks.at(-1)).right &&
            getComputedStyle(rail).overflowX==='visible' &&
            Math.abs(railExcess-Math.max(0,rect(ticks.at(-1)).right-bounds.right))<=1 &&
            ticks.length===6 && ticks.every((el,i)=>{
              const t=rect(el)
              return Math.abs((t.left+t.right)/2-bounds.left-i*5*bounds.width/26)<1 &&
                textRect(el).bottom<=rect(box.querySelector('.job')).top+1
            })
          const overlap=ticks.some((e,i)=>i>0&&rect(e).left<rect(ticks[i-1]).right-.5)
          const touch=Math.min(...all('button').map(e=>rect(e).height))
          return {outside,excess,railExcess,axisClear,overlap,touch,width:Math.round(rect(box).width),height:Math.ceil(rect(box).height),
                  dark:document.documentElement.classList.contains('dark'),page:document.documentElement.scrollWidth-innerWidth}
        })
        const file='queues-'+width+'-'+size+'.png'
        await p.setViewportSize({width,height:Math.max(1120,data.height+320)})
        await panel.evaluate(e=>e.scrollIntoView({block:'center',behavior:'instant'}))
        await panel.screenshot({path:out+'/'+file,animations:'disabled'})
        await p.setViewportSize({width,height:820})
        must(data.axisClear&&!data.outside&&data.excess<=1&&data.page<=1&&!data.overlap&&data.touch>=41,[width,size,data])
        eq(data.dark,mode==='dark')
        results.push({width,size,file,data,tested,zip})
      }
      const visit=async(suffix,id,fragment,question)=>{
        const link=main.locator('a[href$="'+suffix+'"]').first()
        await link.waitFor()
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
      await visit('/agent-control-loop#dispatch','dispatch','分给两个空工位','结果按 B、C 排好了')
      await visit('/papers/flash-task-time#two-clocks','two-clocks','102','7.2 个场景')
      await visit('/models/kimi-k3#flash-teams','flash-teams','K3.2 Flash','十二次工具')
      await visit('/papers/flash-task-time#two-clocks','read-frontier','DeepSWE','60 分钟内完成')
      await visit('/models/deepseek-shared-history#flash-files','flash-files','96085','其余文件可以照旧用')
    }finally{await ctx.close()}
  }
  return {results,pages,errors}
}
