async page => {
  const {base,folder} = __CONFIG__
  const errors=[],visits=[],pictures=[]
  const expect=(condition,note)=>{if(!condition)throw new Error(JSON.stringify(note))}
  for(const [width,font] of [[320,22],[390,17],[768,22],[1280,17]]){
    const touch=width<500
    const context=await page.context().browser().newContext({
      viewport:{width,height:960},hasTouch:touch,colorScheme:font===22?'dark':'light',reducedMotion:'reduce'
    })
    try{
      const p=await context.newPage()
      p.setDefaultTimeout(40000)
      const visit={width,font,touch,states:[],requests:[],lessons:[]}
      let offline=false
      p.on('pageerror',e=>errors.push(e.message.slice(0,130)))
      p.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text().slice(0,140))})
      p.on('request',r=>{if(offline&&/^https?:/.test(r.url()))visit.requests.push([r.method(),r.resourceType()])})
      p.on('response',r=>{if(r.status()>=400)errors.push(r.status())})
      const press=async el=>touch?await el.tap():await el.press('Enter')
      const main=p.locator('main .vp-doc')
      const section=async (slug,id)=>{
        await p.goto(base+'zh-cn/'+slug+'#'+id,{waitUntil:'networkidle'})
        await main.evaluate((e,size)=>e.style.fontSize=size+'px',font)
        await p.evaluate(()=>document.fonts.ready)
        await main.locator('#'+id).scrollIntoViewIfNeeded()
      }
      const inspect=async (slug,id)=>{
        const current=main.locator('#'+id)
        await current.waitFor()
        const reading=await current.evaluate(el=>{
          const doc=document.documentElement
          return {heading:el.textContent.trim(),width:doc.clientWidth,overflow:doc.scrollWidth-doc.clientWidth}
        })
        expect(reading.overflow<=1,{slug,reading})
        visit.lessons.push({slug,id,...reading})
      }
      await section('models/claude-constitutional','different-stages')
      await inspect('models/claude-constitutional','different-stages')
      const go=main.locator('a[href$="constitutional-feedback#who-said-24"]')
      await press(go)
      const label='labs/constitutional-feedback'
      await p.waitForURL('**/'+label+'#who-said-24')
      await p.waitForLoadState('networkidle')
      await main.evaluate((e,size)=>e.style.fontSize=size+'px',font)
      await inspect(label,'who-said-24')
      const item=main.locator('details').filter({hasText:'展开输出和手算'})
      const summary=item.locator('summary')
      expect(await item.count()===1,'solution count')
      await summary.scrollIntoViewIfNeeded()
      await context.setOffline(true)
      offline=true
      await press(summary)
      const out=item.locator('pre').first()
      await out.waitFor({state:'visible'})
      const printed=(await out.innerText()).trim().split('\n')
      expect(printed.length===3&&printed[0].endsWith('0.475021')&&printed[2].endsWith('0.574443'),printed)
      expect(await item.locator('.katex').count()>0,'equation')
      const overflow=await item.evaluate(el=>document.documentElement.scrollWidth-document.documentElement.clientWidth)
      expect(overflow<=1,{width,overflow})
      const formula=item.locator('.katex-display')
      await formula.evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}))
      const size=await formula.evaluate(el=>{
        const visual=el.querySelector('.katex-html')
        const {top,bottom}=el.getBoundingClientRect()
        return {width:el.clientWidth,content:el.scrollWidth,ink:visual.scrollWidth,top,bottom}
      })
      expect(size.width>0&&size.content<=size.width+1&&size.ink<=size.width+1,{width,size})
      expect(size.top>55&&size.bottom<950,{width,size})
      const inline=await item.evaluate(el=>{
        const edge=el.getBoundingClientRect()
        const spans=[...el.querySelectorAll('.katex')].filter(n=>!n.closest('.katex-display'))
        return Math.max(0,...spans.flatMap(n=>{
          const rect=n.getBoundingClientRect()
          return [edge.left-rect.left,rect.right-edge.right]
        }))
      })
      expect(inline<=1,{width,inline})
      const terms=await item.locator('li').evaluateAll(rows=>rows.map(e=>{
        const end=e.querySelector('.katex')
        return {characters:e.textContent.trim().length,endsWithMath:!!end&&e.textContent.trimEnd().endsWith(end.textContent.trimEnd())}
      }))
      expect(terms.length===2&&terms.every(t=>t.endsWithMath),{width,terms})
      visit.states.push({printed,overflow,size,inline,terms})
      const file='area-'+width+'.png'
      await p.screenshot({path:folder+'/'+file,animations:'disabled'})
      pictures.push({file,width})
      await press(summary)
      await out.waitFor({state:'hidden'})
      await context.setOffline(false)
      offline=false
      expect(!visit.requests.length,visit.requests)
      await p.goto(base+'zh-cn/models/hunyuan-turbos',{waitUntil:'networkidle'})
      const names=main.locator('a[href$="hunyuan-t1#platform-dates"]')
      await press(names)
      await p.waitForURL('**/models/hunyuan-t1#platform-dates')
      await p.waitForLoadState('networkidle')
      await main.evaluate((e,size)=>e.style.fontSize=size+'px',font)
      await inspect('models/hunyuan-t1','platform-dates')
      await section('models/glm51-glm52','kernel-move')
      await inspect('models/glm51-glm52','kernel-move')
      const condition=main.locator('details').filter({hasText:'展开看分支选择'})
      await press(condition.locator('summary'))
      await condition.getByText('127 满足',{exact:false}).first().waitFor({state:'visible'})
      visit.branch=true
      visits.push(visit)
    } finally { await context.close() }
  }
  return {visits,pictures,errors}
}
