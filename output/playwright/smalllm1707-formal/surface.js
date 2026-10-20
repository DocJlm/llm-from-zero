async page => {
  const checks=[],shots=[],assert=(v,m)=>{if(!v)throw Error(m)}
  const materials=page.locator('.slm-lab[data-small-lm-mode="materials"]'),generation=page.locator('.slm-lab[data-small-lm-mode="generation"]')
  const capture=async(name,locator)=>{
    await locator.evaluate(e=>scrollTo({top:scrollY+e.getBoundingClientRect().top-100,behavior:'instant'}))
    const path='output/playwright/smalllm1707-formal/'+name+'.png'
    await page.screenshot({path,animations:'disabled'});shots.push(path)
  }
  const geometry=async locator=>locator.evaluate(e=>{
    const root=e.getBoundingClientRect()
    const selectors=['label','select','input','button','.slm-decision','.slm-ledger>div','.slm-scroll','.slm-window li','.slm-selected','.slm-probabilities>div','.slm-bytes li','.slm-error','.slm-digest','.slm-identities','summary','.slm-record pre']
    const bad=[...e.querySelectorAll(selectors.join(','))].filter(x=>{
      if(!x.getClientRects().length)return false
      const r=x.getBoundingClientRect();return r.left<root.left-.5||r.right>root.right+.5
    }).map(x=>({tag:x.tagName,cls:x.className,text:x.textContent.slice(0,60),left:x.getBoundingClientRect().left,right:x.getBoundingClientRect().right}))
    return {viewport:innerWidth,documentWidth:document.documentElement.scrollWidth,rootWidth:root.width,client:e.clientWidth,scroll:e.scrollWidth,bad}
  })
  try{
    for(const [width,height,dark] of [[390,844,false],[320,820,true]]){
      await page.setViewportSize({width:1440,height:1000})
      const isDark=await page.evaluate(()=>document.documentElement.classList.contains('dark'))
      if(isDark!==dark){
        const toggle=page.getByRole('switch').first();await toggle.click()
        await page.waitForFunction(d=>document.documentElement.classList.contains('dark')===d,dark)
      }
      await page.setViewportSize({width,height})
      for(const id of ['author','public']){
        await materials.getByRole('combobox',{name:'选择材料',exact:true}).selectOption(id)
        const g=await geometry(materials)
        assert(g.documentWidth<=g.viewport&&g.scroll<=g.client+1&&g.bad.length===0,'material geometry '+width+' '+id)
        checks.push({kind:'material',width,id,geometry:g})
      }
      const table=materials.getByRole('region',{name:'材料角色与目标计数，窄屏可横向滚动',exact:true})
      await table.focus();await table.press('ArrowRight')
      await page.waitForFunction(()=>document.querySelector('.slm-scroll').scrollLeft>0)
      for(let i=0;i<22;i++)await table.press('ArrowRight')
      await page.waitForFunction(()=>{const e=document.querySelector('.slm-scroll');return e.scrollLeft+e.clientWidth>=e.scrollWidth-2})
      const finalCell=await table.evaluate(e=>{
        const r=e.getBoundingClientRect(),last=e.querySelector('tbody tr:last-child td:last-child').getBoundingClientRect()
        return {left:e.scrollLeft,width:e.clientWidth,scroll:e.scrollWidth,lastRight:last.right,containerRight:r.right}
      })
      assert(finalCell.lastRight<=finalCell.containerRight+1,'last table column reachable')
      await materials.getByText('查看材料的清单身份与精确组',{exact:true}).click()
      const g=await geometry(materials);assert(g.bad.length===0&&g.documentWidth<=width,'complete hash wraps')
      await capture('material-'+width+'-'+(dark?'dark':'light'),table)
      await materials.getByText('查看材料的清单身份与精确组',{exact:true}).click()
      checks.push({kind:'table-keyboard',width,finalCell})
      for(const condition of ['retain','dedup']){
        await generation.getByRole('combobox',{name:'训练条件',exact:true}).selectOption(condition)
        for(const prompt of ['empty','tea','rain','long-note']){
          await generation.getByRole('combobox',{name:'固定提示',exact:true}).selectOption(prompt)
          const slider=generation.getByRole('slider',{name:'选择保存的采样步骤',exact:true})
          for(const step of [1,16,32]){
            await slider.focus()
            if(step===32)await slider.press('End')
            else{await slider.press('Home');if(step===16)for(let i=0;i<15;i++)await slider.press('ArrowRight')}
            assert(Number(await slider.inputValue())===step,'mobile step')
            const state=await geometry(generation)
            assert(state.documentWidth<=width&&state.scroll<=state.client+1&&state.bad.length===0,'generation geometry '+width+' '+condition+' '+prompt+' '+step)
            checks.push({kind:'generation',width,condition,prompt,step,geometry:state})
          }
        }
      }
      await capture('generation-'+width+'-window',generation.locator('.slm-step-control'))
      await capture('generation-'+width+'-full-output',generation.locator('.slm-full-output'))
      await generation.getByText('查看本份完整输出与检查点身份',{exact:true}).click()
      const identityGeometry=await geometry(generation)
      assert(identityGeometry.bad.length===0&&identityGeometry.documentWidth<=width,'generation identities wrap')
      if(width===320)await capture('generation-320-identities',generation.locator('.slm-error'))
      await generation.getByText('查看本份完整输出与检查点身份',{exact:true}).click()
      await generation.getByText('查看当前记录与来源身份',{exact:true}).click()
      const pre=generation.locator('.slm-record pre')
      await pre.focus();await pre.press('ArrowRight')
      await page.waitForFunction(()=>document.querySelector('.slm-lab[data-small-lm-mode="generation"] .slm-record pre').scrollLeft>0)
      assert((await geometry(generation)).bad.length===0,'record scroll stays inside widget')
      await generation.getByText('查看当前记录与来源身份',{exact:true}).click()
      const contrasts=await page.evaluate(()=>{
        const rgba=s=>{const n=s.match(/[\d.]+/g)?.map(Number)||[];return n.length>=3?[n[0],n[1],n[2],n[3]??1]:[0,0,0,0]}
        const over=(a,b)=>[a[0]*a[3]+b[0]*(1-a[3]),a[1]*a[3]+b[1]*(1-a[3]),a[2]*a[3]+b[2]*(1-a[3]),1]
        const background=e=>e?over(rgba(getComputedStyle(e).backgroundColor),background(e.parentElement)):[255,255,255,1]
        const lum=c=>c.slice(0,3).map(v=>v/255).map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4).reduce((s,v,i)=>s+v*[.2126,.7152,.0722][i],0)
        return ['.slm-decision strong','.slm-probabilities dd','.slm-error','.slm-byte-error code','.slm-note'].map(selector=>{
          const e=document.querySelector(selector),bg=background(e),fg=over(rgba(getComputedStyle(e).color),bg),a=lum(fg),b=lum(bg)
          return {selector,ratio:(Math.max(a,b)+.05)/(Math.min(a,b)+.05)}
        })
      })
      assert(contrasts.every(x=>x.ratio>=4.5),'text contrast')
      checks.push({kind:'record-and-contrast',width,contrasts})
    }
    const mathGroups=page.getByRole('group',{name:'公式，较宽时可左右滚动',exact:true})
    const dimensions=await mathGroups.evaluateAll(es=>es.map(e=>({client:e.clientWidth,scroll:e.scrollWidth})))
    const index=dimensions.findIndex(x=>x.scroll>x.client+1);assert(index>=0,'wide formula available')
    const formula=mathGroups.nth(index);await formula.focus();await formula.press('ArrowRight')
    await page.waitForFunction(i=>[...document.querySelectorAll('[role=group][aria-label="公式，较宽时可左右滚动"]')][i].scrollLeft>0,index)
    checks.push({kind:'formula-keyboard',dimensions,index})
    await page.setViewportSize({width:1440,height:1000})
    if(await page.evaluate(()=>document.documentElement.classList.contains('dark')))await page.getByRole('switch').first().click()
    await materials.getByRole('button',{name:'复位本例',exact:true}).click()
    await generation.getByRole('button',{name:'复位本例',exact:true}).click()
    return {passed:page.smallLmQA.errors.length===0&&page.smallLmQA.failedRequests.length===0&&page.smallLmQA.badResponses.length===0&&page.smallLmQA.console.every(m=>m.type==='warning'&&m.text==="The resource http://127.0.0.1:4196/llm-from-zero/assets/inter-roman-latin.Di8DUHzh.woff2 was preloaded using link preload but not used within a few seconds from the window's load event. Please make sure it has an appropriate `as` value and it is preloaded intentionally."),checks,shots,diagnostics:page.smallLmQA}
  }catch(e){return {passed:false,error:String(e),checks,shots,diagnostics:page.smallLmQA}}
}