async page=>{
  const {base,folder,cases,lesson} = __CONFIG__
  const errors=[],runs=[]
  const ensure=(ok,reason)=>{ if(!ok)throw Error(JSON.stringify(reason).slice(0,410)) }
  for(const width of [320,1280]){
    const touch=width===320
    const view={width,height:touch?820:960}
    const ctx=await page.context().browser().newContext({viewport:view,locale:'zh-CN',hasTouch:touch,reducedMotion:'reduce'})
    try {
      const p=await ctx.newPage()
      p.setDefaultTimeout(8000)
      p.on('pageerror',e=>errors.push(e.message.slice(0,140)))
      p.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text().slice(0,140))})
      p.on('response',r=>{if(r.status()>=400)errors.push([r.status(),r.url().slice(base.length)])})
      const main=p.locator('main')
      const box=main.getByRole('region',{name:'比较两种 AdamW 公式的单步减量'})
      async function press(el){
        await el.evaluate(e=>e.scrollIntoView({block:'center',behavior:'instant'}))
        if(touch)await el.tap()
        else await el.press('Enter')
      }
      for (const font of [17,22]){
        await p.emulateMedia({colorScheme:font===22?'dark':'light'})
        ensure((await p.goto(base+'zh-cn/papers/ultrascale-pipeline',{waitUntil:'networkidle'})).ok(),'paper')
        await main.ariaSnapshot()
        const link=main.locator('a[href$="optimizers-and-learning-rate#adam-epsilon"]')
        const discussion=main.locator('summary').filter({hasText:'梯度放大四倍，为什么两次 AdamW'})
        if (!await discussion.evaluate(el=>el.parentElement.open)) await press(discussion)
        await link.waitFor({state:'visible'})
        await press(link)
        await p.waitForURL(base+lesson+'#adam-epsilon')
        await box.waitFor()
        await p.evaluate(n=>document.documentElement.style.setProperty('--ev-doc-font-size',n+'px'),font)
        await p.waitForFunction(dark=>document.documentElement.classList.contains('dark')===dark,font===22)
        await p.evaluate(()=>document.fonts.ready)
        const tree=await box.ariaSnapshot()
        const labels=['每步给定的梯度','查看第几步','二阶矩系数','给讲义公式填入哪个小量']
        ensure(labels.every(n=>tree.includes(n)),tree.slice(0,300))
        ensure(await box.getByRole('button').count()===11,'buttons')
        const chosen=async (k,i)=>{
          const el=box.getByRole('group',{name:labels[k]}).getByRole('button').nth(i)
          const before=await el.getAttribute('aria-pressed')
          if(before!=='true')await press(el)
          ensure((await el.getAttribute('aria-pressed'))==='true',[k,i])
          if(!touch && before!=='true')ensure(await el.evaluate(e=>e===document.activeElement),'lost focus')
        }
        let states=0,overflow=0
        for(const [i,g] of [1e-8,1e-6,2].entries()){
          await chosen(0,i)
          for(const [b,beta] of [.99,.999].entries()){
            await chosen(2,b)
            for(const [j,t] of [1,10,1000].entries()){
              await chosen(1,j)
              const row=cases.find(r=>r.step===t && r.beta2===beta && r.gradient===g)
              for(const [k,key] of ['handout','firstStepOnly','adjusted'].entries()){
                await chosen(3,k)
                const info=await box.evaluate(el=>{
                  const bs=Array.from(el.querySelectorAll('button'))
                  const children=Array.from(el.querySelectorAll('button,.readout,.conclusion,.caption,.choice,.policy'))
                  const bars=Array.from(el.querySelectorAll('.scale i'))
                  return {values:Array.from(el.querySelectorAll('.caption b'),n=>Number(n.textContent)),
                    fractions:bars.map(n=>n.getBoundingClientRect().width/n.parentElement.getBoundingClientRect().width),
                    selected:bs.filter(n=>n.getAttribute('aria-pressed')==='true').length,
                    badHeight:bs.some(n=>n.getBoundingClientRect().height<43.9),
                    over:Math.max(document.documentElement.scrollWidth-innerWidth,...[el,...children].map(n=>n.scrollWidth-n.clientWidth)),
                    note:el.querySelector('.readout').textContent}
                })
                const expected=[row.pytorch,row[key]]
                ensure(info.values.length===2&&info.fractions.length===2&&info.selected===4&&!info.badHeight,info)
                ensure(expected.every((v,l)=>Math.abs(v-info.values[l])<=5.01e-10&&Math.abs(10*v-info.fractions[l])<.0003),
                       [g,beta,t,k,info,expected])
                ensure(info.note.includes('第 '+t+' 步'),info.note)
                overflow=Math.max(overflow,info.over)
                if(i===0&&b===0&&j===1&&k===1){
                  const h=Math.ceil((await box.boundingBox()).height)+300
                  await p.setViewportSize({width,height:Math.max(view.height,h)})
                  await box.evaluate(e=>e.scrollIntoView({block:'center',behavior:'instant'}))
                  await box.screenshot({path:folder+'/steps-'+width+'-'+font+'.png',animations:'disabled'})
                  await p.setViewportSize(view)
                }
                states++
              }
            }
          }
        }
        ensure(overflow<=1,[width,font,'overflow',overflow])
        for(const term of ['怎样每一步都对齐','用同一份矩状态复算','把分母对齐以后','原论文里也写着']){
          const trigger=main.locator('summary').filter({hasText:term})
          if(!await trigger.evaluate(e=>e.parentElement.open)) await press(trigger)
          ensure(await trigger.evaluate(e=>e.parentElement.open),term)
        }
        const comparison=main.locator('details').filter({hasText:'把分母对齐以后'})
        ensure(await comparison.locator('a[href$="optimizer.py#L55-L84"]').isVisible(),'order source')
        ensure(await comparison.locator('a[href$="optimizer-order-20261230.md"]').isVisible(),'order report')
        ensure((await comparison.innerText()).includes('1.029'),'opposite sign')
        const notation=main.locator('details').filter({hasText:'原论文里也写着'})
        ensure(await notation.locator('a[href$="1711.05101v3#page=3"]').isVisible(),'decay paper')
        ensure(await main.locator('a[href$="1412.6980v9#page=2"]').isVisible(),'Adam paper')
        ensure((await notation.innerText()).includes('99.8%'),'literal weight decay')
        const proof=main.locator('details').filter({hasText:'怎样每一步都对齐'})
        ensure(await proof.locator('annotation').evaluateAll(list=>list.some(e=>e.textContent.includes('\\hat\\epsilon'))),'hat on epsilon')
        const status=await main.evaluate(e=>({
          formulas:e.querySelectorAll('.katex-html').length,errors:e.querySelectorAll('.katex-error').length,
          overflow:document.documentElement.scrollWidth-innerWidth, code:e.textContent.includes('0.023619'),
          font:getComputedStyle(e.querySelector('.vp-doc > div > p')||e.querySelector('p')).fontSize
        }))
        ensure(status.formulas>0&&!status.errors&&status.code&&status.overflow<=1,status)
        runs.push({width,font,states,overflow,status,image:'steps-'+width+'-'+font+'.png'})
      }
    }finally{await ctx.close()}
  }
  return {errors,runs}
}
