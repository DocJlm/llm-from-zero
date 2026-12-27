async page => {
  const {base,folder,books,original} = __CONFIG__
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
      const check=main.getByRole('region',{name:'核对下载文件'})
      const button=label=>check.getByRole('button',{name:label,exact:true})
      const record=async (book,kind,hash)=>{
        const box=check.locator('.identity.'+kind)
        await box.waitFor()
        const view=await check.innerText()
        const hint=check.locator('.file-counts')
        const counts=await hint.count()
        if(book.label==='assistant-workbook'&&kind==='current'){
          expect(counts===1&&view.includes('88 处')&&view.includes('85 份')&&view.includes('10 份异常样例'),view)
        }else expect(!counts,view)
        const link=await check.locator('.guide').getAttribute('href')
        expect(link.includes('/zh-cn/course/15-applications/'),link)
        const visible=await check.innerText()
        expect(visible.includes(hash),visible)
        const spill=await check.evaluate(el=>Math.max(el.scrollWidth-el.clientWidth,
          document.documentElement.scrollWidth-document.documentElement.clientWidth))
        expect(spill<=1,{width,kind,spill})
        visit.states.push({book:book.label,kind,link,counts,spill})
      }
      await p.goto(base+'zh-cn/resources/',{waitUntil:'networkidle'})
      await check.scrollIntoViewIfNeeded()
      await button('粘贴摘要').waitFor()
      await main.evaluate((e,size)=>e.style.fontSize=size+'px',font)
      await p.evaluate(()=>document.fonts.ready)
      await context.setOffline(true)
      offline=true
      await press(button('粘贴摘要'))
      for(const book of books){
        for(const [kind,hash] of [['retired',book.previous],...(book.label==='application-retrieval'?[['original',original]]:[])]){
          await check.locator('#zip-sha').fill(hash)
          await press(button('核对摘要'))
          await record(book,kind,hash)
        }
      }
      await press(button('选择文件'))
      for(const book of books){
        await check.locator('input[type=file]').setInputFiles(book.file)
        await check.locator('.identity.current').waitFor()
        await check.getByText(book.current,{exact:false}).first().waitFor()
        await record(book,'current',book.current)
      }
      const hint=check.locator('.file-counts')
      await hint.evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}))
      const file='workbook-'+width+'.png'
      await hint.screenshot({path:folder+'/'+file,animations:'disabled'})
      pictures.push({file,width})
      expect(!visit.requests.length,visit)
      offline=false
      await context.setOffline(false)
      const chapters=[
        ['untrusted-data-and-permissions#permission-replay','part15-permission-check.py','run.py --output'],
        ['retrieval-grounded-answers','1.99999999999999999','20e-1'],
        ['delivering-a-debuggable-assistant','只有任务编号','insufficient'],
        ['limited-tools','try_cards.py','两行都有版本字段']
      ]
      for(const [slug,...terms] of chapters){
        await p.goto(base+'zh-cn/course/15-applications/'+slug,{waitUntil:'networkidle'})
        if(slug==='delivering-a-debuggable-assistant'){
          const answer=main.locator('details').filter({hasText:'只有任务编号'})
          expect(await answer.count()===1,'answer missing')
          if(!await answer.evaluate(e=>e.open))await press(answer.locator('summary').first())
          await answer.getByText('只有任务编号',{exact:false}).first().waitFor()
          visit.answerOpened=await answer.evaluate(e=>e.open)
          expect(visit.answerOpened,'answer still closed')
        }
        if(slug.startsWith('untrusted-data-and-permissions')){
          const anchor=main.locator('#permission-replay')
          await anchor.waitFor()
          expect((await anchor.innerText()).includes('默认程序会做什么'),slug)
        }
        const text=await main.innerText()
        expect(terms.every(t=>text.includes(t)),{width,slug,missing:terms.filter(t=>!text.includes(t))})
        const spill=await p.evaluate(()=>document.documentElement.scrollWidth-document.documentElement.clientWidth)
        expect(spill<=1,{width,slug,spill})
        visit.lessons.push({slug,spill})
      }
      await p.goto(base+'zh-cn/labs/',{waitUntil:'networkidle'})
      const link=main.locator('a[href$="/untrusted-data-and-permissions#permission-replay"]').first()
      await link.waitFor()
      await press(link)
      await p.waitForURL('**/untrusted-data-and-permissions#permission-replay')
      await main.locator('#permission-replay').waitFor()
      await p.waitForFunction(()=>{const el=document.getElementById('permission-replay')
        if(!el)return false
        const top=el.getBoundingClientRect().top
        return top>20&&top<innerHeight/2
      })
      visit.fromLabDirectory=true
      visits.push(visit)
    }finally{await context.close()}
  }
  return {visits,pictures,errors}
}
