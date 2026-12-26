async page=>{
  const {base,folder}=__CFG__
  const ok=(x,note)=>{if(!x)throw Error(JSON.stringify(note))}
  const visits=[],pictures=[],errors=[]
  const lesson='course/12-training-systems/sharded-training-state'
  const guide='resources/memory-ledger'
  const second='course/11-reinforcement/rl-resource-costs'
  const saved=base+lesson
  for(const [width,after] of [[320,1280],[390,768],[768,390],[1280,320]]){
    const size=width===320||width===768?22:17
    const ctx=await page.context().browser().newContext({viewport:{width,height:930},reducedMotion:'reduce',colorScheme:size===22?'dark':'light'})
    try{
      const p=await ctx.newPage()
      p.setDefaultTimeout(20000)
      p.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push([m.text().slice(0,170),m.location()?.url?.slice(-100)])})
      p.on('pageerror',e=>errors.push(e.message.slice(0,140)))
      p.on('response',r=>{if(r.status()>=400)errors.push([r.status(),r.url().slice(-120)])})
      const ready=async()=>{
        await p.waitForFunction(n=>getComputedStyle(document.querySelector('main .vp-doc p')).fontSize===n+'px',size)
        await p.evaluate(()=>document.fonts.ready.then(()=>true))
      }
      const button=name=>p.getByRole('button',{name,exact:true})
      const recent=p.locator('.reading-library ol a[href$="/'+lesson+'"]')
      const favorite=p.locator('.reading-library ul a[href$="/'+lesson+'"]')
      await p.goto(saved)
      await button('收藏本篇').waitFor()
      if(size===22){
        await button('阅读设置').click()
        await p.getByRole('slider',{name:/字号/}).press('End')
        await button('阅读设置').click()
      }
      await ready()
      await button('收藏本篇').press('Enter')
      await button('已收藏').waitFor()
      const para=p.locator('main #zero-capacity + p')
      await para.waitFor()
      ok((await para.innerText()).includes('万亿参数')&&await para.locator('.katex').count()>=1,'formula')
      const measure=async()=>para.evaluate(e=>{
        const r=e.getBoundingClientRect()
        const math=e.querySelector('.katex-html').getBoundingClientRect()
        return {height:r.height,y:r.top,offset:(128-r.top)/r.height,
          pageOverflow:document.documentElement.scrollWidth-innerWidth,math:[math.width,math.height]}
      })
      await para.evaluate(e=>{
        const r=e.getBoundingClientRect()
        window.scrollTo({top:scrollY+r.top+r.height*0.45-128,behavior:'instant'})
      })
      await p.waitForTimeout(650)
      const first=await measure()
      ok(Math.abs(first.offset-.45)*first.height<1.5&&Math.max(...first.math)>0&&first.pageOverflow===0,{width,first})
      const control=p.locator('.reading-progress')
      await control.waitFor()
      const name=await control.getAttribute('aria-label')
      ok(name.includes('15.6 GB')&&name.includes('阅读进度'),{width,name})
      const percent=Number(name.match(/阅读进度 (\d+)%/)[1])
      ok(percent>0&&percent<100,percent)
      const shoot=async (label,w)=>{
        const file=label+'-'+width+'.png'
        await p.screenshot({path:folder+'/'+file,clip:{x:0,y:0,width:w,height:480}})
        pictures.push({file,width:w,from:width})
      }
      await shoot('first',width)
      await p.goto(base+'reading')
      await recent.waitFor()
      await favorite.waitFor()
      const note=await recent.evaluate(e=>e.nextElementSibling.innerText)
      ok(note.includes('15.6 GB')&&note.includes('页面位置 '+percent+'%'),note)
      await p.reload()
      await favorite.waitFor()
      await p.setViewportSize({width:after,height:870})
      await recent.press('Enter')
      await p.waitForURL(saved)
      await para.waitFor()
      await ready()
      await button('已收藏').waitFor({state:'attached'})
      await p.waitForTimeout(1000)
      const restored=await measure()
      const drift=Math.abs(first.offset-restored.offset)*restored.height
      ok(drift<=2&&restored.pageOverflow===0&&restored.math.every(x=>x>0),{width,after,first,restored,drift})
      await shoot('restored',after)
      await p.getByRole('link',{name:'显存计算器',exact:true}).first().press('Enter')
      await p.waitForFunction(path=>decodeURIComponent(location.href)===path,base+guide+'#先动手改几个条件')
      await ready()
      const calc=p.locator('main .memory-estimator')
      const info=calc.getByRole('status')
      await calc.getByRole('button',{name:'1T · 分到 1024 卡'}).press('Enter')
      await calc.getByRole('button',{name:'聚集一组',exact:true}).press('Space')
      const roomy=await info.innerText()
      ok(roomy.includes('0.448')&&roomy.includes('15.552'),roomy)
      await calc.getByRole('combobox',{name:/^容量单位/}).selectOption('GB')
      const tight=await info.innerText()
      ok(tight.includes('0.651')&&tight.includes('超出容量'),tight)
      await button('搜索教程').click()
      const search=p.locator('.VPLocalSearchBox')
      await search.locator('input[type=search]').fill('每一批拿到的是哪一版')
      const url=base+second+'#batch-versions'
      await p.waitForFunction(link=>document.querySelector('.VPLocalSearchBox a.result')?.href===link,url,{timeout:25000})
      await search.locator('a.result').first().click()
      await p.waitForURL(url)
      const panel=p.locator('.batch-clock')
      await panel.waitFor()
      await ready()
      await p.waitForTimeout(620)
      const anchor=(await p.locator('main #batch-versions').boundingBox()).y
      ok(anchor>=45&&anchor<400,{width,anchor})
      await panel.getByRole('button',{name:'28 秒',exact:true}).press('Enter')
      const last=await panel.locator('.batch').last().innerText()
      ok(last.includes('排队 32 秒')&&last.includes('差 2 版'),last)
      await p.goto(base+'reading')
      await favorite.waitFor()
      await p.locator('.reading-library ul button[aria-label^="移除收藏"]').press('Space')
      await favorite.waitFor({state:'detached'})
      await recent.waitFor()
      await p.reload()
      await recent.waitFor()
      ok(await favorite.count()===0,'favorite persisted after removal')
      visits.push({width,after,size,first,restored,drift,percent,anchor,removed:true,history:true})
    }finally{await ctx.close()}
  }
  return {visits,pictures,errors}
}
