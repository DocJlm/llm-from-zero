async page => {
  const {base,folder,inputs,big}=__CONFIG__
  const errors=[],visits=[],pictures=[]
  const check=(pass,what)=>{if(!pass) throw Error(JSON.stringify(what))}
  for(const [width,font] of [[320,22],[390,17],[768,22],[1280,17]]){
    const touch=width<500
    const context=await page.context().browser().newContext({
      viewport:{width,height:960},hasTouch:touch,colorScheme:font===22?'dark':'light',reducedMotion:'reduce'
    })
    try{
      const p=await context.newPage()
      p.setDefaultTimeout(18000)
      const visit={width,font,touch,requests:[],files:[]}
      let offline=false
      p.on('pageerror',e=>errors.push(e.message.slice(0,180)))
      p.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text().slice(0,150))})
      p.on('request',r=>{if(offline&&/^https?:/.test(r.url()))visit.requests.push([r.method(),r.resourceType()])})
      p.on('response',r=>{if(r.status()>=400)errors.push(r.status())})
      const press=async el=>touch?await el.tap():await el.press('Enter')
      const main=p.locator('main .vp-doc')
      await p.goto(base+'zh-cn/course/16-multimodal/speech-generation-dialogue#wave-requests',{waitUntil:'networkidle'})
      const card=main.locator('.wave-lookup')
      const buttons=card.locator('button')
      const input=card.locator('input[type=file]')
      const message=card.getByRole('status')
      await card.waitFor()
      await main.evaluate((e,size)=>e.style.fontSize=size+'px',font)
      await p.evaluate(()=>document.fonts.ready)
      await card.scrollIntoViewIfNeeded()
      const count=async n=>{
        await card.getByText('原 WAV 完全相同的请求共 '+n+' 条',{exact:true}).waitFor()
        check(await card.locator('.runs div').count()===n,n)
      }
      await count(6)
      await context.setOffline(true)
      offline=true
      for(const [i,n,term] of [[1,1,'D02-0002'],[2,3,'D02-0015'],[3,4,'D02-0005'],[0,6,'D03-0011']]){
        await press(buttons.nth(i))
        await count(n)
        check((await message.innerText()).includes(term),term)
      }
      visit.example=true
      const expectations=[['WAV',6,'E05'],['FLAC',6,'E05'],['WAV',1,'E01'],['WAV',4,'T01'],['WAV',3,'T11']]
      for(const [i,[kind,n,code]] of expectations.entries()){
        const {file,hash}=inputs[i]
        await input.setInputFiles(file)
        await card.getByText('匹配到 '+kind+' · '+code,{exact:false}).first().waitFor()
        await count(n)
        if(kind==='FLAC') check((await message.innerText()).includes('这份 FLAC 选自 D03-0011'),kind)
        const summary=card.locator('details summary')
        if(i===1){
          if(width===320){
            for(const [name,target] of [['start',buttons.nth(1)],['result',message]]){
              await target.evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}))
              const hit=await target.evaluate(async el=>{
                await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)))
                const rect=el.getBoundingClientRect()
                return el.contains(document.elementFromPoint(rect.x+rect.width/2,rect.y+rect.height/2))
              })
              check(hit,'fixed navigation covers '+name)
              const file='lookup-'+width+'-'+name+'.png'
              await p.screenshot({path:folder+'/'+file,animations:'disabled'})
              pictures.push({file,width,hit})
            }
          }else{
            await card.evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}))
            const file='lookup-'+width+'.png'
            await card.screenshot({path:folder+'/'+file,animations:'disabled'})
            pictures.push({file,width})
          }
        }
        await press(summary)
        await card.getByText(hash,{exact:true}).waitFor()
        const overflow=await card.evaluate(el=>{
          const doc=document.documentElement
          const paths=[el,...el.querySelectorAll('button,label,.result,.runs,details,code')]
          return Math.max(doc.scrollWidth-doc.clientWidth,...paths.map(x=>x.scrollWidth-x.clientWidth))
        })
        check(overflow<=1,{width,kind,code,overflow})
        visit.files.push({kind,n,code,overflow})
        await press(summary)
      }
      await input.setInputFiles(inputs[5].file)
      await message.getByText('没有匹配的文件',{exact:false}).waitFor()
      check(await card.locator('details,.runs').count()===0,'stale match')
      visit.reject=true
      await input.setInputFiles(big)
      await message.getByText('8 MiB',{exact:false}).waitFor()
      visit.limit=true
      await press(buttons.first())
      await count(6)
      visit.clear=await input.evaluate(el=>el.files.length===0)
      const snippet=main.locator('details').filter({hasText:'自己从实验包查出这六个编号'})
      await press(snippet.locator('summary'))
      await snippet.locator('pre').filter({hasText:'pcm_ready_seconds'}).waitFor()
      await press(snippet.locator('summary'))
      check(!visit.requests.length,visit.requests)
      offline=false
      await context.setOffline(false)
      visits.push(visit)
    } finally {await context.close()}
  }
  return {visits,pictures,errors}
}
