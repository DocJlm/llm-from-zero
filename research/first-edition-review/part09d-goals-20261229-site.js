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
          const question=main.locator('details summary').filter({hasText:'查看解答'}).last()
          await press(question)
          check(await question.evaluate(e=>e.parentElement.open)===(px===17),id)
          record('exercise',px===17)
          if(id===908){
            const box=main.locator('.future-tokens')
            const rows=box.getByRole('combobox')
            const starts=box.locator('.tokens button')
            const offsets=box.locator('.offsets button')
            const data=cases.variants
            for(const mode of ['parallel','sequential']){
              await rows.nth(1).selectOption(mode)
              for(const line of [0,1]){
                await rows.first().selectOption({index:line})
                for(const offset of [1,2,3]){
                  await press(offsets.nth(offset-1))
                  for(let t=0;t<8;t++){
                    await press(starts.nth(t))
                    const shown=await box.evaluate(e=>{
                      const all=s=>[...e.querySelectorAll(s)]
                      return {
                        ids:all('.tokens b').map(el=>el.innerText),
                        roles:all('.tokens button').map(el=>el.className),
                        text:e.querySelector('.activity').innerText,
                        score:e.querySelector('.target-text').innerText,
                        teacher:e.querySelector('.teacher-text').innerText,
                        which:e.querySelector('.answer strong').innerText,
                        selected:all('.tokens button[aria-pressed=true]').length,
                        min:Math.min(...all('button,select').map(x=>Math.min(x.getBoundingClientRect().height,x.getBoundingClientRect().width))),
                        overflow:Math.max(...[e,...all('button')].map(x=>x.scrollWidth-x.clientWidth))
                      }
                    })
                    const target=data.labels[line][t][offset-1]
                    const active=data.active[mode][offset-1][line][t]
                    const expected=(active?'可构造表示':'无法构造有效表示')+' · '+(target===-100?'不计分':'计分')
                    check(shown.text===expected&&shown.selected===1&&shown.min>=44&&shown.overflow<=1,shown)
                    check(shown.which==='位置 '+t+' + '+offset+' → '+(t+offset),shown)
                    const teacher=[]
                    for(let i=0;i<8;i++){
                      const future=mode==='sequential'&&t<i&&i<t+offset&&data.docs[line][i]===data.docs[line][t]&&data.docs[line][i]!==-1
                      const role=t===i?'anchor':future?'teacher':i===t+offset&&target!==-100?'target':'other'
                      check(shown.roles[i]===role&&shown.ids[i]===data.names[data.tokens[line][i]],shown)
                      if(future) teacher.push(shown.ids[i])
                    }
                    if(!active)check(shown.teacher.includes('归零'),shown)
                    else if(teacher.length)check(shown.teacher.includes(teacher.join('、')),shown)
                    else check(shown.teacher.includes('前缀'),shown)
                    if(target===-100)check(shown.score.includes('系数为 0。'),shown)
                    else check(shown.score.includes('目标是 '+data.names[target]+'。')&&
                      shown.score.includes('系数为 '+['1/7','0.025','0.1'][offset-1]+'。'),shown)
                    record(mode,line,offset,t,target,active)
                    if(mode==='sequential'&&offset===3&&t===0&&((line===0&&px===17)||(line===1&&px===22))){
                      await capture(box,line===0?'target':'padding')
                    }
                  }
                }
              }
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
          check(label.includes('504.8 KB'),[url,label])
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
