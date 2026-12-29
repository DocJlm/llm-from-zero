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
          const cmds=["public = {\n    \"question\": registered_row[\"question\"],\n    \"image_order\": registered_row[\"image_order\"],\n}\nmodel_input = project_request(public, assets, image_directory)\n# model_input仅包含text和按出现顺序排列的images。"]
          const blocks=main.locator('div.language-python')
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

          const d=cases.variants
          const panel=name=>main.locator('.evidence-lab[data-mode='+name+']')
          const same=(a,b)=>check(JSON.stringify(a)===JSON.stringify(b),[a,b])
          const value=(box,item)=>box.locator('[data-value="'+item+'"]').textContent()
          const copy=async box=>{
            await press(box.locator('.copy-row button'))
            return JSON.parse(await p.evaluate(()=>window.copied.at(-1)))
          }
          const answer=v=>({yes:'yes · 肯定',no:'no · 否定',unknown:'unknown · 无法确定'})[v]??String(v)
          const reveal=async box=>{
            const button=box.locator('button.primary')
            if(await button.getAttribute('aria-expanded')==='false')await press(button)
            same(await button.getAttribute('aria-expanded'),'true')
          }
          const pictures=async(box,keys)=>{
            const urls=await box.locator('img').evaluateAll(list=>Promise.all(list.map(async el=>{
              el.loading='eager'
              await el.decode()
              return [el.src,el.naturalWidth,el.naturalHeight]
            })))
            same(urls,keys.map(k=>[base+d.images[k].url.slice(1),640,480]))
          }
          const contrast=panel('contrast'),pick=contrast.locator('select')
          const relations={invariant:'答案应保持',answer_change:'答案应变化',insufficient_evidence:'这道题应变为未知'}
          for(const f of d.families){
            await pick.first().selectOption(f.id)
            for(const q of f.questions){
              await pick.nth(2).selectOption(q.id)
              for(const kind of f.conditions.slice(1)){
                await pick.nth(1).selectOption(kind)
                const group=f.id+'-'+q.id+'-'
                const a=d.records[group+'base'],b=d.records[group+kind]
                const relation=d.edges.find(r=>r.changed===b.id).expected_relation
                await reveal(contrast)
                await pictures(contrast,[...a.image_order,...b.image_order])
                same(await contrast.locator('.answer').allTextContents(),[answer(a.gold),answer(b.gold)])
                const text=await value(contrast,'relation')
                check(text.startsWith(relations[relation]),[b.id,text])
                record('contrast',b.id,a.gold,b.gold,relation)
              }
            }
          }
          const witness=panel('witness')
          for(const w of d.witnesses){
            await witness.locator('select').selectOption(w.family)
            await reveal(witness)
            await pictures(witness,[w.masked[0],...w.originals])
            const got=await copy(witness)
            same(got,w)
            record('witness',w.family,got.answers)
          }
          const caption=panel('caption')
          for(const v of d.caption){
            await caption.locator('select').selectOption(v.id)
            const a=await copy(caption)
            same(a.rows,v.rows)
            const ratio=(x,n)=>n?x+' / '+n+' · '+(x/n*100).toFixed(1)+'%':'未定义（'+x+'/'+n+'）'
            const i=await value(caption,'caption-i'),s=await value(caption,'caption-s')
            same(i,ratio(v.rows.flatMap(r=>r.unsupported).length,v.rows.flatMap(r=>r.mentions).length))
            same(s,ratio(v.rows.filter(r=>r.unsupported.length).length,v.rows.length))
            record('caption',v.id,i,s)
          }
          const parser=panel('answers')
          const selects=parser.locator('select')
          for(const item of d.legacy_parser){
            await selects.first().selectOption(item.id)
            const legacy=await value(parser,'legacy-result')
            same(legacy,item.actual)
            record('legacy',item.id,legacy)
          }
          for(const item of d.finite_parser_cases){
            await selects.nth(1).selectOption(item.kind)
            await parser.locator('textarea').fill(item.raw)
            const shown=await value(parser,'finite-result')
            same(shown,item.expected===null?'invalid · 格式不接受':answer(item.expected))
            record('finite',item.id,shown)
          }
          const slider=parser.locator('input[type=range]')
          for(const pred of ['yes','no','unknown']){
            await selects.last().selectOption(pred)
            await slider.press('Home')
            for(let n=0;n<=8;n++){
              if(n)await slider.press('ArrowRight')
              const num=pred==='yes'?n:pred==='no'?8-n:0
              const [x,y]=await Promise.all(['success','coverage'].map(k=>value(parser,'binary-'+k)))
              check(x.startsWith(num+' / 8')&&y.startsWith((pred==='unknown'?0:8)+' / 8'),[pred,n,x,y])
              record('binary',pred,n,x,y)
            }
          }
          const judge=panel('judge')
          for(const j of d.judges){
            await judge.locator('select').selectOption(j.id)
            await reveal(judge)
            const results=await judge.locator('[data-value^=judge-]').allTextContents()
            same(results,[j.short,j.reason,j.region].map(v=>v?'是':'否'))
            same(await judge.locator('rect.citation-box').count(),j.boxes.length)
            record('judge',j.id,results)
          }
          const proc=panel('processor')
          const views=proc.locator('.button-row button')
          await press(views.first())
          for(const key of ['bytes','pixel','swap']){
            await proc.locator('select').selectOption(key)
            const a=await copy(proc)
            same(a.data,d.processor.checks[a.data.id])
            record('identity',key,a.data.id,await value(proc,'identity-note'))
          }
          await press(views.nth(1))
          const batch=await copy(proc)
          same(batch,d.processor.batch)
          same(await proc.locator('.batch-row').count(),4)
          record('batch',batch.width,batch.rows.map(r=>r.padding))
          await press(views.nth(2))
          for(const key of ['low','medium','high']){
            await proc.locator('select').first().selectOption(key)
            for(const sid of d.processor.matrix.extra_ids){
              await proc.locator('select').last().selectOption(sid)
              const size=key==='low'?d.processor.selected[sid].rows[0].input_tokens:d.processor.checks.I02.encodings.find(r=>r.id===sid&&r.budget===key).input_tokens
              const dims=await Promise.all(['visual-tokens','budget-tokens'].map(v=>value(proc,v)))
              same(dims,[String(d.processor.budgets[key].visual_tokens),String(size)])
              record('geometry',sid,key,dims)
            }
          }
          const agg=panel('aggregate')
          for(const s of d.scores){
            await agg.locator('select').first().selectOption(s.id)
            const ratios=await agg.locator('[data-value^=aggregate-]').allTextContents()
            const expected=['rows','groups','edges'].map(k=>s.summary[k])
            same(ratios,expected.map(r=>r.numerator+' / '+r.denominator+' · '+(r.value*100).toFixed(1)+'%'))
            for(const group of s.groups){
              await agg.locator('select').last().selectOption(group.id)
              const title=await value(agg,'group-result')
              check(title.startsWith(group.id+'：'+(group.success?'全部注册条件通过':'未全部通过')),[s.id,group.id,title])
              record('group',s.id,group.id,group.success)
            }
          }
          const box=main.locator('.limit-comparison')
          const buttons=box.locator('.paths button')
          same(await buttons.locator('strong').allTextContents(),['43 条','14 条','33 条'])
          const details=box.locator('details')
          if(!(await details.evaluate(el=>el.open)))await press(details.locator('summary'))
          for(const [i,count] of [43,14,33].entries()){
            await press(buttons.nth(i))
            const id=await box.locator('select').last().inputValue()
            const seq=d.token_ids[id]
            same(i,seq[16].at(-1)===49279?0:seq[64].at(-1)===49279?1:2)
            same(await buttons.nth(i).getAttribute('aria-pressed'),'true')
            record('jump',i,id,count)
            if(i===1)await capture(box,'limits'+px)
          }
          const symbol=x=>x===49279?'49279（结束）':String(x)
          for(const r of cases.scores.rows){
            if((await box.locator('select').first().inputValue())!==r.group)await box.locator('select').first().selectOption(r.group)
            await box.locator('select').last().selectOption(r.id)
            await pictures(box,r.images)
            const shown=await box.evaluate(el=>{
              const list=s=>[...el.querySelectorAll(s)].map(e=>e.textContent)
              return {raw:list('.raw'),question:list('.question')[0],states:list('.state'),gold:list('.gold')[0],
                common:list('.common span'),extra:list('.extra span'),choices:list('.choice-results strong'),summary:list('.summary')[0]}
            })
            const seq=d.token_ids[r.id]
            same(shown.question,r.question)
            same(shown.gold,String(r.gold))
            same(shown.raw,[16,64].map(k=>r.outputs[k].raw||'（空文本）'))
            same(shown.states,[16,64].map(k=>r.outputs[k].state==='length'?'达到上限，保留截断结果':'已结束，整段格式不合规'))
            same(shown.common,seq[16].map(symbol))
            same(shown.extra,seq[64].slice(seq[16].length).map(symbol))
            same(shown.choices,r.choices?[r.choices.original.choice,r.choices.gray.choice]:[])
            same(shown.summary,'开头 '+shown.common.length+' 个 ID 相同。放宽上限后，多生成 '+shown.extra.length+' 个 token。')
            const over=await box.evaluate(el=>[el,...el.querySelectorAll('.run,.raw,.tokens')].some(e=>e.scrollWidth-e.clientWidth>1))
            check(!over,['overflow',r.id,width,px])
            record('limits',r.id,shown.common.length,shown.extra.length,shown.choices)
          }
          const delta=await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth)
          check(delta<=1,[id,width,px,delta])
          visits.push([width,px,id,delta])
        }
        for(const el of await main.locator('a[href*=".zip"]').all()){
          const url=await el.evaluate(e=>e.href)
          check(url.startsWith(base),url)
          const label=await el.evaluate(e=>e.nextElementSibling?.innerText||'')
          check(label.includes('ZIP 19.9 MB'),[url,label])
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
