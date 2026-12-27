async page => {
  const {base,folder,slug} = __CONFIG__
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
      const card=main.getByRole('region',{name:'改动查卡请求'})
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
      p.on('request',r=>{
        if (!checking || !/^https?:/.test(r.url()))return
        const url=new URL(r.url())
        check(url.origin===new URL(base).origin && !url.search, 'unplanned network destination')
        info.requests.push([r.method(),r.resourceType(),url.pathname.split('/').pop()])
      })
      await p.goto(root+slug+'#card-inputs')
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
      const status=card.getByRole('status')
      const inspect=card.locator('summary')
      const records=card.locator('.record')
      const snapshots=await card.ariaSnapshot()
      for(const s of ['想查的卡号','想查的版本','C02','card-v2','核对原始返回码'])check(snapshots.includes(s),[width,s])
      check(await records.count()===4,'record count')
      await ctx.setOffline(true)
      checking=true
      const verify=async(cardId,version,expected,phrase)=>{
        await status.filter({hasText:phrase}).waitFor({timeout:8000})
        for (const name of [cardId,version]){
          check(await card.getByRole('button',{name,exact:true}).getAttribute('aria-pressed')==='true',name)
        }
        const actual=await records.evaluateAll(rows=>rows.map(el=>[
          ...[...el.querySelectorAll('.pair span')].map(e=>e.textContent),
          el.querySelector('.outcome').textContent,
          el.querySelectorAll('.stale').length
        ]))
        const map=[
          ['C01','card-v1','查到 C01查卡 1 次'],
          ['C01','card-v2','版本不符查卡 0 次'],
          ['C02','card-v1','卡号越界查卡 0 次'],
          ['C02','card-v2','卡号越界查卡 0 次']
        ]
        const want=expected.map(i=>[...map[i],Number(map[i][0]!==cardId)+Number(map[i][1]!==version)])
        check(JSON.stringify(actual)===JSON.stringify(want),[want,actual])
        const spill=await card.evaluate(t=>Math.max(document.documentElement.scrollWidth-innerWidth,
          ...[t,...t.querySelectorAll('.record,.switches,.pair,.outcome,.inspect,button,details,summary')].map(e=>e.scrollWidth-e.clientWidth)))
        check(spill<=1,[width,cardId,version,spill])
        info.states.push({cardId,version,expected,spill})
      }
      await verify('C01','card-v1',[0,0,0,0],'四行送出')
      await choose(card,'C02')
      await verify('C02','card-v1',[0,2,0,2],'刚填的是')
      await choose(card,'card-v2')
      await verify('C02','card-v2',[0,2,1,3],'只有第四行')
      await shot(card,'shot')
      await press(inspect)
      await card.getByText(/task_version_mismatch/).first().waitFor()
      const codes=await card.locator('.inspect code').allTextContents()
      check(codes.join('/')==='ok/succeeded/task_card_not_allowed/not_started/task_version_mismatch/not_started/task_card_not_allowed/not_started',codes)
      await choose(card,'C01')
      await verify('C01','card-v2',[0,0,1,1],'新版存不存在')
      await press(inspect)
      await choose(card,'card-v1')
      await verify('C01','card-v1',[0,0,0,0],'四行送出')
      info.offline=!await p.evaluate(()=>navigator.onLine)
      checking=false
      await ctx.setOffline(false)
      const link=main.locator('a[href="#replay-card-inputs"]').filter({hasText:'单步练习'})
      await press(link)
      await p.waitForURL('**#replay-card-inputs')
      info.anchor=await main.locator('#replay-card-inputs').isVisible()
      visits.push(info)
    }finally{await ctx.close()}
  }
  return {visits,errors,pictures}
}
