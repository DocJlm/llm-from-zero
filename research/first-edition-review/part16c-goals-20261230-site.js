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
          const cmds=["import numpy as np\n\nimage_ids = [\"i0\", \"i1\", \"i2\"]\ntext_ids = [\"t2\", \"t0\", \"t1\"]\npaired_text = {\"i0\": \"t0\", \"i1\": \"t1\", \"i2\": \"t2\"}\nU = np.array([[1., 0.], [0., 1.], [-1., 0.]])\nV = np.array([[-1., 0.], [1., 0.], [0.6, 0.8]])\nS = 2 * U @ V.T\npositive = np.array([[paired_text[i] == t for t in text_ids] for i in image_ids])\nassert np.all(positive.sum(axis=0) == 1)\nassert np.all(positive.sum(axis=1) == 1)\n\ndef lse(axis):\n    maximum = S.max(axis=axis, keepdims=True)\n    return maximum + np.log(np.exp(S-maximum).sum(axis=axis, keepdims=True))\n\nrow_losses = (lse(axis=1)-S)[positive]\ncolumn_losses = (lse(axis=0)-S)[positive]\nloss = (row_losses.mean()+column_losses.mean())/2\nprint(float(loss))","python -m pip install -r requirements.txt\npython run.py --output results/my-run\npython run.py --output results/my-c03 --case C03"]
          const blocks=main.locator('div.language-python,div.language-shell')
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

          const same=(a,b)=>check(JSON.stringify(a)===JSON.stringify(b),[a,b])
          const inspect=async box=>box.locator('img').evaluateAll(async imgs=>Promise.all(imgs.map(async img=>{
            img.loading='eager'
            await img.decode()
            return [img.src.split('/labs/').pop(),img.naturalWidth,img.naturalHeight]
          })))
          const originals=await inspect(main.locator('.alignment-materials'))
          same(originals,cases.scores.images.filter(i=>i.view==='center').map(i=>['99-image-text-alignment/'+i.id+'.png',i.width,i.height]))
          record('materials',originals)
          const modes={"scores":["C01","C02","S01"],"relations":["R01","R02","C07","M01","M02","M07"],"blocks":["C02","C03","S02","S05"]}
          for(const [mode,sids] of Object.entries(modes)){
            const box=main.locator('.alignment.'+mode)
            const pick=box.locator('#alignment-'+mode+'-case')
            same(await pick.locator('option').evaluateAll(opt=>opt.map(o=>o.value)),sids)
            for(const sid of sids){
              await pick.selectOption(sid)
              const example=cases.variants[sid],a=example.full
              const metric=box.locator('#alignment-'+mode+'-metric')
              const keys=['cosine','logits','row_probability','column_probability','sigmoid_probability']
              if(a.gradient)keys.push('gradient')
              same(await metric.locator('option').evaluateAll(opt=>opt.map(o=>o.value)),keys)
              for(const k of keys){
                await metric.selectOption(k)
                const nums=await box.locator('.cell-value').allTextContents()
                const expected=(k==='gradient'?a.gradient.logits:a[k]).flat()
                same(nums,expected.map(x=>x.toFixed(3)))
                record('metric',mode,sid,k,nums)
              }
              if(mode==='blocks'){
                for(const [j,b] of example.blocks.entries()){
                  await box.locator('#alignment-blocks-block').selectOption(String(j))
                  const active=await box.locator('td.active-block').evaluateAll(ts=>ts.map(t=>[+t.dataset.row,+t.dataset.column]))
                  const expected=[]
                  for(let r=b.row_range[0];r<b.row_range[1];r++)
                    for(let c=b.column_range[0];c<b.column_range[1];c++)expected.push([r,c])
                  same(active,expected)
                  same(await box.locator('td.selected').evaluate(t=>[+t.dataset.row,+t.dataset.column]),expected[0])
                  const count=await box.locator('[data-value=block-counts]').textContent()
                  same(count,b.pairs+'个pair · '+b.positives+'个正对 · '+b.ignored+'个忽略')
                  const contribution=Number((await box.locator('[data-value=block-loss]').textContent()).split(' ').pop())
                  check(Math.abs(contribution-b.loss_contribution)<5.01e-7,[sid,j,contribution])
                  record('block',sid,j,active,contribution)
                }
              }
              let r=a.shape[0]-1,c=a.shape[1]-1
              if(sid==='M07'){r=0;c=1}
              if(touch)await press(box.locator('[data-row="'+r+'"][data-column="'+c+'"] button'))
              else{
                await box.locator('td button').first().focus()
                for(let i=0;i<r;i++)await p.keyboard.press('ArrowDown')
                for(let i=0;i<c;i++)await p.keyboard.press('ArrowRight')
              }
              same(await box.locator('td.selected').evaluate(t=>[+t.dataset.row,+t.dataset.column]),[r,c])
              await press(box.locator('.copy-pair'))
              const entry=JSON.parse(await p.evaluate(()=>window.copied.at(-1)))
              same(entry,{case_id:sid,objective:example.parameters.objective,image_id:a.image_ids[r],text_id:a.text_ids[c],
                positive:a.positive[r][c],ignored:a.ignored[r][c],cosine:a.cosine[r][c],logit:a.logits[r][c],
                row_probability:a.row_probability[r][c],column_probability:a.column_probability[r][c],
                sigmoid_probability:a.sigmoid_probability[r][c],logit_gradient:a.gradient?.logits[r][c]??null})
              record('pair',mode,sid,r,c,entry.logit,entry.logit_gradient)
              if(sid==='C03')await capture(box,'block'+px)
            }
          }
          const {images,captions,models}=cases.scores
          const forward=main.locator('.vision-pairs'),rev=main.locator('.reverse-retrieval')
          const file=(kind,v)=>['vision-input-previews/'+kind+'/'+v.id+'.png',...(kind==='original'?[v.width,v.height]:[224,224])]
          for(const [name,m] of Object.entries(models)){
            for(const box of [forward,rev])await box.locator('select').first().selectOption(name)
            for(const [i,v] of images.entries()){
              await forward.locator('select').last().selectOption(String(i))
              same(await inspect(forward),[file('original',v),file(name,v)])
              const values=await forward.locator('tbody tr').evaluateAll(rs=>rs.map(r=>Array.from(r.cells,e=>e.textContent)))
              same(values,m.image_ranks[i].map(id=>{
                const j=captions.findIndex(t=>t.id===id)
                return [captions[j].en,m.scores[i][j].toFixed(3),m.probabilities[i][j].toFixed(4)]
              }))
              record('forward',name,i,values[0])
            }
            for(const [j,t] of captions.entries()){
              await rev.locator('select').last().selectOption(String(j))
              for(const [index,k] of [1,2,4].entries()){
                await press(rev.locator('.depths button').nth(index))
                const ranked=m.text_ranks[j].slice(0,k).map(id=>images.find(v=>v.id===id))
                same(await inspect(rev),ranked.map(v=>file('original',v)))
                same(await rev.locator('li .quiet').allTextContents(),ranked.map(v=>'分数 '+m.scores[images.indexOf(v)][j].toFixed(3)))
                same(await rev.locator('li .kv span').allTextContents(),ranked.map(v=>'text_'+v.concept===t.id?'匹配':'不匹配'))
                const found=m.text_ranks.map((ids,h)=>ids.slice(0,k).filter(id=>'text_'+images.find(x=>x.id===id).concept===captions[h].id).length)
                const values=await rev.locator('.found,.hits,.covered').allTextContents()
                same(values,['找回 '+found[j]+' / 2 张',found.filter(Boolean).length+' / 6',found.reduce((a,b)=>a+b,0)+' / 12'])
                record('reverse',name,j,k,ranked.map(v=>v.id),values)
                if(j===0&&name==='clip'&&k===4)await capture(rev,'reverse'+px)
              }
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
