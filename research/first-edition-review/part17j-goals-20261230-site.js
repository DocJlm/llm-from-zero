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
          await p.evaluate(()=>{
            window.copied=[]
            Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:async s=>{window.copied.push(s)}}})
          })
          const cmds=["python -B -X utf8 labs/124-research-reporting/reporting_v1.py --out labs/runs/my-report-check","python -B -X utf8 labs/124-research-reporting/compare_claims.py --out my-edits\npython -B -X utf8 labs/124-research-reporting/check_claims.py --cases my-edits/fix_both/input.json --out my-check"]
          const blocks=main.locator('div.language-powershell')
          check(await blocks.count()===cmds.length,[id,'commands'])
          for(const [i,expected] of cmds.entries()){
            const block=blocks.nth(i)
            if(!await block.isVisible())await press(block.locator('xpath=ancestor::details[1]').locator('summary').first())
            await block.hover()
            await press(block.locator('button.copy'))
            await p.waitForFunction(n=>window.copied.length===n,i+1)
            const value=await p.evaluate(n=>window.copied[n],i)
            check(value.trimEnd()===expected,[i,value.slice(0,120),expected.slice(0,120)])
            record('command',i,value.trimEnd())
          }


          const d=cases.variants,s=cases.scores
          const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b)

          const claims=main.locator('[data-reporting-mode=claims]'),summary=main.locator('[data-reporting-mode=denominators]'),edits=main.locator('.claim-edits')
          for(const row of s.base){
            await claims.locator('select').selectOption(row.id)
            const view=await claims.locator('pre').evaluate(e=>JSON.parse(e.textContent).view)
            check(view.text===row.text&&view.id===row.id&&view.numeric_status===row.numeric_status&&view.semantic_status==='not_evaluated',row.id)
            const labels={matched:'声明数值相符',mismatch:'声明数值不符',not_checked:'没有数值探针'}
            check(await claims.locator('[data-value=numeric-status]').innerText()===labels[row.numeric_status],row.id)
            check(same(view.checks.map(({factDetail,...r})=>[r.fact,r.actual,r.expected,r.matched]),row.checks.map(r=>[r.fact,r.actual,r.expected,r.matched])),row.id)
            check(!await claims.locator('.rr-review').count(),row.id)
            const toggle=claims.locator('.rr-actions button').first()
            await press(toggle)
            check((await claims.locator('.rr-review').textContent()).includes(view.author_review.rewrite),row.id)
            await press(toggle)
            record('claim',row.id,row.numeric_status,row.checks.length)
          }
          for(const split of ['all','development','confirmation'])for(const [i,metric] of ['complete','micro','macro'].entries()){
            await summary.locator('select').nth(0).selectOption(split)
            await summary.locator('select').nth(1).selectOption(metric)
            const v=await summary.locator('pre').evaluate(e=>JSON.parse(e.textContent).view)
            check(v.modelAccuracy===null,split)
            for(const policy of ['atomic','adjacent']){
              const [,,total,full,n,hit,den,,macro]=s.views.find(r=>r[0]===split&&r[1]===policy)
              const expected=[full/n,hit/den,macro][i]
              check(Math.abs(v.totals[policy].value-expected)<1e-12&&v.rows.length===total&&v.unknown.length===total-n,[split,policy,metric])
              check(await summary.locator('[data-value='+policy+']').textContent()===(100*expected).toFixed(2)+'%',[policy,metric])
            }
            record('coverage',split,metric,v.deltaPP)
            if(px===17&&metric==='complete'&&split==='confirmation')await capture(summary,'coverage')
          }
          for(const row of d){
            await edits.locator('select').selectOption(row.example)
            check(await edits.locator('.sentence').textContent()===row.text,row.example)
            check(!await edits.locator('.feedback').count(),row.example)
            for(const guess of ['matched','mismatch','not_checked']){
              const button=edits.locator('[data-guess='+guess+']')
              await press(button)
              const feedback=await edits.locator('.feedback strong').textContent()
              check(feedback.startsWith(guess===row.numeric_status?'预测一致':'再看检查项')&&await button.getAttribute('aria-pressed')==='true',[feedback,guess,row.example])
              check(await edits.locator('.mismatch').count()===row.checks.filter(r=>!r.matched).length,row.example)
              record('edit',row.example,guess,row.numeric_status)
              if(px===22&&row.example==='different_split'&&guess==='matched')await capture(edits,'split')
            }
          }
          await press(edits.locator('header button'))
          check(await edits.locator('select').inputValue()==='wrong_text_number'&&!await edits.locator('.feedback').count(),id)
          record('reset')
          const delta=await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth)
          check(delta<=1,[id,width,px,delta])
          visits.push([width,px,id,delta])
        }
        for(const el of await main.locator('a[href*=".zip"]').all()){
          const url=await el.evaluate(e=>e.href)
          check(url.startsWith(base),url)
          const label=await el.evaluate(e=>e.nextElementSibling?.innerText||'')
          const bytes=cases.packages[url.slice(base.length)].bytes
          const [divisor,unit]=bytes<1000?[1,'B']:bytes<999950?[1e3,'KB']:bytes<999950000?[1e6,'MB']:[1e9,'GB']
          check(label.includes('ZIP '+Math.round(bytes/(divisor/10))/10+' '+unit),[url,label])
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
