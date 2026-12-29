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
          const box=main.locator('.fusion-path')
          const hand=main.locator('.fusion-sums')
          const checkwidth=el=>Array.from(el.querySelectorAll('button,.sum,.route,.result,.kv,.tool,.document,.state')).every(v=>v.scrollWidth<=v.clientWidth+1)
          for(const [k,expected] of Object.entries(cases.variants)){
            const [c,d]=k.split('/').map(Number)
            await press(hand.locator('button').nth([0,1,2,60].indexOf(c)))
            const input=hand.getByRole('checkbox')
            if(await input.isChecked()!==!!d){
              if(touch)await press(input)
              else await input.press('Space')
            }
            const got=await hand.evaluate(el=>Array.from(el.querySelectorAll('.sum'),v=>[v.querySelector('b').textContent,v.querySelector('span').textContent.split(' + '),v.querySelector('strong').textContent]))
            check(JSON.stringify(got)===JSON.stringify(expected)&&await hand.evaluate(checkwidth),[k,got])
            record('sums',k,got)
            if(k===(px===17?'0/1':'60/0'))await capture(hand,'votes'+px)
          }
          for(const [qi,[key,q]] of Object.entries(cases.scores.questions).entries()){
            await press(box.locator('.queries button').nth(qi))
            check(await box.locator('strong').first().textContent()===q.text,key)
            for(const [bi,[name,r]] of Object.entries(q.budgets).entries()){
              await press(box.locator('.budgets button').nth(bi))
              const list=box.locator('.docs button')
              for(const [idx,[doc,text]] of Object.entries(cases.scores.documents).entries()){
                await press(list.nth(idx))
                const place=names=>names.includes(doc)?String(names.indexOf(doc)+1):'—'
                const hit=r.hits.find(x=>x.id===doc)
                const ranks=[place(r.routes.lexical),place(r.routes.dense)]
                const sum=ranks.reduce((a,b)=>a+(b==='—'?0:1/(60+Number(b))),0)
                const expected=[text,...ranks,place(r.pool),place(r.pool),place(r.hits.map(x=>x.id)),place(r.final),
                  hit?hit.score.toFixed(6):'未打分',hit?String(hit.removed):'未配对',
                  doc+' · '+(r.final.includes(doc)?'进入最终列表':hit?'重排后未入选':'两路都未召回'),
                  q.support.includes(doc)?'原文标为支持':'原文未标为支持','最终列表 · '+r.final.join('、')]
                const got=await box.locator('.document,.route b,.result b,.state,.support,.final').allTextContents()
                const fraction=got.splice(7,1)[0]
                const [num,den=1]=fraction.split('/').map(Number)
                check(sum?Math.abs(num/den-sum)<1e-12:fraction==='未计分',[key,name,doc,sum,fraction])
                check(JSON.stringify(got)===JSON.stringify(expected)&&await box.evaluate(checkwidth),[key,name,doc,got.slice(1),expected.slice(1)])
                record(key,name,doc,fraction,got.slice(1))
                if(key===(px===17?'Q01':'Q04')&&name==='main'&&doc==='T01')await capture(box,'path'+px)
              }
            }
          }
          await p.evaluate(()=>{
            window.copied=[]
            Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:async s=>{window.copied.push(s)}}})
          })
          const cmds=["from retrieval import fuse\n\nroutes = {\"lexical\": [\"T01\", \"T02\", \"T03\"], \"dense\": [\"T05\", \"T03\", \"T01\"]}\nfor c in (0, 1, 60):\n    rows = fuse(routes, c)\n    print(c, [row[\"doc_id\"] for row in rows])","python -m venv .venv-rerank\n.\\.venv-rerank\\Scripts\\python.exe -X utf8 -B labs/90-fusion-reranking/prepare_model.py\n.\\.venv-rerank\\Scripts\\python.exe -m pip install -r labs/90-fusion-reranking/requirements-win-cpu.lock.txt\n.\\.venv-rerank\\Scripts\\python.exe -X utf8 -B -m unittest discover -s labs/90-fusion-reranking -p test_retrieval.py -v\n.\\.venv-rerank\\Scripts\\python.exe -X utf8 -B labs/90-fusion-reranking/retrieval.py --out labs/90-fusion-reranking/results/my-first-run","import json\nfrom pathlib import Path\n\nroot = Path(\"labs/90-fusion-reranking/results/reference-v1\")\nresult = json.loads(\n    (root / \"requests/toy-learner-Q01-main.json\").read_text(encoding=\"utf-8\")\n)\nfirst = result[\"final\"][0]\npair = json.loads(\n    (root / \"pairs\" / (first[\"pair_id\"] + \".json\")).read_text(encoding=\"utf-8\")\n)\nassert pair[\"pair_id\"] == first[\"pair_id\"]\nassert pair[\"logit\"] == first[\"logit\"]\nassert pair[\"trace\"][\"query\"] == result[\"request\"][\"query\"]\nassert pair[\"trace\"][\"document\"] == first[\"source\"][\"text\"]\nprint(first[\"doc_id\"], pair[\"logit\"])\nprint(pair[\"trace\"][\"query\"])\nprint(pair[\"trace\"][\"document\"])\nprint(\"token长度\", pair[\"trace\"][\"full_length\"], pair[\"trace\"][\"kept_length\"])\nprint(\"资料删去token\", pair[\"trace\"][\"document_tokens_removed\"])"]
          const blocks=main.locator('div.language-powershell,div.language-python')
          check(await blocks.count()===cmds.length,[id,'commands'])
          for(const [i,expected] of cmds.entries()){
            const block=blocks.nth(i)
            const outer=main.locator('details').filter({has:p.locator('div.language-python')}).first()
            if(i===0){
              if(!await outer.evaluate(el=>el.open))await press(outer.locator('summary'))
              check(await block.isVisible(),'打开第一个示例')
            }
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
