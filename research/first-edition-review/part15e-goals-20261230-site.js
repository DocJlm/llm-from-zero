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
          const box=main.locator('.span-trail')
          const small=main.locator('.byte-trail')
          const controls=small.locator('select')
          const range=(l,r)=>'['+l+', '+r+')'
          for(const [k,[left,right,raw,hex]] of Object.entries(cases.scores)){
            const [a,b]=k.split('/')
            await controls.first().selectOption(a)
            await controls.nth(1).selectOption(b)
            const got=await small.locator('b,samp').allTextContents()
            const expected=[range(a,b),range(left,right),JSON.stringify(raw),hex]
            check(JSON.stringify(got)===JSON.stringify(expected),[k,got,expected])
            record('sample',k,got)
            if(k===(px===17?'5/6':'2/5'))await capture(small,'sample'+px)
          }
          const stages=box.locator('.stages button')
          const select=box.locator('select')
          await press(box.locator('summary'))
          for(const [k,r] of Object.entries(cases.variants)){
            const [i,j]=k.split('/').map(Number)
            if(j===0)await press(stages.nth(i))
            await select.selectOption(String(j))
            const parts=box.locator('.parts button')
            check(await parts.count()===r.positions.length,k)
            for (const [index,[a,b,start,end,sha]] of r.positions.entries()){
              if(index!==0)await press(parts.nth(index))
              const got=await box.evaluate(async el=>{
                const sum=async s=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(s))),n=>n.toString(16).padStart(2,'0')).join('')
                const pre=el.querySelectorAll('pre')
                const data=pre[0].textContent.replaceAll('␍','\r').replaceAll('␊','\n')
                const search=pre[1].textContent
                const values=Array.from(el.querySelectorAll('.file,.kv b,.formula'),n=>n.textContent)
                const ok=Array.from(el.querySelectorAll('pre,button,.kv,.file,.result,.tools')).every(n=>n.clientWidth+1>=n.scrollWidth)
                return [values,await sum(data),await sum(search),ok,el.querySelector('details').open]
              })
              const access=r.allow.map(x=>x==='teacher'?'教师':'学习者').join('、')||'无'
              const expected=[r.file,range(a,b),range(start,end),String(b-a),String(end-start),access,'检索文本共 '+r.size+' 个码点']
              check(JSON.stringify(got[0])===JSON.stringify(expected)&&got[1]===sha&&got[2]===r.search&&got[3]&&got[4],[k,index,got,expected])
              record(k,index,got[0])
              if(index===0&&k===(px===17?'0/10':'1/4'))await capture(box,'source'+px)
            }
          }
          await press(box.locator('summary'))
          await p.evaluate(()=>{
            window.copied=[]
            Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:async s=>{window.copied.push(s)}}})
          })
          const cmds=["import hashlib\nimport json\nfrom pathlib import Path\n\nbase = Path(\"labs/87-traceable-index/results/reference-v1\")\nsnapshot = json.loads((base / \"stages/S0/index.json\").read_text(encoding=\"utf-8\"))\nchunk = next(\n    row for row in snapshot[\"chunks\"]\n    if row[\"body\"][\"source\"][\"doc_id\"] == \"C01\"\n)\nraw = (base / \"inputs/sources/C01-card-v1.md\").read_bytes()\nnormalized = raw.decode(\"utf-8\").replace(\"\\r\\n\", \"\\n\").replace(\"\\r\", \"\\n\")\n\nfor location in [chunk[\"body\"], *(item[\"span\"] for item in chunk[\"context\"])]:\n    assert hashlib.sha256(raw).hexdigest() == location[\"raw_sha256\"]\n    assert hashlib.sha256(normalized.encode(\"utf-8\")).hexdigest() == location[\"normalized_sha256\"]\n    a, b = location[\"start_codepoint\"], location[\"end_codepoint\"]\n    left, right = location[\"start_byte\"], location[\"end_byte\"]\n    assert normalized[a:b] == location[\"text\"]\n    raw_piece = raw[left:right].decode(\"utf-8\")\n    assert raw_piece.replace(\"\\r\\n\", \"\\n\").replace(\"\\r\", \"\\n\") == location[\"text\"]\n\nsearch_text = \"\\n\".join([\n    *(item[\"span\"][\"text\"] for item in chunk[\"context\"]),\n    chunk[\"body\"][\"text\"],\n])\nassert search_text == chunk[\"search_text\"]\nassert hashlib.sha256(search_text.encode(\"utf-8\")).hexdigest() == chunk[\"payload_sha256\"]\nprint(chunk[\"body\"][\"source\"][\"source_revision\"], chunk[\"body\"][\"start_byte\"], chunk[\"body\"][\"end_byte\"])","python -m pip install -r labs/87-traceable-index/requirements.txt\npython -X utf8 -B -m unittest discover -s labs/87-traceable-index -p test_index.py -v\npython -X utf8 -B labs/87-traceable-index/index.py --out labs/87-traceable-index/results/my-first-run"]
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
