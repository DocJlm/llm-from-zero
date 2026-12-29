async page=>{
  const {base,folder,rows}=__CONFIG__
  const checks=[],screens=[],errors=[],visits=[]
  const requireOK=(ok,items)=>{if(!ok) throw new Error(JSON.stringify(items).slice(0,700))}
  for(const width of [320,390,768,1280]){
    const touch=width<768
    const ctx=await page.context().browser().newContext({
      viewport:{width,height:touch?760:960},hasTouch:touch,reducedMotion:'reduce',locale:'zh-CN'
    })
    try{
      const p=await ctx.newPage()
      p.setDefaultTimeout(10000)
      p.on('pageerror',e=>errors.push(e.message.slice(0,150)))
      p.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text())) errors.push(m.text().slice(0,150))})
      p.on('response',r=>{if(r.status()>=400)errors.push(r.status())})
      p.on('request',r=>{if(/^https?:/.test(r.url())&&!r.url().startsWith(base)) errors.push('external')})
      const activate=async el=>{
        await el.evaluate(node=>node.scrollIntoView({block:'center',behavior:'instant'}))
        if(touch) await el.tap()
        else await el.press('Enter')
      }
      const article='zh-cn/course/05-text-language/sampling#greedy-rounding'
      const full='zh-cn/course/14-evaluation-reliability/calibrating-confidence#calibration-rounding'
      requireOK((await p.goto(base+article,{waitUntil:'networkidle'})).ok(),'entry')
      await p.evaluate(()=>document.fonts.ready)
      const widget=p.getByRole('region',{name:'比较分数和保存后的概率'})
      await widget.waitFor()
      await p.locator('main .sampling-lab').waitFor()
      const select=async(group,name)=>{
        const btn=widget.getByRole('group',{name:group,exact:true}).getByRole('button',{name,exact:true})
        if(await btn.getAttribute('aria-pressed')!=='true')await activate(btn)
        requireOK(await btn.getAttribute('aria-pressed')==='true',name)
      }
      requireOK((await widget.getByRole('status').innerText()).includes('又写了一个字'),'initial')
      for(const px of [17,22]){
        await p.evaluate(n=>{
          document.documentElement.style.setProperty('--ev-doc-font-size',n+'px')
          document.documentElement.classList.toggle('dark',n===22)
        },px)
        for(const row of rows){
          const {higher,temperature,bits}=row
          await select('原始分数',higher===null?'同分':higher===1?'学':'EOS')
          await select('温度',String(temperature))
          await select('保存概率','FP'+bits)
          const state=await widget.evaluate(el=>({
            saved:[...el.querySelectorAll('.saved')].map(x=>Number(x.textContent)),
            scores:[...el.querySelectorAll('.candidate dd:first-of-type')].map(x=>x.textContent),
            output:[...el.querySelectorAll('.outcome span')].map(x=>x.textContent),
            explanation:el.querySelector('.reason').textContent,
            overflow:Math.max(...[el,...el.querySelectorAll('button, .candidate, .buttons, .outcome, dd')].map(e=>e.scrollWidth-e.clientWidth)),
            page:document.documentElement.scrollWidth-innerWidth,
            font:parseFloat(getComputedStyle(el).fontSize)
          }))
          const answer=id=>id===6?'选 6，遇到 EOS，停止':'选 1，接上“学”，继续'
          requireOK(state.saved.every((x,i)=>x===row.saved[i])&&state.saved.length===2,state)
          requireOK(state.scores.length===2&&state.scores.every((x,i)=>x===(row.scores[i]?'1 / '+1024*temperature:'0')),state)
          requireOK(state.output[0]===answer(row.scoreID)&&state.output[1]===answer(row.savedID),state)
          requireOK(state.explanation.includes(higher===null?'一开始':row.kept.length===1?'分开':higher===6?'又写了':'漏掉'),state)
          requireOK(state.overflow<=1 && state.page<=1,{width,px,state})
          checks.push([width,px,higher,temperature,bits,...state.saved,row.scoreID,row.savedID,state.font,state.overflow,state.page])
          if(higher===6&&temperature===4&&((bits===16&&px===17)||(bits===32&&px===22))){
            const name='pair-'+width+'-'+bits+'.png'
            await p.setViewportSize({width,height:Math.ceil((await widget.boundingBox()).height)+360})
            await widget.evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}))
            await widget.screenshot({path:folder+'/'+name,animations:'disabled'})
            screens.push(name)
            await p.setViewportSize({width,height:touch?760:960})
          }
        }
      }
      for(const label of ['只看到两列','如果两行都印成']){
        const summary=p.locator('main summary').filter({hasText:label})
        await activate(summary)
        requireOK(await summary.evaluate(el=>el.parentNode.open),label)
      }
      const jump=async target=>{
        const anchor='#'+target.split('#')[1]
        const a=p.locator('main a[href$="'+anchor+'"]:not(.header-anchor)').first()
        await activate(a)
        await p.waitForURL(base+target)
        await p.locator('main '+anchor).waitFor()
        requireOK(!await p.locator('main .katex-error').count(),target)
      }
      await jump(full)
      await p.locator('.calibration-threshold').waitFor()
      const follow=p.locator('main summary').filter({hasText:'校准改善了分类能力吗'})
      await activate(follow)
      requireOK((await follow.locator('..').innerText()).includes('两项计数未必一样'),width)
      await jump(article)
      await widget.waitFor()
      visits.push(width)
    }finally{await ctx.close()}
  }
  return {checks,screens,visits,errors}
}
