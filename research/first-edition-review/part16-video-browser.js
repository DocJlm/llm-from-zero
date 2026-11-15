async page => {
  const address='http://127.0.0.1:4267/llm-from-zero/zh-cn/course/16-multimodal/video-time-evidence'
  const pages=[], views=[], slots=[], diffusion=[], errors=[]
  page.on('pageerror',problem=>errors.push(problem.message))
  for(const width of [390,1280]){
    await page.setViewportSize({width,height:850})
    await page.goto(address)
    const ready=()=>page.waitForFunction(()=>document.querySelector('#app')?.__vue_app__?.config.globalProperties.$frontmatter.order===1611)
    await ready()
    const favorite=page.getByRole('button',{name:'收藏本篇',exact:true})
    await favorite.click()
    await page.reload()
    await ready()
    const saved=page.getByRole('button',{name:'已收藏',exact:true})
    if(await saved.getAttribute('aria-pressed')!=='true')throw Error('favorite did not survive reload')
    await saved.click()
    const doc=page.locator('.vp-doc')
    const panel=doc.locator('.video-frame-evidence')
    const select=panel.getByRole('combobox'), slider=panel.getByRole('slider')
    const download=doc.getByRole('link',{name:'视频时间证据实验包',exact:true})
    if(width===390){
      const [d]=await Promise.all([page.waitForEvent('download'),download.click()])
      await d.saveAs(ARTIFACT_DIR+'/video-time-evidence.zip')
    }
    const folds=doc.locator('details')
    for(const fold of await folds.all()){
      const summary=fold.locator('summary').first()
      if(await fold.getAttribute('open')!==null)await summary.press('Enter')
      await summary.press('Enter')
      if(await fold.getAttribute('open')===null)throw Error('closed exercise')
      await summary.press('Enter')
    }
    await panel.locator('.movie summary').press('Enter')
    const movie=await panel.locator('video').evaluate(async video=>{
      video.muted=true
      const ended=new Promise((finish,reject)=>{
        video.addEventListener('ended',finish,{once:true})
        video.addEventListener('error',()=>reject(Error('MP4 decode')),{once:true})
      })
      await video.play()
      await Promise.race([ended,new Promise((_,reject)=>setTimeout(()=>reject(Error('playback timed out')),12000))])
      return {file:new URL(video.currentSrc).pathname.split('/').pop(),width:video.videoWidth,height:video.videoHeight,seconds:video.duration}
    })
    await panel.locator('.movie summary').press('Enter')
    const options=await select.locator('option').count()
    for(let i=0;i<options;i++){
      await select.selectOption(String(i))
      const cells=await panel.locator('tbody td').allInnerTexts()
      views.push({width,i,cells,indices:await panel.locator('.indices').innerText()})
      await slider.press('Home')
      const count=Number(await slider.getAttribute('max'))+1
      for(let j=0;j<count;j++){
        if(j)await slider.press('ArrowRight')
        const picture=await panel.locator('img').evaluate(async image=>{
          await image.decode()
          const canvas=document.createElement('canvas')
          canvas.width=image.naturalWidth;canvas.height=image.naturalHeight
          const context=canvas.getContext('2d')
          context.drawImage(image,0,0)
          const pixels=context.getImageData(0,0,canvas.width,canvas.height).data
          const rgb=new Uint8Array(pixels.length/4*3)
          for(let p=0,q=0;p<pixels.length;p+=4)for(let channel=0;channel<3;channel++)rgb[q++]=pixels[p+channel]
          const hash=await crypto.subtle.digest('SHA-256',rgb)
          return {sha256:[...new Uint8Array(hash)].map(n=>n.toString(16).padStart(2,'0')).join(''),file:new URL(image.currentSrc).pathname.split('/').pop()}
        })
        slots.push({width,i,j,picture,caption:await panel.locator('figcaption').innerText(),
                    time:await panel.locator('.tokens code').innerText(),tokens:await panel.locator('.tokens').innerText()})
      }
    }
    if(await doc.locator('.katex-error').count() || await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1))throw Error('page rendering '+width)
    await panel.scrollIntoViewIfNeeded()
    const bookmarkKey=await page.evaluate(()=>'llm0-reading-bookmark:'+location.pathname)
    await page.waitForFunction(key=>{
      const entry=JSON.parse(localStorage.getItem(key)||'null')
      return entry?.progress>0 && Math.abs(entry.scrollY-window.scrollY)<3
    },bookmarkKey)
    const bookmark=await page.evaluate(key=>JSON.parse(localStorage.getItem(key)),bookmarkKey)
    await page.goto('about:blank')
    await page.goto(address)
    await ready()
    await page.waitForFunction(y=>Math.abs(scrollY-y)<4,bookmark.scrollY)
    pages.push({width,order:1611,folds:await folds.count(),savedReopened:true,movie,math:await doc.locator('.katex').count(),
                restoredScrollY:await page.evaluate(()=>scrollY),bookmarkProgress:bookmark.progress})
    await page.locator('.pager-link.next').click()
    await page.waitForFunction(()=>document.querySelector('#app')?.__vue_app__?.config.globalProperties.$frontmatter.order===1612)
    const chart=page.locator('.vp-doc img[src*="/diffusion-oracle/seed-11.png"]')
    await chart.scrollIntoViewIfNeeded()
    const size=await chart.evaluate(async element=>{
      await element.decode()
      return [element.naturalWidth,element.naturalHeight,element.getBoundingClientRect().width]
    })
    const second=page.getByRole('link',{name:'种子 22 的全部采样点',exact:true})
    const h=await second.evaluate(async el=>{
      const response=await fetch(el.href)
      const hash=await crypto.subtle.digest('SHA-256',await response.arrayBuffer())
      return [...new Uint8Array(hash)].map(n=>n.toString(16).padStart(2,'0')).join('')
    })
    if(width===390){
      const zip=page.getByRole('link',{name:'八峰解析采样实验包',exact:true})
      const [d]=await Promise.all([page.waitForEvent('download'),zip.click()])
      await d.saveAs(ARTIFACT_DIR+'/diffusion-oracle.zip')
    }
    diffusion.push({width,size,second_sha256:h})
  }
  if(errors.length)throw Error(errors.join('\n'))
  return {pages,views,slots,diffusion,errors}
}
