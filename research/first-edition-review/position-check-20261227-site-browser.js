async page => {
  const {base,folder,slug,evidence,recheck}=__CONFIG__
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
      const info={width,font,touch,states:[],requests:[]}
      const root=base+'zh-cn/'
      const main=p.locator('main .vp-doc')
      const card=main.getByRole('region',{name:'逐次核对找回的位置'})
      const press=async el=>touch?await el.tap():await el.press('Enter')
      const choose=async (box,name)=>press(box.getByRole('button',{name,exact:true}))
      const shot=async (el,label)=>{
        const file=label+'-'+width+'.png'
        const height=Math.max(940,Math.ceil((await el.boundingBox()).height)+240)
        await p.setViewportSize({width,height})
        await p.waitForTimeout(360)
        await el.evaluate(t=>t.scrollIntoView({block:'center',behavior:'instant'}))
        await p.waitForTimeout(420)
        await el.screenshot({path:folder+'/'+file,animations:'disabled'})
        pictures.push({file,width})
        await p.setViewportSize({width,height:940})
        await p.waitForTimeout(360)
      }
      let checking=false
      let phase='exercise'
      p.on('requestfailed',r=>{
        const resource=new URL(r.url()).pathname.split('/').pop()
        ;(info.failed??=[]).push({phase,resource,reason:r.failure()?.errorText})
      })
      p.on('request',r=>{
        if (!checking || !/^https?:/.test(r.url()))return
        const url=new URL(r.url())
        check(url.origin===new URL(base).origin && !url.search, 'unplanned network destination')
        info.requests.push([r.method(),r.resourceType(),url.pathname.split('/').pop()])
      })
      await p.goto(root+slug+'#same-recall')
      await card.waitFor()
      const prefs=p.getByRole('button',{name:'阅读设置',exact:true})
      await prefs.waitFor()
      if(font===22){
        await prefs.click()
        await p.getByRole('slider',{name:/字号/}).press('End')
        await prefs.click()
      }
      await p.waitForFunction(n=>getComputedStyle(document.querySelector('main .vp-doc p')).fontSize===n+'px',font)
      await p.evaluate(()=>document.fonts.ready.then(()=>true))
      await p.waitForLoadState('networkidle')
      const snapshot=await card.ariaSnapshot()
      for(const title of ['都找回两个','一增一减','多找回两个','训练种子','序列编号','选择可见位置数'])check(snapshot.includes(title),title)
      const seedBox=card.getByRole('combobox',{name:'训练种子'})
      const seqBox=card.getByRole('combobox',{name:'序列编号'})
      const verify=async(seed,seq,n)=>{
        const idx=evidence.ids.indexOf(seq)*5+evidence.prefixes.indexOf(n)
        const teacher=evidence.teacher[idx]
        const keys=['uniform',String(seed)]
        const groups=keys.map(k=>evidence.groups[k][idx])
        const expected=groups.map(pair=>pair.flatMap(g=>[0,1,2,3].map(i=>4*g+i)))
        const chosen=card.locator('.prefixes button[aria-pressed=true]')
        await chosen.filter({hasText:new RegExp('^'+n+'[^0-9]?')}).waitFor()
        const actual=await card.evaluate(t=>{
          const pick=el=>Number(el.firstChild.textContent.trim())
          const spill=Math.max(document.documentElement.scrollWidth-innerWidth,
            ...[t,...t.querySelectorAll('.method,.choices,.answer,.prefixes,select,.trace,button,.cells,details,summary')].map(x=>x.scrollWidth-x.clientWidth))
          return {spill,teacher:[...t.querySelectorAll('.teacher + .cells b')].map(pick),
            positions:[...t.querySelectorAll('.method .cells')].map(e=>[...e.children].map(pick)),
            hits:[...t.querySelectorAll('.method .cells')].map(e=>[...e.querySelectorAll('.hit')].map(pick)),
            n:Number(t.querySelector('.prefixes [aria-pressed=true] strong').textContent),
            answer:[...t.querySelectorAll('.answer b')].map(e=>e.textContent.trim())}
        })
        const hits=expected.map(row=>row.filter(x=>teacher.includes(x)))
        const delta=[1,0].map(i=>teacher.filter(x=>hits[i].includes(x)&&!hits[1-i].includes(x)).join('、')||'无')
        const equal=(a,b)=>JSON.stringify(a)===JSON.stringify(b)
        check(Number(await seedBox.inputValue())===seed && Number(await seqBox.inputValue())===seq,[seed,seq])
        check(actual.n===n && actual.spill<=1 && equal(teacher,actual.teacher) && equal(expected,actual.positions)
           && equal(hits,actual.hits) && equal(delta,actual.answer),[width,seed,seq,n,actual,hits,delta])
        info.states.push({seed,seq,n,answer:actual.answer,spill:actual.spill})
      }
      await ctx.setOffline(true)
      checking=true
      await verify(133,354,64)
      await shot(card,'trace')
      await choose(card,'一增一减')
      await verify(133,325,32)
      await press(card.getByRole('button',{name:/^128 个位置/}))
      await verify(133,325,128)
      await seedBox.selectOption({label:'134'})
      await verify(134,325,128)
      await press(card.locator('summary'))
      await card.getByText(/有 39 次查询/).waitFor()
      await seedBox.selectOption({label:'135'})
      await seqBox.selectOption({label:'507'})
      await verify(135,507,128)
      await card.getByText(/有 35 次查询/).waitFor()
      await choose(card,'多找回两个')
      await verify(133,400,16)
      await card.getByText(/有 32 次查询/).waitFor()
      await choose(card,'都找回两个')
      await verify(133,354,64)
      await press(card.locator('summary'))
      info.offline=!await p.evaluate(()=>navigator.onLine)
      checking=false
      await ctx.setOffline(false)
      const exercise=main.locator('summary').filter({hasText:'用当前下载包复算全部位置'})
      await press(exercise)
      await press(main.getByRole('link',{name:'资源页的查图示例'}))
      await p.waitForURL('**/resources/#plot-labels')
      const panel=main.getByRole('region',{name:'核对下载文件'})
      await panel.waitFor()
      info.anchor=await main.locator('#plot-labels').isVisible()
      phase='resources'
      const candidates=panel.getByRole('group',{name:'免下载示例'})
      await candidates.scrollIntoViewIfNeeded()
      await p.waitForLoadState('networkidle')
      await ctx.setOffline(true)
      checking=true
      await choose(candidates,'分组检索图')
      await panel.getByText(/0.398、0.396、0.398/).waitFor()
      await panel.getByRole('link',{name:/indexpool-v1.zip/}).waitFor()
      const result=panel.locator('.media-sources')
      await shot(result,'lookup')
      const spill=await result.evaluate(t=>Math.max(document.documentElement.scrollWidth-innerWidth,t.scrollWidth-t.clientWidth))
      check(spill<=1,['lookup',spill])
      await choose(candidates,'训练损失图')
      await panel.getByText(/5.027.*0.190/).waitFor()
      check(!await p.evaluate(()=>navigator.onLine),'offline examples')
      info.auto=await p.evaluate(()=>[...document.querySelectorAll('link[rel="prefetch"]')]
        .map(link=>link.href.split('/').pop()).filter(k=>k.includes('answer-windows.md.')))
      info.samples=2
      if(recheck){
        check(info.auto.length===0,'unwanted prefetch link')
        const lesson=main.getByRole('link',{name:'取件卡实验',exact:true}).first()
        await lesson.scrollIntoViewIfNeeded()
        await p.waitForTimeout(500)
        const early=await p.evaluate(()=>performance.getEntriesByType('resource').filter(x=>x.name.includes('zh-cn_labs_answer-windows.md.')).length)
        check(early===0,'chapter loaded before click')
        checking=false
        await ctx.setOffline(false)
        const loaded=[]
        p.on('response',res=>{
          const name=new URL(res.url()).pathname.split('/').pop()
          if(name.includes('zh-cn_labs_answer-windows.md.')&&res.status()===200)loaded.push(name)
        })
        await press(lesson)
        await p.waitForURL('**/zh-cn/labs/answer-windows')
        await main.getByRole('heading',{level:1,name:/答案跨窗以后/}).waitFor()
        check(loaded.length>0,loaded)
        info.afterClick=loaded
      }
      checking=false
      visits.push(info)
    }finally{await ctx.close()}
  }
  return {visits,errors,pictures}
}
