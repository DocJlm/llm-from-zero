async page => {
  const {base,folder} = __CONFIG__
  const visits=[],errors=[],pictures=[]
  const check=(ok,note)=>{ if(!ok)throw Error(JSON.stringify(note)) }
  for(const [width,font] of [[320,22],[390,17],[768,22],[1280,17]]){
    const touch=width<500
    const ctx=await page.context().browser().newContext({
      viewport:{width,height:940},colorScheme:font===22?'dark':'light',
      hasTouch:touch,reducedMotion:'reduce'
    })
    try{
      const p=await ctx.newPage()
      p.setDefaultTimeout(34000)
      p.on('pageerror',e=>errors.push(e.message.slice(0,130)))
      p.on('console',m=>{
        if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text().slice(0,160))
      })
      p.on('response',r=>{if(r.status()>=400)errors.push([r.status(),r.url().split('?')[0].slice(-96)])})
      const info={width,font,touch,visits:[]}
      const guide=base+'zh-cn/resources/memory-ledger'
      const part=base+'zh-cn/course/12-training-systems/'
      const speed=part+'training-profiling#count-whole-update'
      const budget=part+'training-plan-and-recovery#device-seconds'
      const main=p.locator('main .vp-doc')
      const measure=async url=>{
        await p.waitForURL(url)
        const heading=main.locator('#'+url.split('#')[1])
        await heading.waitFor()
        await p.waitForFunction(n=>getComputedStyle(document.querySelector('main .vp-doc p')).fontSize===n+'px',font)
        await p.evaluate(()=>document.fonts.ready.then(()=>true))
        await p.waitForTimeout(700)
        const m=await heading.evaluate(el=>({
          id:el.id,top:Math.round(el.getBoundingClientRect().top),
          spill:document.documentElement.scrollWidth-innerWidth,
          math:document.querySelectorAll('main .katex-error').length
        }))
        check(m.top>=0&&m.top<670&&m.spill<=1&&!m.math,[width,m])
        info.visits.push(m)
      }
      const press=async el=>touch?await el.tap():await el.press('Enter')
      const follow=async (name,url)=>{
        const link=main.getByRole('link',{name,exact:true})
        await link.waitFor()
        check(await link.evaluate(el=>el.href)===url,[name,url])
        await press(link)
        await measure(url)
      }
      const shot=async key=>{
        const file=key+'-'+width+'.png'
        await p.screenshot({path:folder+'/'+file,animations:'disabled'})
        pictures.push({file,width})
      }
      await p.goto(guide)
      await main.getByRole('link',{name:'梯度累积时容易漏掉的计数'}).waitFor()
      const prefs=p.getByRole('button',{name:'阅读设置',exact:true})
      if(font===22){
        await prefs.click()
        await p.getByRole('slider',{name:/字号/}).press('End')
        await prefs.click()
      }
      await follow('梯度累积时容易漏掉的计数',speed)
      await shot('clock')
      const code=main.locator('pre').filter({hasText:'per_round = 2 * 4 * 8'})
      check((await code.innerText()).includes('per_round * rounds / seconds'),'sample')
      const table=main.locator('table').filter({hasText:'4 轮 × 64'})
      check(await table.locator('tbody tr').count()===3,'rows')
      const question=main.locator('details').filter({hasText:'直接乘累积轮数行不行'})
      const summary=question.locator('summary')
      const answer=question.getByText('用 15 除以 0.75', {exact:false})
      check(!await answer.isVisible(),'answer already visible')
      await press(summary)
      await answer.waitFor()
      await question.evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}))
      await p.waitForTimeout(280)
      info.answerSpill=await question.evaluate(el=>Math.max(el.scrollWidth-el.clientWidth,document.documentElement.scrollWidth-innerWidth))
      check(info.answerSpill<=1,'question overflow')
      await shot('practice')
      await press(summary)
      check(!await answer.isVisible(),'still open')
      await follow('实验里怎样用十次计时核对有效目标',part+'training-profiling#updates-and-targets')
      const panel=p.getByRole('region',{name:'Lab67 两次 CPU 运行的普通计时'})
      await panel.waitFor()
      await panel.getByText('读者包复跑',{exact:true}).click()
      const verdict=await panel.getByRole('status').innerText()
      check(verdict.includes('读者包复跑'),verdict)
      info.replay=verdict.replace(/\s+/g,' ')
      await p.goto(guide)
      await follow('设备秒和墙钟时间',budget)
      const example=main.getByText('按秒计费就是',{exact:false})
      check((await example.innerText()).includes('0.02 元')&&(await example.innerText()).includes('0.04'),'examples')
      await shot('cost')
      await follow('速率有没有数完整次更新',speed)
      visits.push(info)
    }finally{await ctx.close()}
  }
  return {visits,errors,pictures}
}
