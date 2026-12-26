async page=>{
  const {base,folder,checks,commands,samples}=__CFG__
  const ok=(x,note)=>{if(!x)throw Error(JSON.stringify(note))}
  const rows=[],errors=[],packages=[],found=[],pictures=[]
  for(const [width,size] of [[320,22],[390,17],[768,22],[1280,17]]){
    const ctx=await page.context().browser().newContext({viewport:{width,height:930},reducedMotion:'reduce',colorScheme:width===320?'dark':'light'})
    try{
      const p=await ctx.newPage()
      p.setDefaultTimeout(20000)
      p.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push([m.text().slice(0,170),m.location()?.url?.slice(-100)])})
      p.on('pageerror',e=>errors.push(e.message.slice(0,140)))
      p.on('response',r=>{if(r.status()>=400)errors.push([r.status(),r.url().slice(-120)])})
      for(const [i,rec] of checks.entries()){
        await p.goto(base+rec.page)
        const link=p.locator('a[href$="/'+rec.name+'"]').first()
        await link.waitFor({state:'attached'})
        if(i===0&&size===22){
          const settings=p.getByRole('button',{name:'阅读设置',exact:true})
          await settings.click()
          await p.getByRole('slider',{name:/字号/}).press('End')
          await settings.click()
        }
        if(i!==1){
          await p.waitForFunction(n=>getComputedStyle(document.querySelector('main .vp-doc p')).fontSize===n+'px',size)
        }
        await p.evaluate(()=>document.fonts.ready.then(()=>true))
        await link.evaluate(a=>{
          for(let e=a.parentElement;e;e=e.parentElement)if(e.tagName==='DETAILS')e.open=true
          a.scrollIntoView({block:'center',behavior:'instant'})
        })
        await p.waitForTimeout(280)
        const got=await link.evaluate(a=>{
          const badge=a.nextElementSibling
          if(!badge?.classList.contains('zip-space'))return {missing:true}
          const b=badge.getBoundingClientRect()
          return {url:a.getAttribute('href'),title:badge.title,text:badge.innerText.replace(/\s+/g,' '),
            spans:Array.from(badge.children,s=>s.innerText),left:b.left,right:b.right,height:b.height,
            maxOverflow:Math.max(document.documentElement.scrollWidth-innerWidth,badge.scrollWidth-badge.clientWidth),
            font:getComputedStyle(badge).fontSize}
        })
        ok(!got.missing&&got.left>=-1&&got.right<=width+1&&got.maxOverflow<=1,{width,i,got})
        ok(rec.href===got.url&&rec.title===got.title&&rec.labels.join(',')===got.spans.join(','),{width,i,got,rec})
        rows.push({width,size,page:rec.page,...got})
        if([0,1,3].includes(i)&&[320,1280].includes(width)){
          const file='download-'+width+'-'+i+'.png'
          const y=await link.evaluate(a=>a.nextElementSibling.getBoundingClientRect().top)
          await p.screenshot({path:folder+'/'+file,clip:{x:0,y:Math.max(0,y-124),width,height:298}})
          pictures.push({file,width,page:rec.page})
        }
        if(i===0){
          const source=(await p.locator('main pre code').allTextContents()).join('\n')
          for(const command of commands)ok(source.includes(command),command)
          const button=p.locator('main details summary').filter({hasText:'断网还能'}).first()
          await button.press('Enter')
          ok(await button.evaluate(e=>e.parentElement.open&&e.parentElement.innerText.includes('忽略的文件')),'answer')
          await button.press('Space')
          const file=await link.evaluate(async a=>{
            const r=await fetch(a.href),buf=await r.arrayBuffer()
            const d=await crypto.subtle.digest('SHA-256',buf)
            return [r.status,buf.byteLength,Array.from(new Uint8Array(d),v=>v.toString(16).padStart(2,'0')).join('')]
          })
          ok(JSON.stringify(file)===JSON.stringify([200,samples.size,samples.sha256]),file)
          packages.push({width,file})
        }
        if(i===1){
          const panel=p.locator('.archive-check')
          await panel.getByRole('button',{name:'粘贴摘要'}).click()
          await panel.locator('textarea').fill(samples.sha256)
          await panel.locator('textarea').press('Enter')
          await panel.locator('.verdict').waitFor()
          ok((await panel.locator('.verdict').innerText()).includes('与现用 ZIP 一致'),'match')
          const lesson=p.locator('a[href$="#selected-labs"]').first()
          await lesson.press('Enter')
          await p.waitForURL(base+checks[0].page+'#selected-labs')
          await p.locator('#selected-labs').waitFor()
          await p.waitForTimeout(500)
          const y=(await p.locator('#selected-labs').boundingBox()).y
          ok(y>=50&&y<420,{width,y})
          found.push({width,y})
        }
      }
    }finally{await ctx.close()}
  }
  return {rows,packages,found,errors,pictures}
}
