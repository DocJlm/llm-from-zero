async page => {
  const {origin, work, includeRouting} = __CONFIG__
  const root=origin+'/llm-from-zero/zh-cn/'
  const observations=[], errors=[]
  page.on('pageerror',e=>errors.push(e.message))
  page.on('console',m=>{if(/hydration.*mismatch/i.test(m.text()))errors.push(m.text())})
  const need=(ok,why)=>{if(!ok)throw Error(why)}
  async function search(phrase,path) {
    await page.goto(root)
    await page.getByRole('button',{name:'搜索教程'}).click()
    const box=page.locator('.VPLocalSearchBox')
    await box.locator('input[type=search]').fill(phrase)
    await box.locator('a.result').filter({hasText:phrase}).first().click()
    await page.waitForURL(root+path)
  }
  async function download(name) {
    const link=page.locator('main .vp-doc a[href$="/'+name+'"]').first()
    const [file]=await Promise.all([page.waitForEvent('download'),link.click()])
    need(file.suggestedFilename()===name && !await file.failure(),'download '+name)
    await file.saveAs(work+'/'+name)
  }
  for (const width of [320,390,1280]) {
    await page.setViewportSize({width,height:900})
    await page.emulateMedia({reducedMotion:'reduce'})
    await search('四次全对的有几题','papers/o1-learning-to-reason#four-ballots')
    const sheet=page.getByRole('region',{name:'四题四答计分'})
    const boxes=sheet.getByRole('checkbox')
    await sheet.waitFor()
    need(await boxes.count()===16,'checkbox count')
    let states=0
    async function verify(bits) {
      const observed=await boxes.evaluateAll(inputs=>inputs.map(input=>Number(input.checked)).join(''))
      need(observed===bits,'input state '+observed)
      const counts=[0,4,8,12].map(i=>bits.slice(i,i+4).split('1').length-1)
      const expected=[counts.reduce((a,b)=>a+b,0)+' / 16',counts.filter(n=>n>0).length+' / 4',counts.filter(n=>n===4).length+' / 4']
      need(JSON.stringify(await sheet.locator('dd').allInnerTexts())===JSON.stringify(expected),'counts '+bits)
      states++
    }
    for(const [name,base] of [['正确集中在两题','1111111100000000'],['每题各对两次','1100011000111001']]) {
      await sheet.getByRole('button',{name}).click()
      await verify(base)
      for(let k=0;k<16;k++) {
        const input=boxes.nth(k)
        await input.focus()
        await input.press('Space')
        await verify(base.slice(0,k)+(base[k]==='1'?'0':'1')+base.slice(k+1))
        await input.press('Space')
        await verify(base)
      }
    }
    const visible=await sheet.locator('table').evaluate(t=>[t.scrollWidth,t.clientWidth])
    need(visible[0]<=visible[1]+1,'table overflow '+visible)
    const sizes=[]
    for(const size of [16,19,22]){
      const layout=await page.evaluate(s=>{
        document.documentElement.style.setProperty('--ev-doc-font-size',s+'px')
        return [document.documentElement.scrollWidth, getComputedStyle(document.querySelector('main .vp-doc p')).fontSize]
      },size)
      need(layout[0]===width && layout[1]===size+'px','reader layout '+layout)
      sizes.push(layout)
    }
    await page.evaluate(()=>document.documentElement.style.removeProperty('--ev-doc-font-size'))
    await sheet.screenshot({path:work+'/sheet-'+width+'.png'})
    if (width===390) await download('card-ballots.zip')
    await search('四次都对，究竟在数什么','models/openai-reasoning#four-clean-runs')
    const table=page.locator('#four-clean-runs').locator('xpath=following::table[1]')
    need((await table.innerText()).includes('80'),'model table')
    if(includeRouting) {
      await search('同样多的长窗口','labs/answer-routing#matched-budget')
      await page.locator('#matched-budget').waitFor()
      if(width===390) {
        await download('answer-routing.zip')
        await download('first-training.zip')
      }
      await page.locator('main .vp-doc a[href$="/models/gpt5-routing"]').first().click()
      await page.waitForURL(root+'models/gpt5-routing')
      await page.locator('main .vp-doc #model-roles').waitFor()
      need((await page.locator('main .vp-doc').innerText()).includes('gpt-5-thinking'),'model names')
      need(await page.evaluate(()=>document.documentElement.scrollWidth)===width,'router article width')
    }
    observations.push({width,states,sizes})
  }
  need(!errors.length,JSON.stringify(errors))
  return {observations,errors}
}
