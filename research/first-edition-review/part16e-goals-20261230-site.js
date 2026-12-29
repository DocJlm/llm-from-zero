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
          const cmds=["{\n  \"observed_region\": \"P1-A2-DETAIL\",\n  \"transcription\": \"28\",\n  \"assigned_field\": {\"page\": \"P1\", \"row\": \"A2\", \"column\": \"DETAIL\"}\n}","python run.py --suite geometry --output results/my-geometry\npython run.py --output results/my-source-check --verify-upstream\npython check_document_mapping.py --output results/my-document-mapping\npython prepare_model_inputs.py --output results/my-model-inputs\npython check_tiny_model.py --prepared results/my-model-inputs --output results/my-tiny"]
          const blocks=main.locator('div.language-json,div.language-powershell')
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

          const {answers,index,modes,images}=cases.scores
          const same=(a,b)=>check(JSON.stringify(a)===JSON.stringify(b),[a,b])
          const panel=name=>main.locator('.resolution-lab[data-mode='+name+']')
          const decode=async box=>box.locator('img').evaluateAll(async xs=>Promise.all(xs.map(async el=>{
            await el.decode()
            return [el.src,el.naturalWidth,el.naturalHeight]
          })))
          const photo=key=>[base+images[key].url.slice(1),images[key].width,images[key].height]
          const copy=async(box,sid)=>{
            same(await box.getAttribute('data-case'),sid)
            await press(box.locator('.copy-row button'))
            const data=JSON.parse(await p.evaluate(()=>window.copied.at(-1)))
            if(cases.variants[sid]){
              same(data.id,sid)
              same(data.result,cases.variants[sid].result)
            }
            return data
          }
          const detail=panel('detail')
          const pick=detail.locator('select')
          for(const card of ['card-a','card-b']){
            await pick.first().selectOption(card)
            for(const route of ['original','fixed-budget','dynamic-budget','local-tile']){
              await pick.nth(1).selectOption(route)
              const name=card+'-'+route
              same(await decode(detail),[photo(route==='original'?card:name),photo(name+'-detail')])
              for(const zoom of [1,6,12]){
                await pick.last().selectOption(String(zoom))
                const value=await detail.locator('[data-value=crop-size]').textContent()
                check(value.endsWith('只放大显示'+zoom+'倍'),value)
                record('detail',card,route,zoom,value)
              }
            }
          }
          for(const mode of ['geometry','positions','images','labels']){
            const box=panel(mode)
            const select=box.locator('select').first()
            same(await select.locator('option').evaluateAll(xs=>xs.map(x=>x.value)),modes[mode])
            for(const sid of modes[mode]){
              await select.selectOption(sid)
              const value=await copy(box,sid)
              record('copy',mode,sid)
              const a=value.result
              const read=field=>box.locator('[data-value='+field+']').textContent()
              if(a.status==='rejected'){
                same(await read(mode==='images'?'image-rejection':'geometry-rejection'),a.code)
                continue
              }
              if(mode==='geometry'){
                same(await read('visual-count'),String(a.visual_tokens))
                if(a.views){
                  for(let i=0;i<a.views;i++){
                    await press(box.locator('.button-row button').nth(i))
                    const info=await read('tile-box')
                    same(info,a.thumbnail_index===i?'全局缩略图：直接从原图缩放，没有局部画布偏移。':'画布中的半开裁剪框 ['+a.local_boxes[i].join(', ')+']')
                    record('tile',sid,i,info)
                  }
                }
              }
              if(mode==='positions'){
                for(let i=0;i<a.positions[0].length;i++){
                  await press(box.locator('.button-row button').nth(i))
                  const xyz=a.positions.map(r=>r[i])
                  const info=await box.locator('.detail p').last().textContent()
                  check(info.startsWith('三轴 ['+xyz.join(', ')+']'),[sid,i,info])
                  record('axis',sid,i,info)
                }
              }
              if(mode==='images'){
                const source=a.image_order||a.image_ids||value.input.images||[]
                same(await decode(box),source.filter(k=>images[k]).map(photo))
                check((await read('input-count')).startsWith(a.input_tokens+'个输入token · '+a.visual_tokens+'个视觉位置'),sid)
              }
              if(mode==='labels'){
                for(const policy of ['last_assistant','all_assistants']){
                  await box.locator('select').last().selectOption(policy)
                  const labels=value.labels[policy]
                  const ids=labels.flatMap((x,i)=>x===-100?[]:[i])
                  same(await read('supervised-count'),labels.length+'个输入位置 · '+ids.length+'个有效目标')
                  const seen=new Set()
                  for(let j=0;j<ids.length;j++){
                    await press(box.locator('.button-row button').nth(1))
                    const i=Number(await box.locator('input[type=range]').inputValue())
                    check(ids.includes(i)&&!seen.has(i),[sid,i,ids])
                    seen.add(i)
                    const pred=await read('label-prediction')
                    same(pred,'logit位置'+(i-1)+'预测目标位置'+i+'，目标ID='+labels[i])
                    record('target',sid,policy,i,pred)
                  }
                }
              }
            }
          }
          const map=panel('mapping')
          for(const mode of ['mapping','association']){
            await press(map.locator('.button-row button').nth(Number(mode==='association')))
            for(const sid of modes[mode]){
              await map.locator('select').selectOption(sid)
              const entry=await copy(map,sid)
              const a=entry.result
              const pageId=entry.input.page_id||a.actual_region.page_id
              same(await map.locator('svg image').evaluate(el=>new URL(el.href.baseVal,document.baseURI).href),photo(pageId)[0])
              const value=await map.locator('[data-value]').textContent()
              if(a.status==='rejected')same(value,a.code)
              else if(mode==='mapping')same(value,'原图连续框 ['+a.source_box_fraction.join(', ')+']')
              else check(value.includes(a.association_correct?'字段归属正确':'字段归属错误'),value)
              record('document',sid,value)
              if(sid==='C02')await capture(map,'field'+px)
            }
          }
          const amb=panel('ambiguity')
          for(const parent of ['card-a-detail-43','card-a-detail-81']){
            await amb.locator('select').first().selectOption(parent)
            for(const id of ['U01','U02']){
              await amb.locator('select').last().selectOption(id)
              same(await decode(amb),[photo(parent),photo('card-a-left-crop')])
              const answer=await amb.locator('[data-value=answerability]').textContent()
              same(answer,'参考答案：'+(id==='U01'?'无法确定':'18 ML'))
              record('ambiguity',parent,id,answer)
            }
          }
          const box=main.locator('.budget-observations')
          for(const row of answers.rows){
            await box.locator('select').first().selectOption(row.id)
            for(const [i,result] of row.outputs.entries()){
              await box.locator('select').last().selectOption(String(i))
              const b=result.budget
              const measured=answers.rows.map(x=>x.outputs[i]).filter(x=>x.finish)
              const counts=await box.locator('.counts').textContent()
              same(counts,'已准备 16 份输入，已有 '+measured.length+' 份回答，待测 '+(16-measured.length)+' 份。')
              same(await box.locator('.outcome').textContent(),measured.length?'在已有回答中，逐字相符 0 / 2，达到长度上限 0 份。':'还没有回答，无法计算本档的逐字相符率。')
              const shown=await box.locator('.current').textContent()
              check(shown.includes(row.id+' · '+result.visual+' 个视觉位置，输入共 '+result.input+' 个位置。')&&shown.endsWith(result.finish?'已有回答，见下表。':'仅有输入，尚未生成回答。'),shown)
              const cells=await box.locator('tr[aria-current=true] td').allTextContents()
              same(cells.slice(0,3),[b,result.visual,result.input].map(String))
              if(touch)check(await box.locator('table').evaluate(el=>{
                const box=el.getBoundingClientRect()
                return el.scrollWidth<=el.clientWidth+1&&[...el.querySelectorAll('td')].every(td=>{
                  const r=td.getBoundingClientRect()
                  return td.scrollWidth<=td.clientWidth+1&&r.left>=box.left-1&&r.right<=box.right+1&&getComputedStyle(td,'::before').content.includes(td.dataset.label)
                })
              }),['budget table',row.id,b])
              if(result.finish)same(cells.slice(3),[result.answer,'不符'])
              else check(cells.length===3||cells[3]==='待测',cells)
              same(await decode(box),row.images.map(k=>{
                const key=b+'/'+k+'.png'
                return [base+'labs/vision-budget-previews/'+key,index[key].width,index[key].height]
              }))
              record('budget',row.id,b,measured.length,cells)
              if(row.id==='T01'&&i===(px===17?0:1))await capture(box,'budget'+px)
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
          check(label.includes('ZIP 8.4 MB'),[url,label])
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
