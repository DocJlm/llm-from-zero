async page => {
  const {base,folder,items}=__CONFIG__
  const visits=[],errors=[],pictures=[],favicon=[]
  const assert=(ok,note)=>{if(!ok)throw Error(JSON.stringify(note))}
  for (const [width,font] of [[320,22],[390,17],[768,22],[1280,17]]) {
    const ctx=await page.context().browser().newContext({
      viewport:{width,height:930},colorScheme:font===22?'dark':'light',reducedMotion:'reduce'
    })
    try {
      const p=await ctx.newPage()
      p.setDefaultTimeout(27000)
      let checking=false
      const network=[]
      p.on('request',r=>{if(checking)network.push([r.method(),r.resourceType()])})
      p.on('pageerror',e=>errors.push(e.message.slice(0,135)))
      p.on('console',m=>{
        if(m.type()!=='error'&&!/hydration.*mismatch/i.test(m.text()))return
        if(m.location().url.endsWith('/favicon.ico')&&m.text().includes('404'))favicon.push(width)
        else errors.push(m.text().slice(0,170))
      })
      p.on('response',r=>{if(r.status()>=400)errors.push([r.status(),r.url().split('?')[0].slice(-90)])})
      const card=p.getByRole('region',{name:'核对下载文件'})
      const input=card.locator('input[type=file]')
      const field=card.getByRole('textbox')
      const match=card.locator('.identity')
      const material=card.locator('.media-sources')
      const press=async name=>card.getByRole('button',{name,exact:true}).press('Enter')
      const address=base+'zh-cn/resources/'
      await p.goto(address+'#check-lab-zip')
      await card.waitFor()
      const prefs=p.getByRole('button',{name:'阅读设置',exact:true})
      if (font===22) {
        await prefs.click()
        await p.getByRole('slider',{name:/字号/}).press('End')
        await prefs.click()
      }
      await p.waitForFunction(n=>getComputedStyle(document.querySelector('main .vp-doc p')).fontSize===n+'px',font)
      await p.evaluate(()=>document.fonts.ready.then(()=>true))
      await p.waitForTimeout(1300)
      const capture=async label=>{
        const name=label+'-'+width+'.png'
        await card.evaluate(el=>el.scrollIntoView({block:'start',behavior:'instant'}))
        const height=(await card.boundingBox()).height
        await p.setViewportSize({width,height:Math.ceil(Math.max(940,height+260))})
        await card.evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}))
        await p.waitForTimeout(300)
        await card.screenshot({path:folder+'/'+name,animations:'disabled'})
        pictures.push({file:name,width})
        await p.setViewportSize({width,height:930})
      }
      const states=[]
      const verify=async (kind,row)=>{
        await p.waitForFunction(h=>document.querySelector('.archive-check .digest span')?.textContent===h,row.hash)
        assert(await match.evaluate((el,k)=>el.classList.contains(k),kind),[width,kind,await match.innerText()])
        if (kind==='media') {
          await material.waitFor()
          const count=await material.locator('.places a').count()
          assert(count===row.copies,[count,row.hash])
          if (row.copies>4) {
            const details=material.locator('details summary')
            assert(await details.count()===1,'long list expected')
            await details.press('Space')
            assert(await material.locator('.places a:visible').count()===row.copies,'collapsed')
          }
          const links=await material.locator('.places a').evaluateAll(els=>els.map(e=>[e.textContent,e.pathname,e.hasAttribute('download')]))
          for (const [text,href,download] of links) {
            assert(download&&decodeURIComponent(href)===new URL(base).pathname+text,[href,text])
          }
          assert(links.some(l=>l[0]===row.path),'missing source')
          assert(await material.locator('.bundles a').count()===row.archives,'package association')
          if(row.hint)assert((await material.innerText()).includes(row.hint),[row.hint,await material.innerText()])
        }else assert(await material.count()===0,'stale material')
        const overflow=await card.evaluate(el=>Math.max(document.documentElement.scrollWidth-innerWidth,
          ...[el,...el.querySelectorAll('.places a,.credit,.bundles a,.origin,.filename,.identity,.digest span,.lesson')]
              .map(x=>x.scrollWidth-x.clientWidth)))
        assert(overflow<=1,[width,kind,row.path,overflow])
        states.push([kind,row.hash.slice(0,12),overflow])
      }
      checking=true
      for(const [button,key] of [['表格图','table'],['混叠信号','signal']]) {
        await press(button)
        await verify('media',items[key])
        assert((await match.innerText()).includes('未读取你的文件'),'example label')
        assert(await input.inputValue()==='', 'example opened a file')
        if(key==='table')await capture('example')
      }
      for(const key of ['table','renamed','tampered','clock','spoken','signal','package','svg','large']) {
        const row=items[key]
        await input.setInputFiles(row.file)
        await verify(row.kind,row)
        assert(!(await match.innerText()).includes('未读取你的文件'),'stale example')
        if(key==='renamed')assert((await match.innerText()).includes('文件名有变'),'rename')
        if(key==='table'||key==='clock')await capture(key)
      }
      await press('清空')
      assert(await match.count()===0,'clear')
      await press('粘贴摘要')
      await field.fill(items.table.hash.slice(1))
      await field.press('Enter')
      assert(await field.getAttribute('aria-invalid')==='true'&&await material.count()===0,'validation')
      for(const key of ['table','package','tampered','signal','large','clock']) {
        const row=items[key]
        await field.fill(' '+row.hash.toUpperCase()+' ')
        await field.press('Enter')
        await verify(row.kind,row)
      }
      await p.waitForTimeout(410)
      checking=false
      assert(network.length===0,network.slice(0,5))
      await material.locator('.origin .lesson').first().press('Enter')
      await p.waitForURL(base+'zh-cn/course/16-multimodal/speech-recognition')
      await p.locator('main .vp-doc h1').first().waitFor()
      const title=await p.locator('main .vp-doc h1').first().innerText()
      visits.push({width,font,states,requests:network.length,article:title.trim(),cleared:true,rejected:true})
    }finally{await ctx.close()}
  }
  return {visits,pictures,errors,favicon}
}
