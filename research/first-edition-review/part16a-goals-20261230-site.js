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
          const box=main.locator('.sampling-columns')
          const fit=el=>el.scrollWidth<=el.clientWidth+1
          for(const [key,expected] of Object.entries(cases.variants)){
            const [sid,x]=key.split('/')
            if(x==='0')await press(box.locator('.tools button').nth(['G08','G09','G12'].indexOf(sid)))
            await press(box.locator('.strip button').nth(Number(x)))
            const a=await box.locator('.fraction').textContent()
            const b=await box.locator('.actual').textContent()
            const v=await box.locator('.strip button[aria-pressed=true] b').textContent()
            check(a===expected.ratio+' → 列 '+expected.ideal&&b===expected.point+' → 列 '+expected.chosen&&Number(v)===expected.original+1&&await box.evaluate(fit),[key,a,b,v])
            record('column',key,a,b,v)
            if(key===(px===17?'G12/0':'G09/3'))await capture(box,'column'+px)
          }
          const image=main.locator('.image-input')
          const route=image.locator('select')
          check(await route.locator('option').count()===14,id)
          for(const item of cases.scores.examples){
            await route.selectOption(item.id)
            for(const [i,s] of item.stages.entries()){
              const select=image.locator('.stage-list button').nth(i)
              await press(select)
              const labels=await image.locator('.pixel').evaluateAll(items=>items.map(btn=>btn.getAttribute('aria-label')))
              const expected=s.samples.flatMap((row,y)=>row.map((v,x)=>'像素 x='+x+' y='+y+'，值 '+[v].flat().join(', ')))
              check(JSON.stringify(labels)===JSON.stringify(expected)&&await select.getAttribute('aria-current')==='step',[item.id,i,labels.slice(0,2)])
              const x=s.size[0]-1,y=s.size[1]-1
              const last=image.locator('.pixel').last()
              await press(last)
              const pos=await image.locator('.coordinate').textContent()
              const value=await image.locator('.channel-values').textContent()
              check(pos==='('+x+', '+y+')'&&value==='['+[s.samples[y][x]].flat().join(', ')+']'&&await image.evaluate(fit),[item.id,i,pos,value])
              let tensor=null
              if(i===4){
                tensor=item.tensor.values.map(c=>Number(c[y][x].toFixed(6)))
                check(await image.locator('.tensor-values').textContent()==='['+tensor.join(', ')+']',[item.id,tensor])
              }
              record('stage',item.id,i,x,y,value,tensor)
              if(i===4&&item.id===(px===17?'O06':'G09'))await capture(image,'stage'+px)
            }
          }
          const axis=main.locator('.axis-lab')
          const alpha=axis.locator('input')
          for(const [key,groups] of Object.entries(cases.scores.axis)){
            const [mode,on]=key.split('/')
            if(await alpha.isChecked()!==!!Number(on)){
              if(touch)await press(alpha)
              else await alpha.press('Space')
            }
            await press(axis.locator('.choices button').nth(['one','raw','batch'].indexOf(mode)))
            for(const [j,values] of groups.entries()){
              await press(axis.locator('.pixels button').nth(j))
              const got=(await axis.locator('.numbers b').allTextContents()).map(Number)
              const src=await axis.locator('.verdict b').textContent()
              const from=mode==='raw'?j+1:Math.floor(j/4)*4+4-j%4
              check(src==='#'+from&&JSON.stringify(values)===JSON.stringify(got)&&await axis.evaluate(fit),[key,j,src,got])
              record('flip',key,j,src,got)
            }
          }
          await p.evaluate(()=>{
            window.copied=[]
            Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:async s=>{window.copied.push(s)}}})
          })
          const cmds=["from pathlib import Path\nfrom PIL import Image\n\npath = Path(\"labs/97-image-inputs/fixtures/grid.png\")\nwith Image.open(path) as image:\n    print(image.format, image.mode, image.size)\n    image.load()\n    print(image.getpixel((0, 0)))","import numpy as np\n\nhwc = np.asarray(rgb_image)             # [H, W, 3]，uint8\nvalues = hwc.astype(np.float32) / np.float32(255)\nchw_view = np.transpose(values, (2, 0, 1))\nchw = np.ascontiguousarray(chw_view, dtype=\"<f4\")","row = [[10, 5, 245], [20, 10, 235], [30, 15, 225], [40, 20, 215]]\nprint(row[::-1][0])     # 先把四个像素倒过来，再取第一个\nprint(row[0][::-1])     # 先取第一个像素，再把其中的三个数倒过来","py -3.13 -m venv .venv-image-input-reader\n& '.\\.venv-image-input-reader\\Scripts\\python.exe' -m pip install --require-hashes --only-binary=:all: -r labs/97-image-inputs/requirements-win-cpu.lock.txt\n& '.\\.venv-image-input-reader\\Scripts\\python.exe' -X utf8 -B labs/97-image-inputs/run.py --output labs/97-image-inputs/results/reader-v1 --expectation-revision v2"]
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

          const delta=await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth)
          check(delta<=1,[id,width,px,delta])
          visits.push([width,px,id,delta])
        }
        for(const el of await main.locator('a[href*=".zip"]').all()){
          const url=await el.evaluate(e=>e.href)
          check(url.startsWith(base),url)
          const label=await el.evaluate(e=>e.nextElementSibling?.innerText||'')
          check(label.includes('ZIP 3.8 MB'),[url,label])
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
