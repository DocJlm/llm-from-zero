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
          if(id===911){
            const box=main.locator('.denoising-steps')
            const selector=box.getByRole('combobox')
            const data=cases.variants
            for(const run of data.variants){
              await selector.selectOption(String(run.index))
              for(const row of [0,1]){
                await press(box.getByRole('button',{name:'第 '+row+' 行',exact:true}))
                for(const [n,s] of run.steps.entries()){
                  await press(box.getByRole('button',{name:'第 '+(n+1)+' 轮',exact:true}))
                  const shown=await box.evaluate(e=>{
                    const all=sel=>Array.from(e.querySelectorAll(sel))
                    return {
                      cells:all('.board > div').map(el=>Array.from(el.children,x=>x.innerText.trim())),
                      picked:all('.board > .accepted small').map(t=>Number(t.innerText)),
                      summary:e.querySelector('.summary').innerText,
                      total:e.querySelector('.total').innerText,
                      display:e.querySelector('.display')?.innerText,
                      on:all('button[aria-pressed=true]').map(el=>el.innerText),
                      min:Math.min(...all('button,select').map(el=>el.getBoundingClientRect().height)),
                      overflow:Math.max(...[e,...all('.board > div')].map(el=>el.scrollWidth-el.clientWidth))
                    }
                  })
                  const before=s.before[row],picked=s.selected[row]
                  const expected=before.map((v,i)=>{
                    const choice=s.candidates[row][i]
                    return [String(i),v===5?'M':data.tokens[v],v===7?'占位':run.steps[0].before[row][i]!==5?'固定':
                      v!==5?'已填':picked.includes(i)?'写入':'待定',choice===-1?'':data.tokens[choice]]
                  })
                  check(JSON.stringify(shown.cells)===JSON.stringify(expected),shown)
                  check(shown.on.join('/')==='第 '+row+' 行/第 '+(n+1)+' 轮'&&shown.overflow<=1&&shown.min>=44,shown)
                  check(shown.summary.includes(s.remaining[row].length+' 个空位')&&shown.summary.includes('写入 '+picked.length+' 个'),shown)
                  check(String(shown.picked)===String([...picked].sort())&&shown.total.includes(run.candidates+' 个候选'),shown)
                  if(n===3){
                    const expected=run.display[row].map(i=>data.tokens[i]).join(' ')||'空串'
                    check(shown.display==='最终展示 · '+expected,shown)
                  }else check(shown.display===undefined,shown)
                  record(run.index,row,n+1,shown.picked,shown.display||'')
                  if(run.index===0&&row===0&&((n===0&&px===17)||(n===3&&px===22))) await capture(box,'step'+(n+1))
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
