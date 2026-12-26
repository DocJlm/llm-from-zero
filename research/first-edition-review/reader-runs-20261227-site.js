async page=>{
  const {base,folder,lesson,atlas,targets}=__CFG__
  const visits=[],pictures=[],errors=[]
  const ok=(x,note)=>{if(!x)throw Error(JSON.stringify(note))}
  for(const [width,size] of [[320,22],[390,17],[768,22],[1280,17]]){
    const ctx=await page.context().browser().newContext({viewport:{width,height:1000},reducedMotion:'reduce',colorScheme:size===22?'dark':'light'})
    try{
      const p=await ctx.newPage()
      p.setDefaultTimeout(22000)
      p.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push([m.text().slice(0,180),m.location()?.url?.slice(-98)])})
      p.on('pageerror',e=>errors.push(e.message.slice(0,150)))
      p.on('response',r=>{if(r.status()>=400)errors.push([r.status(),r.url().slice(-120)])})
      const ready=async()=>{
        await p.waitForFunction(n=>getComputedStyle(document.querySelector('main .vp-doc p')).fontSize===n+'px',size)
        await p.evaluate(()=>document.fonts.ready.then(()=>true))
      }
      const shoot=async (el,name)=>{
        const file=name+'-'+width+'.png'
        const height=(await el.boundingBox()).height
        if(height>830)await p.setViewportSize({width,height:Math.ceil(height)+310})
        await el.evaluate(e=>e.scrollIntoView({block:'center',behavior:'instant'}))
        await p.waitForTimeout(320)
        await el.screenshot({path:folder+'/'+file,animations:'disabled'})
        pictures.push({file,width})
        if(height>830)await p.setViewportSize({width,height:1000})
      }
      const [[image,mark],[star,other]]=Object.entries(targets)
      await p.goto(base+image)
      const settings=p.getByRole('button',{name:'阅读设置',exact:true})
      await settings.waitFor()
      if(size===22){
        await settings.click()
        await p.getByRole('slider',{name:/字号/}).press('End')
        await settings.click()
      }
      await ready()
      const panel=p.locator('.cifar-chains')
      const [slotMenu,positionMenu,modeMenu]=await panel.locator('select').all()
      const toggle=panel.getByRole('button',{name:/当前画面对应的数组/})
      ok((await toggle.getAttribute('aria-expanded'))==='false','initial')
      await toggle.press('Enter')
      await panel.locator('.route-source').first().waitFor()
      const names=['ddpm1000','ddim100','ddim50']
      let frames=0,states=0,maxOverflow=0
      for(let slot=0;slot<4;slot++){
        await slotMenu.selectOption(String(slot))
        for(let pos=0;pos<=6;pos++){
          await positionMenu.selectOption(String(pos))
          ok((await modeMenu.isDisabled())===(pos===6),'disable')
          for(const view of pos===6?['final']:['state','clean']){
            if(pos!==6)await modeMenu.selectOption(view)
            const data=await panel.evaluate(async el=>{
              const overflow=Math.max(document.documentElement.scrollWidth-innerWidth,
                ...[el,...el.querySelectorAll('.route-source,.digest,select,.snapshots,figure')].map(e=>e.scrollWidth-e.clientWidth))
              const pictures=await Promise.all([...el.querySelectorAll('figure img')].map(async img=>{
                await img.decode()
                const canvas=document.createElement('canvas')
                canvas.width=canvas.height=32
                const ctx=canvas.getContext('2d')
                ctx.drawImage(img,0,0)
                const rgba=ctx.getImageData(0,0,32,32).data
                const data=new Uint8Array(3072)
                for(let i=0;i<1024;i++)data.set(rgba.subarray(4*i,4*i+3),3*i)
                const h=await crypto.subtle.digest('SHA-256',data)
                const rgbaDigest=Array.from(new Uint8Array(h),v=>v.toString(16).padStart(2,'0')).join('')
                return [img.src.split('/').pop(),img.naturalWidth,img.naturalHeight,rgbaDigest]
              }))
              const values=[...el.querySelectorAll('.route-source')].map(e=>[e.querySelector('code').textContent,e.querySelector('span').textContent,e.querySelector('.digest').textContent])
              return {values,overflow,pictures,text:el.querySelector('p').textContent}
            })
            ok(data.overflow<=1,{width,slot,pos,view,data})
            maxOverflow=Math.max(maxOverflow,data.overflow)
            const mean=lesson.display_float_mean_absolute_difference[slot].ddim100_ddim50
            ok(data.text.includes(mean.toFixed(5))&&data.text.includes((atlas.pixelSums[slot]/783360).toFixed(5)),data.text)
            for(const [j,route] of names.entries()){
              const t=lesson.routes[route][slot].times[pos]
              const step=[1,10,20][j]
              const key=pos===6?'final':view+'_'+t
              const label=pos===6?'更新 '+(step-1)+' → −1（结束）':view==='clean'?'在 '+t+' 预测的干净图':
                   t===999?'起始噪声，查 initial_sha256':'更新 '+(t+step)+' → '+t
              const [entry,found,hash]=data.values[j]
              const [file,w,h,rgb]=data.pictures[j]
              const ref=lesson.routes[route][slot].frames[key]
              ok(entry===key&&found===label&&hash===atlas.routes[route][slot][key]&&file===ref.file&&w===32&&h===32&&rgb===ref.pixel_sha256,
                 {width,slot,pos,route,entry,key,found,label,hash,rgb,ref})
              frames++
            }
            states++
          }
        }
      }
      await slotMenu.selectOption('0')
      await positionMenu.selectOption('1')
      await modeMenu.selectOption('state')
      await shoot(panel,'arrays')
      await toggle.press('Space')
      ok(await panel.locator('.snapshots').count()===0,'collapse')
      await toggle.press('Enter')
      await panel.locator('a[href="#'+mark+'"]').press('Enter')
      await p.waitForURL(base+image+'#'+mark)
      await p.waitForTimeout(660)
      const y=(await p.locator('main #'+mark).boundingBox()).y
      ok(y>=40&&y<450,{width,y,mark})
      const answer=p.locator('main summary').filter({hasText:'核对两行输出'})
      await answer.press('Space')
      ok((await answer.locator('..').innerText()).includes('799 789 False'),'digest answer')
      await p.goto(base+star+'#'+other)
      await ready()
      const note=p.locator('main summary').filter({hasText:'为什么恢复比较'})
      await note.press('Enter')
      ok((await note.locator('..').innerText()).includes('parameter_sha256'),'model selection')
      await shoot(note.locator('..'),'selection')
      ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'star overflow')
      visits.push({width,size,states,frames,maxOverflow,y})
    }finally{await ctx.close()}
  }
  return {visits,pictures,errors}
}
