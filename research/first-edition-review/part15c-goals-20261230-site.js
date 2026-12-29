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
          const box=main.locator('.suffix-mask')
          const field=main.locator('.field-evidence')
          const response=main.locator('.format-record')
          const fits=el=>Array.from(el.querySelectorAll('button,select,.entry,.issue,.raw,pre,samp,dd,.values')).every(v=>v.scrollWidth<=v.clientWidth+1)
          for(const [k,r] of Object.entries(cases.variants)){
            const [prefix,top]=k.split('-')
            const btn=box.locator('button').nth(['','un','k'].indexOf(prefix))
            await press(btn)
            const input=box.getByRole('checkbox')
            if(await input.isChecked()!==!!Number(top)){
              if(touch)await press(input)
              else await input.press('Space')
            }
            const actual=await box.locator('.entry samp,.entry .quiet,.entry .prob,.result strong').allTextContents()
            const expected=r.rows.flatMap(v=>[v.text,(v.legal?'符合格式':'格式不符')+(v.kept?'':'，已被预筛掉'),
              '原概率 '+v.weight/10+' → '+(v.probability===null?'无法归一化':v.probability)])
            expected.push('剩余质量 Z = '+r.mass)
            check(JSON.stringify(actual)===JSON.stringify(expected),[k,actual,expected])
            check(await box.evaluate(fits),[width,px,k])
            record('prefix',k,actual)
            if(k===(px===17?'un-0':'k-0'))await capture(box,'mask'+px)
          }
          for(const [i,d] of cases.scores.decimals.entries()){
            await press(field.locator('button').nth(i))
            const got=await field.locator('samp,strong,p').allInnerTexts()
            const expected=[d.token,d.usual,d.passed?'等于 4':'不等于 4',d.exact,d.equal?'等于 4':'不等于 4',
              'Lab85 · '+(d.passed?'自动检查通过，等待人工复核。':'梯度与卡片不符，内容被拒绝。')]
            check(JSON.stringify(got)===JSON.stringify(expected),[i,got,expected])
            check(await field.evaluate(fits),[width,px,i])
            record('decimal',i,got)
            if(i===(px===17?3:5))await capture(field,'digits'+px)
          }
          check(await response.locator('p').first().innerText()==='收到的回答原文','raw label')
          const select=response.locator('select')
          const status={passed:'通过',failed:'未通过',not_checked:'未检查'}
          for (const [k,r] of Object.entries(cases.scores.responses)){
            await select.selectOption(k)
            const got=await response.locator('pre,p code,dd,.diagnosis strong,.values,.location').allTextContents()
            const expected=[r.text,r.finish_reason,...['json_syntax','schema','business','human_review'].map(s=>status[r.checks[s]]),
              r.state==='incomplete'?'未完整交付':'内容未通过',...r.failures.map(e=>e.location.kind==='instance'?
              '回答写的是 '+e.observed+'，应为 '+e.expected:'第 '+e.location.line+' 行，第 '+e.location.column+' 列')]
            check(JSON.stringify(got)===JSON.stringify(expected),[k,got.slice(1),expected.slice(1)])
            const fields=await response.locator('.issue code').allTextContents()
            check(fields.join(',')===r.failures.flatMap(e=>e.location.instance_path||[]).join(','),[k,fields])
            check(await response.evaluate(fits),[width,px,k])
            record('response',k,got,fields)
            if(k===(px===17?'schema':'schema-short'))await capture(response,'response'+px)
          }
          await p.evaluate(()=>{
            window.copied=[]
            Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:async s=>{window.copied.push(s)}}})
          })
          const cmds=["python -m venv .venv\n.\\.venv\\Scripts\\python.exe -m pip install -r labs/85-structured-output/requirements.txt\n.\\.venv\\Scripts\\python.exe -B -m unittest discover -s labs/85-structured-output -p test_validate.py -v\n.\\.venv\\Scripts\\python.exe -B labs/85-structured-output/validate.py --out labs/85-structured-output/results/my-first-run","import json\nfrom decimal import Decimal\nfrom pathlib import Path\n\nfolder = Path(\"labs/85-structured-output/results/reference-v1/raw\")\nsource = (folder / \"F01.txt\").read_text(encoding=\"utf-8\")\nfield = '\"gradient\":4,'\nassert source.count(field) == 1\n\nfor token in (\"4\", \"4.0\", \"4e0\", \"4.0000000000000001\",\n              \"4.000000000000001\", \"3.9999999999999999\"):\n    raw = source.replace(field, '\"gradient\":' + token + ',')\n    usual = json.loads(raw)[\"gradient\"]\n    exact = json.loads(raw, parse_float=Decimal)[\"gradient\"]\n    print(token, repr(usual), usual == 4, exact == 4)",".\\.venv\\Scripts\\python.exe -B -X utf8 research/first-edition-review/part15-structured-check.py"]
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
