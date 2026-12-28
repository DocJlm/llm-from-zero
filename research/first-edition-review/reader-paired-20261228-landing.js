async page=>{
  const {base}=__CONFIG__
  const start=base+'zh-cn/', story=start+'course/15-applications/retrieval-answer-evaluation'
  const controls=[],errors=[]
  const query='两张表差 10 题'
  const check=(ok,why)=>{if(!ok)throw Error(JSON.stringify(why))}
  for (const width of [320,1280]){
    const c=await page.context().browser().newContext({viewport:{width,height:915},hasTouch:width===320,reducedMotion:'reduce'})
    try{
      const p=await c.newPage()
      p.setDefaultTimeout(14000)
      p.on('pageerror',e=>errors.push(e.message.slice(0,180)))
      p.on('response',r=>{if(r.status()>=400)errors.push(r.status())})
      const activate=async el=>{if (width===320)await el.tap();else await el.press('Enter')}
      const go=async url=>{
        const response=await p.goto(url,{waitUntil:'networkidle'})
        check(response.ok(),url)
      }
      await go(story)
      const save=p.getByRole('button',{name:'收藏本篇',exact:true})
      await activate(save)
      const saved=p.getByRole('button',{name:'已收藏',exact:true})
      await saved.waitFor()
      check(await saved.getAttribute('aria-pressed')==='true','not saved')
      await go(start+'papers/pixtral')
      await p.getByRole('button',{name:'搜索教程',exact:true}).click()
      const panel=p.locator('.VPLocalSearchBox')
      await panel.locator('input[type=search]').fill(query)
      const lead=panel.locator('a.result').first()
      await lead.waitFor()
      const href=await lead.evaluate(el=>el.href)
      check(href===story+'#paired-hits',{width,query,href})
      await lead.click()
      await p.waitForURL(href)
      const target=p.locator('main .paired-hits')
      await target.waitFor()
      await p.waitForFunction(()=>{
        const y=document.querySelector('#paired-hits')?.getBoundingClientRect().top
        return y>20&&y<innerHeight-50
      })
      // Let hash navigation and the resize observer settle before measuring a separate reading action.
      await p.waitForTimeout(3300)
      const heading=await p.locator('main #paired-hits').evaluate(el=>el.getBoundingClientRect().top)
      check(heading>=20&&heading<840,{width,heading})
      // First leave without a second scroll. The resume label must describe the heading that is in view.
      await go(start+'reading')
      const historic=p.locator('main [aria-labelledby=recent-reading] li').filter({hasText:'检索，还是发生在回答'}).first()
      await historic.waitFor()
      const atLink=await historic.locator('small').innerText()
      await historic.locator('a').click()
      await p.waitForURL(story)
      await saved.waitFor()
      await p.waitForTimeout(3300)
      const returned=await p.locator('main #paired-hits').evaluate(el=>el.getBoundingClientRect().top)
      check(Math.abs(returned-heading)<5,{heading,returned})
      await p.evaluate(()=>{
        const card=document.querySelector('main .paired-hits')
        window.scrollTo({top:scrollY+card.getBoundingClientRect().top-120,behavior:'instant'})
      })
      await p.waitForFunction(()=>document.querySelector('.reading-progress')?.title.includes('阅读进度'))
      const buttonTitle=await p.locator('.reading-progress').first().getAttribute('title')
      await p.waitForTimeout(800)
      const initial=await target.evaluate(el=>el.getBoundingClientRect().top)
      check(Math.abs(initial-120)<2,{width,initial})
      await go(start+'reading')
      const item=p.locator('main .saved-item')
      const link=p.locator('main [aria-labelledby=recent-reading] a[href$="/retrieval-answer-evaluation"]')
      await link.waitFor()
      check(await item.count()===1&&await item.locator('a').evaluate(el=>el.href)===story,'library entry')
      const caption=await link.locator('..').locator('small').innerText()
      check(caption.length>0,caption)
      const namesExercise=caption.includes('只有 10 道题变了吗')
      await link.click()
      await p.waitForURL(story)
      await saved.waitFor()
      await p.waitForFunction(()=>{
        const y=document.querySelector('main .paired-hits')?.getBoundingClientRect().top
        return y>0&&y<innerHeight-80
      })
      await p.waitForTimeout(500)
      const restored=await target.evaluate(el=>el.getBoundingClientRect().top)
      check(Math.abs(restored-initial)<7,{initial,restored,caption})
      await go(start+'reading')
      await activate(item.locator('button'))
      await p.getByText('已移除收藏。',{exact:true}).waitFor()
      await p.reload({waitUntil:'networkidle'})
      check(await item.count()===0&&await link.count()===1,'removal vs history')
      controls.push({width,query,heading,atLink,returned,caption,buttonTitle,namesExercise,initial,restored,removed:true})
    }finally{await c.close()}
  }
  return {controls,errors}
}
