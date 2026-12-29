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
          const board=main.locator('.gae-bias')
          check(await main.locator('#child-errors').count()===1,id)
          const selects=board.locator('select')
          for(const g of cases.variants.gaes){
            await selects.first().selectOption(g.critic)
            await selects.last().selectOption(String(g.gamma))
            await press(board.locator('button').nth([0,.8,1].indexOf(g.lam)))
            const got=await board.evaluate(el=>[...el.querySelectorAll('.fork b,.kv b')].map(b=>b.textContent))
            const want=[g.ea,g.eb].map(v=>(v>0?'+':'')+v).concat([g.target,g.mean,g.bias,g.variance].map(n=>n.toFixed(6)))
            check(JSON.stringify(got)===JSON.stringify(want),[got,want])
            check(await board.evaluate(el=>el.scrollWidth-el.clientWidth<=1 &&
              [...el.querySelectorAll('button,select')].every(n=>n.getBoundingClientRect().height>=44)),[width,px,g])
            record('grad',g.gamma,g.lam,g.critic,...got)
            if(g.gamma===.9&&g.lam===.8&&g.critic==='asymmetric-error'&&px===22)await capture(board,'bias')
          }
          const stop=main.locator('.episode-stop')
          for (const r of cases.variants.episodes){
            await press(stop.locator('.budget button').nth(r.cap-1))
            await press(stop.locator('.rules button').nth(['either','limit','past'].indexOf(r.rule)))
            const separate=stop.getByRole('checkbox')
            if(await separate.isChecked()!==r.separate){
              if(touch)await press(separate)
              else await separate.press('Space')
            }
            check(await separate.isChecked()===r.separate,[width,px,r.separate])
            const got=await stop.evaluate(el=>Array.from(el.querySelectorAll('.record'),line=>[
              line.querySelector('.caption b').textContent,Number(line.querySelector('.next .number').textContent),
              ...Array.from(line.querySelectorAll('li:not(.next)'),li=>[Number(li.querySelector('.number').textContent),
                li.querySelector('b').textContent,li.querySelector('.event').textContent,!!li.querySelector('.flag'),
                li.classList.contains('invalid')])
            ]))
            const want=[r.collected,r.replay].map(t=>[t.score+' 分',t.next_prompt,...t.events.map(e=>[e.draw,'+'+e.reward,
              e.after_eos?'重复':e.action==='EOS'?'结束':'作答',e.over_budget,e.after_eos||e.over_budget])])
            check(JSON.stringify(got)===JSON.stringify(want),[got,want])
            const verdict=await stop.locator('.verdict strong').textContent()
            check(verdict===(r.same_next?'题号相同':'题号不同')+' · 按正确规则应记 '+r.expected_score+' 分',verdict)
            check(await stop.evaluate(el=>el.scrollWidth-el.clientWidth<=1&&document.documentElement.scrollWidth-innerWidth<=1),r)
            record('stop',r.cap,r.rule,r.separate,got[0][0],got[1][0],got[0][1],got[1][1])
            if(px===17 && r.rule==='past' && r.cap===3 && !r.separate)await capture(stop,'cut')
          }
          const delta=await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth)
          check(delta<=1,[id,width,px,delta])
          visits.push([width,px,id,delta])
        }
        for(const el of await main.locator('a[href*=".zip"]').all()){
          const url=await el.evaluate(e=>e.href)
          check(url.startsWith(base),url)
          const label=await el.evaluate(e=>e.nextElementSibling?.innerText||'')
          check(label.includes('8.8 MB'),[url,label])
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
