async page=>{
  const {base,folder,items}=__CONFIG__
  const events=[],errors=[],downloads=[],views=[]
  const requireValue=(ok,v)=>{if(!ok) throw Error(JSON.stringify(v).slice(0,380))}
  for (const width of [320,1280]) {
    const phone=width===320
    const ctx=await page.context().browser().newContext({viewport:{width,height:880},hasTouch:phone,
      acceptDownloads:true,locale:'zh-CN',reducedMotion:'reduce',colorScheme:phone?'dark':'light'})
    const press=async el=>{
      await el.evaluate(e=>e.scrollIntoView({block:'center',behavior:'instant'}))
      if(phone) await el.tap()
      else await el.press('Enter')
    }
    try {
      const p=await ctx.newPage()
      p.setDefaultTimeout(16000)
      p.on('pageerror',e=>errors.push(e.message.slice(0,120)))
      p.on('response',r=>{if(r.status()>=400) errors.push([r.status(),r.url().slice(base.length)])})
      p.on('request',r=>{
        if(r.method()!=='GET'||(/^https?:/.test(r.url())&&!r.url().startsWith(base)))errors.push('unexpected request')
      })
      const open=async slug=>{
        const res=await p.goto(base+slug,{waitUntil:'networkidle',timeout:45000})
        requireValue(res.ok(),slug)
        await p.evaluate(async phone=>{
          document.documentElement.style.setProperty('--ev-doc-font-size',phone?'22px':'17px')
          await document.fonts.ready
        },phone)
      }
      const download=async(el,name,key)=>{
        const wait=new Promise((resolve,reject)=>{
          p.once('download',resolve)
          ctx.once('page',child=>child.once('download',resolve))
          setTimeout(()=>reject(Error('missing '+name)),20000)
        })
        await press(el)
        const file=await wait
        requireValue(file.suggestedFilename()===name,file.suggestedFilename())
        const dest=width+'-'+key+'-'+name
        await file.saveAs(folder+'/'+dest)
        downloads.push([width,key,name,dest])
        return folder+'/'+dest
      }
      const status=async label=>{
        const overflow=await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth)
        requireValue(overflow<=1,[width,label,overflow])
        views.push([width,label,overflow])
      }
      const actual=[]
      for (const item of items){
        await open(item.slug)
        const link=p.locator('main a[href$="/'+item.name+'"]').first()
        const url=await link.evaluate(e=>e.href)
        requireValue(url===base+item.path,url)
        await status(item.name)
        if(item.app==='evidence'){
          const question=p.getByText('为什么保存后有两个按钮会暂时变灰？',{exact:true})
          await press(question)
          const content=await question.evaluate(e=>e.closest('details').innerText)
          requireValue(content.includes('distribution-v1/ui')&&content.includes(':disabled="busy"'),content)
          await status('answer')
          await press(question)
        }
        actual.push(await download(link,item.name,item.app))
      }
      await open('zh-cn/resources/')
      const scope=p.locator('main .archive-check')
      const input=scope.locator('input[type=file]')
      const result=scope.locator('.identity')
      const anchor=result.locator('a[download="browser-MIT.txt"]')
      const check=async (tag,hash,expected,show)=>{
        await scope.locator('.record .digest span').filter({hasText:hash}).first().waitFor()
        const text=await result.innerText()
        requireValue(text.includes(expected),[tag,text])
        requireValue((await anchor.count())===Number(show),[tag,'link'])
        await status(tag)
        if(show){
          requireValue(await anchor.evaluate(a=>a.href)===base+'notices/browser-MIT.txt',tag)
          await download(anchor,'browser-MIT.txt',tag)
        }
        events.push([width,tag,expected,show])
      }
      for (const [i,item] of items.entries()){
        await input.setInputFiles(actual[i])
        await check(item.app+'-current',item.current,'与现用 ZIP 一致',false)
      }
      await press(scope.getByRole('button',{name:'粘贴摘要'}))
      const field=scope.locator('#zip-sha')
      const submit=async hash=>{await field.fill(hash);await field.press('Enter')}
      for(const item of items){
        await submit(item.previous)
        await check(item.app+'-old',item.previous,'这份旧包里的安装文件与现用版相同',true)
        await result.screenshot({path:folder+'/'+width+'-'+item.app+'.png',animations:'disabled'})
        if(item.retired) {
          await submit(item.retired[0])
          await check(item.app+'-earliest',item.retired[0],'请回实验页核对版本和用法',false)
        }
        for(const [idx,h] of item.hashes.entries()){
          await submit(h)
          await check(item.app+'-member-'+idx,h,item.browserMember,true)
        }
      }
      await submit('0'.repeat(64))
      await check('unknown','0'.repeat(64),'清单中没有这个摘要',false)
    }finally{await ctx.close()}
  }
  return {events,errors,downloads,views}
}
