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
          const cmds=["from pathlib import Path\nfrom record_packet_v1 import loads, resource_summary\n\ntable = loads(Path(\"author-resources-v1.json\").read_bytes())\nrows = table[\"segments\"]\nby_kind = {}\nfor row in rows:\n    by_kind[row[\"device_class\"]] = row\n\nprint(len(rows), len(by_kind))\nprint(by_kind[\"GPU-A\"][\"attempt\"])\nshort = dict(table, segments=list(by_kind.values()))\nprint(\"GPU-A\" in resource_summary(short)[\"per_device_class\"])\nfull = resource_summary(table)\nprint(full[\"per_device_class\"][\"GPU-A\"][\"known_device_seconds\"])","rows = rows.copy()\nrows[-2], rows[-1] = rows[-1], rows[-2]","python -X utf8 labs/120-research-records/record_packet_v1.py build --spec labs/120-research-records/record-spec-v1.json --resources labs/120-research-records/author-resources-v1.json --output labs/120-research-records/results/my-packet","python -B -X utf8 labs/120-research-records/vary_release.py --second 170\npython -B -X utf8 labs/120-research-records/exercise_packets.py --output five-packets"]
          const blocks=main.locator('div.language-powershell,div.language-python')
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
          const find=k=>main.locator('.rr-lab[data-record-mode="'+k+'"]')
          const show=k=>main.locator('.record-evidence[data-evidence="'+k+'"]')
          const pick=(box,i,v)=>box.locator('select').nth(i).selectOption(String(v))
          const read=async box=>JSON.parse(await box.locator('details.rr-record pre,details.evidence pre').textContent())
          const resources=find('resources'),integrity=find('integrity')
          for(const box of [resources,integrity]){
            if(!await box.isVisible())await press(box.locator('xpath=ancestor::details[1]').locator('summary').first())
            await press(box.locator('footer button'))
          }
          for(const entry of d.resource_states){
            await pick(resources,0,entry.id)
            const {result:r}=await read(resources)
            check(same(r.summary,entry.summary)&&r.rows.length===6&&r.planned.length===1&&await resources.locator('.rr-bar').count()===6,[entry.id,r.rows.length])
            record('resources',entry.id,r.summary.observed_union.seconds)
          }
          for(const item of d.integrity_cases){
            await pick(integrity,0,item.id)
            for(const expected of item.outcomes){
              await pick(integrity,1,expected.mode)
              const {result:r}=await read(integrity)
              check(same(expected,r.outcome)&&await integrity.locator('.rr-verdict strong').textContent()===(expected.accepted?'文件检查通过':'文件检查拒绝'),r.outcome)
              record('integrity',item.id,expected.mode,r.outcome.accepted)
            }
          }
          const time=show('time'),files=show('files')
          for(const box of [time,files])await press(box.locator('header button'))
          for(const kind of ['last_observation','release_confirmed']){
            await pick(time,0,kind)
            for(let n=150;n<=180;n++){
              await time.locator('input').fill(String(n))
              const {evidence:r}=await read(time)
              const v=s.samples[n-150][kind]
              const label=(kind==='release_confirmed'?'合计':'至少')+' '+v.gpu_a.known_device_seconds+' 设备秒'
              check(r.rows.length===6&&same(r.record,v)&&await time.locator('.highlight strong').textContent()===label,[kind,n,r.record])
              record('time',n,kind,v.gpu_a.known_device_seconds,v.union_seconds,v.observed_allocations_complete)
              if(kind==='last_observation'&&n===170&&px===17)await capture(time,'time')
            }
          }
          for(const {variant,check:truth} of s.variants){
            await pick(files,0,variant)
            const {evidence:r}=await read(files)
            const flags=[truth.internal_consistency,truth.manifest_matches_saved,truth.exact_file_set]
            check(same(truth,r.check)&&same(await files.locator('.checks strong').allTextContents(),flags.map(x=>x?'是':'否')),[variant,flags])
            check(await files.locator('.highlight strong').textContent()===(truth.accepted?'三项均通过':'未满足交付要求'),variant)
            record('packet',variant,...flags)
            if(variant==='substitute_name'&&px===22)await capture(files,'files')
          }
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
