async page=>{
  const {root,width,theme,work,cases}=__CONFIG__
  const errors=[],external=[]
  const need=(v,msg)=>{if(!v)throw Error(msg+' '+page.url())}
  page.on('pageerror',e=>errors.push(e.message))
  page.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text())})
  page.on('request',req=>{if(req.url().includes('/releases/download/'))external.push(req.url())})
  await page.emulateMedia({colorScheme:theme,reducedMotion:'reduce'})
  await page.setViewportSize({width,height:900})
  await page.goto(root+'/course/02-computer-python/command-line-and-config')
  const main=page.locator('main')
  const listing=await main.innerText()
  const argv=["['--learner', '小林 同学']","['--learner', '小林', '同学']"]
  for(const item of argv)need(listing.includes(item),'argument example')
  need(await main.locator('a[href="./files-paths-terminal"]').count()>0,'shell link')
  need(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'chapter overflow')
  await page.goto(root+'/labs/')
  await main.locator('a[href$="/document-splits"]').first().click()
  await page.waitForURL(root+'/labs/document-splits')
  const slider=page.locator('#split-number')
  await slider.press('Home')
  let verified=0
  for(const item of cases){
    if(item.case>1)await slider.press('ArrowRight')
    const state=await main.locator('.split-desk').evaluate(el=>({
      selected:Number(el.querySelector('input').value),
      correct:Number(el.querySelector('.selection span b').textContent),
      train:[...el.querySelectorAll('.train span')].map(s=>s.textContent),
      answers:[...el.querySelectorAll('.check')].map(s=>s.textContent.replace(/\s/g,'')),
      ink:getComputedStyle(el).getPropertyValue('--ink').trim(),
      fits:el.scrollWidth<=el.clientWidth+1&&document.documentElement.scrollWidth<=innerWidth
    }))
    const expect=item.checks.map(x=>x.id+(x.lookup?'查表':'回退')+'预测'+x.guess+'实际'+x.truth+(x.correct?'✓答对':'×答错'))
    need(state.fits&&state.ink===(theme==='dark'?'#b0e7d9':'#164f4c'),'theme/overflow')
    need(state.selected===item.case&&state.correct===item.correct&&state.train.join()===item.train.join()&&state.answers.join()===expect.join(),'case '+item.case)
    verified++
  }
  const pending=page.waitForEvent('download',{timeout:20000})
  await main.locator('a[href$="/math-ml-v1.zip"]').first().click()
  const download=await pending
  await download.saveAs(work+'/download.zip')
  const prefix=root+'/course/16-multimodal/'
  await page.goto(prefix+'image-diffusion')
  const before=await page.evaluate(()=>performance.timeOrigin)
  await page.locator('a.pager-link.next[href$="/latent-image-generation"]').click()
  await page.waitForURL(prefix+'latent-image-generation')
  need(before===await page.evaluate(()=>performance.timeOrigin),'not a client-side navigation')
  const inspect=async()=>{
    const a=main.locator('a[href$="/conditional-ddim.zip"]').first()
    await a.waitFor()
    return a.evaluate(node=>({href:node.href,target:node.target,rel:node.rel}))
  }
  const client=await inspect()
  await page.reload()
  const direct=await inspect()
  need(JSON.stringify(client)===JSON.stringify(direct),'client/SSR mismatch')
  need(client.href==='https://github.com/DocJlm/llm-from-zero/releases/download/first-edition-rehearsal/conditional-ddim.zip','release URL')
  need(!external.length,'unexpected network access')
  return {width,theme,verified,argv,client,direct,external,errors}
}
