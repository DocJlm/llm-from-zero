async page => {
  const {base,folder,reference} = __CONFIG__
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
      const root=base+'zh-cn/'
      const guide=root+'course/15-applications/fusion-and-reranking'
      const lab=root+'labs/graph-paths'
      const budget=lab+'#edge-budget'
      const exercise=lab+'#four-of-six'
      info.states=[]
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
      const open=async url=>{
        await p.goto(url)
        await measure(url)
      }
      await p.goto(guide)
      const prefs=p.getByRole('button',{name:'阅读设置',exact:true})
      await prefs.waitFor()
      if(font===22){
        await prefs.click()
        await p.getByRole('slider',{name:/字号/}).press('End')
        await prefs.click()
      }

      await follow('三个社团的推荐目录',budget)
      const board=p.getByRole('region',{name:'三个社团的推荐名额'})
      await board.waitFor()
      const choose=async name=>press(board.getByRole('button',{name,exact:true}))
      const shot=async name=>{
        const file=name+'-'+width+'.png'
        const height=Math.max(940,Math.ceil((await board.boundingBox()).height)+200)
        if(height!==940)await p.setViewportSize({width,height})
        await p.waitForTimeout(300)
        await board.evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}))
        await p.waitForTimeout(420)
        const hidden=await board.evaluate(el=>Array.from(el.querySelectorAll('button')).some(b=>{
          const r=b.getBoundingClientRect()
          return !b.contains(document.elementFromPoint(r.left+r.width/2,r.top+r.height/2))
        }))
        check(!hidden,[width,'button behind another element'])
        await board.screenshot({path:folder+'/'+file,animations:'disabled'})
        pictures.push({width,file,height})
        if(height!==940){await p.setViewportSize({width,height:940});await p.waitForTimeout(360)}
      }
      const labels={source:'按起点排',rounds:'轮流分配',pairs:'成对保留'}
      const verify=async (mode,n)=>{
        const expected=reference.find(v=>v.mode===mode&&v.budget===n)
        await p.waitForTimeout(125)
        const actual=await board.evaluate(el=>({
          pressed:el.querySelector('.options [aria-pressed=true]')?.innerText,
          limit:+el.querySelector('.limit b').innerText,
          left:el.querySelector('.limit button:first-child').disabled,
          right:el.querySelector('.limit button:last-child').disabled,
          order:[...el.querySelectorAll('.strip span')].map(v=>v.innerText.replace(/[^ABC]/g,'')),
          kept:[...el.querySelectorAll('.strip .active span')].map(v=>v.innerText.replace(/[^ABC]/g,'')),
          destinations:[...el.querySelectorAll('.answers strong')].map(v=>v.innerText),
          output:el.querySelector('[role=status]').innerText.replace(/\s/g,''),
          spill:Math.max(...[el,...el.querySelectorAll('.strip div,.answers div,button')].map(e=>e.scrollWidth-e.clientWidth)),
          viewport:document.documentElement.scrollWidth-innerWidth
        }))
        const msg=[width,mode,n,actual]
        check(actual.limit===n && actual.left===(n===1) && actual.right===(n===6),msg)
        check(labels[mode]===actual.pressed&&actual.spill<=1&&actual.viewport<=1,msg)
        check(actual.order.join()===expected.order.join(),msg)
        check(actual.kept.join()===expected.order.slice(0,expected.used).join(),msg)
        check(actual.destinations.join()===expected.destinations.map(arr=>arr.join('、')||'查不到').join(),msg)
        check(actual.output==='用了'+expected.used+'条，'+expected.covered+'个社团能查到推荐。其中有'+expected.twoWay+
          '对能往返，另有'+expected.oneWay+'条单向箭头。'+(expected.used<n?'还空着1个名额。':''),msg)
        return {mode,budget:n,output:actual.output,spill:actual.spill}
      }
      await verify('source',4)
      await shot('source')
      await choose('减少一条')
      await choose('减少一条')
      await choose('减少一条')
      for(const [index,mode] of ['source','rounds','pairs'].entries()){
        await choose(labels[mode])
        const up=index!==1
        for(let i=0; i<6; i++){
          const n=up?i+1:6-i
          if(i)await choose(up?'增加一条':'减少一条')
          info.states.push(await verify(mode,n))
          if(mode==='pairs'&&n===3)await shot('pairs')
        }
      }
      await choose('还原')
      await verify('source',4)
      info.reset=true
      info.details=0
      for(const [prompt,word] of [['把上限减到三条','两对'],['记录写着同一个编号','5,798']]){
        const summary=main.locator('details summary').filter({hasText:prompt})
        await press(summary)
        await p.waitForTimeout(300)
        check(await summary.evaluate((el,v)=>el.parentElement.open&&el.parentElement.innerText.includes(v),word),prompt)
        info.details++
      }
      await open(exercise)
      await press(main.getByRole('link',{name:'查询时的候选数',exact:true}))
      await p.waitForURL(guide)
      await follow('三个社团的推荐目录',budget)
      visits.push(info)
    }finally{await ctx.close()}
  }
  return {visits,errors,pictures}
}
