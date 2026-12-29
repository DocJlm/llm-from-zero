async page=>{
  const {base,slugs,cases,folder}=__CONFIG__
  const visits=[],errors=[],states=[],links=[]
  const check=(ok,msg)=>{if(!ok)throw Error(JSON.stringify(msg).slice(0,420))}
  for (const width of [320,1280]){
    const touch=width===320
    const ctx=await page.context().browser().newContext({viewport:{width,height:touch?780:920},
      hasTouch:touch,reducedMotion:'reduce',locale:'zh-CN'})
    try{
      const p=await ctx.newPage()
      p.setDefaultTimeout(8000)
      p.on('pageerror',e=>errors.push(e.message.slice(0,140)))
      p.on('response',r=>{if (r.status()>=400)errors.push([r.status(),r.url().slice(base.length)])})
      p.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text().slice(0,140))})
      const press=async el=>{
        await el.evaluate(e=>e.scrollIntoView({block:'center',behavior:'instant'}))
        if(touch)await el.tap()
        else await el.press('Enter')
      }
      const main=p.locator('main')
      for(const [key,slug] of Object.entries(slugs)){
        const id=Number(key)
        await p.emulateMedia({colorScheme:'light'})
        check((await p.goto(base+slug,{waitUntil:'networkidle'})).ok(),slug)
        await p.evaluate(()=>document.fonts.ready)
        for(const px of [17,22]){
          await p.emulateMedia({colorScheme:px===22?'dark':'light'})
          await p.waitForFunction(n=>document.documentElement.classList.contains('dark')===(n===22),px)
          await p.evaluate(n=>document.documentElement.style.setProperty('--ev-doc-font-size',n+'px'),px)
          const capture=async (box,flag)=>{
            const original=p.viewportSize()
            const height=Math.ceil((await box.boundingBox()).height)+300
            if(height>original.height)await p.setViewportSize({width,height})
            await box.evaluate(e=>e.scrollIntoView({block:'center',behavior:'instant'}))
            await box.screenshot({path:folder+'/'+id+'-'+width+'-'+flag+'.png',animations:'disabled'})
            if(height>original.height)await p.setViewportSize(original)
          }
          const record=(...values)=>states.push([width,px,id,...values])
          const question=main.locator('details summary').last()
          await press(question)
          check(await question.evaluate(e=>e.parentElement.open)===(px===17),id)
          record('exercise',px===17)
          const box=main.locator('.prefix-gradient')
          const slider=box.locator('input[type=range]')
          for(const kind of ['KL','CE']){
            await press(box.locator('.toggle button').nth(+(kind==='CE')))
            for(const percent of [1,20,40,50,55,58,60,80,99]){
              const jump=[40,58,60,80].indexOf(percent)
              if(jump>=0)await press(box.locator('.shortcuts button').nth(jump))
              else if(percent===1||percent===99)await slider.press(percent===1?'Home':'End')
              else await slider.evaluate((el,n)=>{el.value=String(n);el.dispatchEvent(new Event('input',{bubbles:true}))},percent)
              check(await slider.inputValue()===String(percent),percent)
              const nums=await box.locator('.cost,.loss,.fixed,.extra,.full').allTextContents()
              const row=cases.variants.rows.find(v=>v.kind===kind&&v.percent===percent)
              if(row)check(nums.join('|')===['A','B','loss','fixed','extra','full'].map(s=>row[s].toFixed(6)).join('|'),[row,nums])
              const moves=await box.locator('.decision strong').allTextContents()
              check(moves.join('/')===[nums[3],nums[5]].map(s=>+s===0?'不变':+s<0?'调高':'调低').join('/'),[moves,nums])
              const wide=await box.evaluate(el=>({w:el.scrollWidth,c:el.clientWidth,items:[...el.querySelectorAll('*')].filter(i=>i.getBoundingClientRect().right>el.getBoundingClientRect().right+1||i.scrollWidth-i.clientWidth>2).slice(0,12).map(i=>[i.tagName,i.className,i.clientWidth,i.scrollWidth,i.getBoundingClientRect().width])}))
              check(wide.w<=wide.c+1,[width,px,percent,wide])
              record('root',kind,percent,nums,moves)
              if((kind==='KL'&&percent===58&&px===17)||(kind==='CE'&&percent===60&&px===22))
                await capture(box,kind)
            }
          }
          const delta=await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth)
          check(delta<=1,[id,width,px,delta])
          visits.push([width,px,id,delta])
        }
        for(const el of await main.locator('a[href*=".zip"]').all()){
          const url=await el.evaluate(e=>e.href)
          check(url.startsWith(base),url)
          const label=await el.evaluate(e=>e.nextElementSibling?.innerText||'')
          check(label.includes(url.includes('shift-reload')?'27 KB':'17.8 MB'),[url,label])
          const result=await p.evaluate(async path=>{
            const res=await fetch(path,{cache:'no-store'})
            if(!res.ok)throw Error(path)
            const blob=await res.arrayBuffer()
            const hash=await crypto.subtle.digest('SHA-256',blob)
            return [blob.byteLength,Array.from(new Uint8Array(hash),n=>n.toString(16).padStart(2,'0')).join('')]
          },url)
          check(result[1]===cases.packages[url.slice(base.length)].sha256,result)
          links.push([width,id,url.slice(base.length),...result])
        }
      }
    }finally{await ctx.close()}
  }
  return {visits,errors,links,states}
}
