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
          const box=main.locator('.bm25-terms')
          const menu=box.locator('.terms button')
          const a=box.locator('.knob').first().locator('button')
          const b=box.locator('.knob').nth(1).locator('button')
          const fits=el=>Array.from(el.querySelectorAll('.kv,.result,.posting,.breakdown,.bar,button,.tools,.piece')).every(v=>v.clientWidth+1>=v.scrollWidth)
          const postings={'更新':'D1 × 1，D2 × 3，D4 × 1','次数':'D1 × 1，D2 × 1','学习率':'D3 × 1'}
          for (const [k,r] of Object.entries(cases.variants)){
            const [mask,x,y]=k.split('/').map(Number)
            for (let i=0;i<3;i++){
              const btn=menu.nth(i)
              if((await btn.getAttribute('aria-pressed')==='true')!==!!(mask&(1<<i)))await press(btn)
            }
            for(const btn of [a.nth(x),b.nth(y)])if(await btn.getAttribute('aria-pressed')!=='true')await press(btn)
            const got=await box.evaluate(el=>{
              const rows=Array.from(el.querySelectorAll('.row'),row=>{
                const pieces=Array.from(row.querySelectorAll('.piece'),d=>d.textContent)
                return [row.querySelector('b').textContent,row.querySelector('.kv span').textContent,row.querySelector('strong').textContent,...pieces]
              })
              const bars=Array.from(el.querySelectorAll('.row'),row=>Array.from(row.querySelectorAll('.bar i'),v=>v.getBoundingClientRect().width/row.querySelector('.bar').getBoundingClientRect().width))
              return {rows,bars,headers:Array.from(el.querySelectorAll('.posting'),v=>v.textContent),empty:!!el.querySelector('.empty')}
            })
            const expected=r.ranked.map(d=>[d.doc,'B = '+d.normalizer,d.total,...r.q.map(t=>t+' '+d.parts[t])])
            check(got.empty===(!mask)&&JSON.stringify(got.rows)===JSON.stringify(expected),[k,got.rows,expected])
            check(JSON.stringify(got.headers)===JSON.stringify(r.q.map(t=>t+' → '+postings[t])),[k,got.headers])
            check(await box.evaluate(fits),[width,px,k])
            for(const [i,bar] of got.bars.entries())for(const [j,display] of bar.entries()){
              const ratio=Number(r.ranked[i].parts[r.q[j]])/Number(r.ranked[0].total)
              check(Math.abs(display-ratio)<.0005,[k,display,ratio])
            }
            record(k,got.rows)
            if(k===(px===17?'3/1/1':'7/2/0'))await capture(box,'bm'+px)
          }
          const compare=main.locator('.visible-stats')
          for(const [index,when] of ['before','after'].entries()){
            await press(compare.locator('button').nth(index))
            for(const [i,who] of ['learner','teacher'].entries()){
              const key='private-'+when+'-'+who
              const [N,avg,df,matches]=cases.scores[key]
              const got=await compare.locator('.result').nth(i).locator('b,.scored').allInnerTexts()
              const fields=await compare.locator('.result').nth(i).locator('b').allTextContents()
              const ranked=await compare.locator('.result').nth(i).locator('.scored').allTextContents()
              check(JSON.stringify(fields)===JSON.stringify([String(N),avg,String(df),...matches.map(x=>x[1])]),[key,fields,got])
              check(ranked.every((s,j)=>s.trim().startsWith(matches[j][0]))&&await compare.evaluate(fits),[key,ranked])
              record(key,fields)
            }
            if(index===Number(px===22))await capture(compare,'visibility'+px)
          }
          await p.evaluate(()=>{
            window.copied=[]
            Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:async s=>{window.copied.push(s)}}})
          })
          const cmds=["from collections import Counter\n\ntokens = {\n    \"D1\": [\"更新\", \"次数\"],\n    \"D2\": [\"更新\", \"更新\", \"更新\", \"次数\"],\n    \"D3\": [\"学习率\", \"初值\"],\n    \"D4\": [\"更新\", \"说明\", \"说明\", \"说明\"],\n}\n\nterm_counts = {}\npostings = {}\nlengths = {}\nfor doc_id in sorted(tokens):\n    counts = Counter(tokens[doc_id])\n    term_counts[doc_id] = counts\n    lengths[doc_id] = sum(counts.values())\n    for term, count in counts.items():\n        postings.setdefault(term, []).append((doc_id, count))\n\ndf = {term: len(rows) for term, rows in postings.items()}\ncf = {term: sum(count for _, count in rows)\n      for term, rows in postings.items()}\n\nprint(df[\"更新\"], cf[\"更新\"])\nprint(postings[\"次数\"])\nprint(lengths, sum(lengths.values()) / len(lengths))","python -m pip install -r labs/88-lexical-retrieval/requirements.txt\npython -X utf8 -B -m unittest discover -s labs/88-lexical-retrieval -p test_retrieval.py -v\npython -X utf8 -B labs/88-lexical-retrieval/retrieval.py --out labs/88-lexical-retrieval/results/my-first-run","import json\nimport math\nfrom pathlib import Path\n\npath = Path(\"labs/88-lexical-retrieval/results/reference-v1/toy/main/response.json\")\nresponse = json.loads(path.read_text(encoding=\"utf-8\"))\nfor row in response[\"ranked\"]:\n    total = math.fsum(item[\"contribution\"] for item in row[\"contributions\"])\n    assert total == row[\"score\"]\n    print(row[\"doc_id\"], f'{row[\"score\"]:.6f}')"]
          const blocks=main.locator('div.language-powershell,div.language-python')
          check(await blocks.count()===cmds.length,[id,'commands'])
          for(const [i,expected] of cmds.entries()){
            const block=blocks.nth(i)
            await block.hover()
            await press(block.locator('button.copy'))
            await p.waitForFunction(n=>window.copied.length===n,i+1)
            const value=await p.evaluate(n=>window.copied[n],i)
            check(value.trimEnd()===expected,[i,value.slice(0,120),expected.slice(0,120)])
            record('command',i,value.trimEnd())
          }

          const delta=await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth)
          check(delta<=1,[id,width,px,delta])
          visits.push([width,px,id,delta])
        }
        for(const el of await main.locator('a[href*=".zip"]').all()){
          const url=await el.evaluate(e=>e.href)
          check(url.startsWith(base),url)
          const label=await el.evaluate(e=>e.nextElementSibling?.innerText||'')
          check(label.includes('ZIP 6.2 MB'),[url,label])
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
