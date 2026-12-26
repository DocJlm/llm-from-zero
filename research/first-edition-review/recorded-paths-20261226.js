async page=>{
  const {base,folder,entries,targets,anchor,old,other}=__CFG__
  const ok=(x,note)=>{if(!x)throw Error(JSON.stringify(note))}
  const visits=[],pictures=[],errors=[]
  for(const [width,size] of [[320,22],[390,17],[768,22],[1280,17]]){
    const dark=width===320||width===768
    const ctx=await page.context().browser().newContext({viewport:{width,height:940},reducedMotion:'reduce',colorScheme:dark?'dark':'light'})
    try{
      const p=await ctx.newPage()
      p.setDefaultTimeout(18000)
      p.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push([m.text().slice(0,170),m.location()?.url?.slice(-100)])})
      p.on('pageerror',e=>errors.push(e.message.slice(0,140)))
      p.on('response',r=>{if(r.status()>=400)errors.push([r.status(),r.url().slice(-120)])})
      const path=base+'resources/'
      let posts=0,external=0,queries=0
      p.on('request',r=>{
        if(!['GET','HEAD'].includes(r.method()))posts++
        if(/^https?:/.test(r.url())&&!r.url().startsWith(base.split('zh-cn/')[0]))external++
        if(r.url().includes('?')&&r.url().includes('sha256'))queries++
      })
      await p.goto(path)
      const settings=p.getByRole('button',{name:'阅读设置',exact:true})
      await settings.waitFor()
      if(size===22){
        await settings.click()
        await p.getByRole('slider',{name:/字号/}).press('End')
        await settings.click()
      }
      const ready=async()=>{
        await p.waitForFunction(n=>getComputedStyle(document.querySelector('main .vp-doc p')).fontSize===n+'px',size)
        await p.evaluate(()=>document.fonts.ready.then(()=>true))
      }
      await ready()
      const panel=p.getByRole('region',{name:'核对下载文件'})
      const editor=panel.locator('#zip-sha')
      const hint=panel.locator('.path-hint')
      const btn=name=>panel.getByRole('button',{name,exact:true})
      const picker=panel.locator('input[type=file]')
      const verdict=panel.locator('.verdict')
      let active=0,files=0,locations=0,maxOverflow=0
      const check=async row=>{
        await p.waitForFunction(hash=>document.querySelector('.archive-check .digest span')?.textContent===hash,row.hash)
        const info=await hint.evaluate(e=>{
          const bounds=e.getBoundingClientRect()
          const panel=e.closest('.archive-check')
          return {member:e.querySelector('.member-path')?.textContent,
            field:e.querySelector('.field-name')?.textContent,details:e.innerText,
            target:e.querySelector('a')?.getAttribute('href'),
            overflow:Math.max(document.documentElement.scrollWidth-innerWidth,
              -bounds.left,bounds.right-innerWidth,e.scrollWidth-e.clientWidth,panel.scrollWidth-panel.clientWidth)}
        })
        ok((await verdict.innerText())==='与现用 ZIP 一致'&&info.member===row.member&&info.field===row.field&&
           info.details.includes(row.message)&&info.target==='#'+anchor&&info.overflow<=1,{width,info})
        maxOverflow=Math.max(maxOverflow,info.overflow)
      }
      const shoot=async(el,label)=>{
        const file=label+'-'+width+'.png'
        const current=(await el.boundingBox()).height
        if(current>745)await p.setViewportSize({width,height:Math.ceil(current)+290})
        await el.evaluate(e=>e.scrollIntoView({block:'center',behavior:'instant'}))
        await p.waitForTimeout(300)
        await el.screenshot({path:folder+'/'+file,animations:'disabled'})
        pictures.push({file,width})
        if(current>745)await p.setViewportSize({width,height:940})
      }
      for(let i=0;i<entries.length;i++){
        const row=entries[i]
        if(i%4!==[320,390,768,1280].indexOf(width))continue
        await picker.setInputFiles(row.file)
        await check(row)
        files++
      }
      await btn('粘贴摘要').press('Enter')
      ok(await hint.count()===0,'cleared file result')
      const submit=async hash=>{
        await editor.fill(hash)
        await editor.press('Enter')
      }
      for(const row of entries){
        await submit(row.hash.toUpperCase())
        await check(row)
        active++
      }
      const selected=entries.find(r=>r.path.endsWith(width===320||width===768?'index-reuse-v1.zip':'assistant-research-v1.zip'))
      await submit(selected.hash)
      await check(selected)
      await shoot(hint,'hint')
      await editor.fill('abcd')
      ok(await hint.count()===0,'stale before submit')
      await editor.press('Enter')
      ok(await panel.locator('.warn').isVisible()&&await hint.count()===0,'invalid')
      for(const [hash,expected] of [[old,'匹配路径修订前的原包'],[other,'与现用 ZIP 一致'],['0'.repeat(64),'清单中没有这个摘要']]){
        await submit(hash)
        ok(await verdict.innerText()===expected&&await hint.count()===0,{width,expected})
      }
      await btn('清空').press('Space')
      ok(await editor.inputValue()===''&&await verdict.count()===0,'reset')
      await submit(selected.hash)
      await check(selected)
      const arrive=async (at,mark)=>{
        await p.waitForFunction(uri=>decodeURIComponent(location.href)===uri,at+'#'+mark)
        await p.locator('main #'+mark).waitFor()
        await ready()
        await p.waitForTimeout(570)
        const y=(await p.locator('main #'+mark).boundingBox()).y
        ok(y>=42&&y<=430,{width,mark,y})
        return y
      }
      await hint.locator('a').press('Enter')
      const position=await arrive(path,anchor)
      const answer=p.locator('main details summary').filter({hasText:'核对这条记录的方向'})
      await answer.press('Space')
      const open=answer.locator('..')
      ok((await open.innerText()).includes('拒绝读取'),'answer')
      await shoot(open,'detail')
      await answer.press('Enter')
      for(const [slug,mark] of Object.entries(targets)){
        const link=p.locator('main a[href$="/'+slug+'#'+mark+'"]:visible').first()
        await link.press('Enter')
        await arrive(base+slug,mark)
        if(mark==='two-workspaces'){
          const note=p.locator('main details summary').filter({hasText:'沿着候选里的一条引用找原因'})
          await note.press('Enter')
          ok((await note.locator('..').innerText()).includes('packet_id'),'binding')
          await note.press('Space')
        }
        await p.locator('main a[href$="/resources/#'+anchor+'"]').first().press('Enter')
        await arrive(path,anchor)
        locations++
      }
      ok(!posts&&!external&&!queries,{posts,external,queries})
      visits.push({width,size,files,active,locations,position,maxOverflow,posts,external,queries})
    }finally{await ctx.close()}
  }
  return {visits,pictures,errors}
}
