async page=>{
  const {url,out,theme,old}=__CONFIG__
  const errors=[],shots=[],runs=[]
  page.on('pageerror',e=>errors.push(e.message))
  page.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text())})
  const need=(ok,why)=>{if(!ok)throw Error(why)}
  await page.emulateMedia({colorScheme:theme,reducedMotion:'reduce'})
  await page.setViewportSize({width:1280,height:1150})
  await page.goto(url)
  const desk=page.locator('main .git-versions')
  await desk.waitFor()
  await page.evaluate(()=>document.fonts.ready.then(()=>true))
  const setting=page.getByRole('button',{name:'阅读设置',exact:true})
  const sample=async (width,size,committed)=>{
    const data=await desk.evaluate(el=>{
      const bounds=el.getBoundingClientRect()
      const rows=elem=>{
        const range=document.createRange()
        range.selectNodeContents(elem)
        return [...range.getClientRects()].filter(r=>r.width>0).length
      }
      const ratios=[...el.querySelectorAll('.reading strong')]
      return {
        width:bounds.width,
        font:parseFloat(getComputedStyle(el).fontSize),
        labels:[...el.querySelectorAll('[data-copy] b')].map(e=>Number(e.textContent)),
        ratios:ratios.map(e=>e.innerText),
        lines:ratios.map(rows),
        commitLines:rows(el.querySelector('.save')),
        overflow:document.documentElement.scrollWidth>innerWidth||
          [el,...el.querySelectorAll('button,.copies>div,.reading,.reading strong,.compare>div')].some(e=>{
            const r=e.getBoundingClientRect()
            return r.left<bounds.left-1||r.right>bounds.right+1||e.scrollWidth>e.clientWidth+1
          })
      }
    })
    need(data.font===size&&data.labels.join()===(committed?'12,12,10':'10,12,10'),JSON.stringify(data))
    need(data.ratios.join()==='24 / 40,24 / 42','unexpected ratio values')
    const verdict=!data.overflow&&data.lines.every(n=>n===1)&&data.commitLines===1
    if(!old)need(verdict,JSON.stringify({width,size,committed,data}))
    runs.push({width,size,committed,contentWidth:data.width,lines:data.lines,button:data.commitLines,overflow:data.overflow,ok:verdict})
    if(committed&&size===22&&[320,360,1280].includes(width)){
      const name=theme+'-'+width+'.png'
      await desk.evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}))
      await desk.screenshot({path:out+'/'+name,animations:'disabled'})
      shots.push(name)
    }
  }
  for(let size=16;size<=22;size++){
    await setting.click()
    const input=page.locator('#reading-preferences input').first()
    await input.press(size===16?'Home':'ArrowRight')
    await setting.click()
    await desk.getByRole('button',{name:'回到难题',exact:true}).press('Enter')
    for(const width of [320,360,390,430,540,768,1024,1280]){
      await page.setViewportSize({width,height:1150})
      await sample(width,size,false)
    }
    await desk.getByRole('button',{name:'提交暂存内容',exact:true}).press('Space')
    for(const width of [320,360,390,430,540,768,1024,1280]){
      await page.setViewportSize({width,height:1150})
      await sample(width,size,true)
    }
  }
  return {theme,shots,runs,errors}
}
