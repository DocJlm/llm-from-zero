async page=>{
  const {root,width,theme,work,out,stages,listing,prior}=__CONFIG__
  const errors=[],states=[],shots=[],layouts=[]
  const check=(ok,why)=>{if(!ok)throw Error(why+' '+page.url())}
  page.on('pageerror',e=>errors.push(String(e)))
  page.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text())})
  await page.setViewportSize({width,height:870})
  await page.emulateMedia({colorScheme:theme,reducedMotion:'reduce'})
  const course=root+'/course/12-training-systems/'
  const six=course+'training-memory-lifecycle'
  const eight=course+'activation-recompute'
  const main=page.locator('main')
  const lab=main.locator('.storage-lab')
  const control=lab.getByRole('combobox')
  const fields=['parameters','gradients','optimizer_moments','optimizer_step','retained_outputs','buffers','inputs','targets']
  const inspect=async i=>{
    const s=stages[i]
    const expected=[s.owned,s.packed,s.owned+s.packed-s.union,s.union]
    const result=await lab.evaluate(el=>({
      index:el.querySelector('select').selectedIndex,
      sizes:[...el.querySelectorAll('dd')].map(e=>e.textContent.trim()),
      bytes:el.querySelector('[role=status]').textContent.match(/\d+/g).map(Number),
      entries:Number(el.querySelector('strong').textContent),
      doc:document.documentElement.scrollWidth,
      theme:document.documentElement.classList.contains('dark')?'dark':'light'
    }))
    check(result.index===i&&JSON.stringify(result.bytes)===JSON.stringify(expected)&&result.entries===s.entries,'status '+JSON.stringify(result))
    check(JSON.stringify(result.sizes)===JSON.stringify(fields.map(k=>(s.categories[k]??0)+' B')),'categories')
    check(result.doc===width&&result.theme===theme,'viewport '+JSON.stringify(result))
    states.push(result)
  }
  const snap=async (loc,key)=>{
    const name=key+'-'+width+'.png'
    await page.setViewportSize({width,height:1800})
    await loc.evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}))
    await loc.screenshot({path:out+'/'+name,animations:'disabled'})
    shots.push(name)
    await page.setViewportSize({width,height:870})
  }
  await page.goto(six)
  await lab.waitFor()
  await page.evaluate(()=>document.fonts.ready.then(()=>true))
  await inspect(1)
  for(let i=0;i<stages.length;i++){
    await control.selectOption(String(i))
    await inspect(i)
  }
  await control.selectOption('1')
  await inspect(1)
  await snap(lab,'union')
  check(await main.locator('a[href*="/blob/'+prior+'/labs/66-"]').count()===1,'66 source')
  await main.locator('a[href$="activation-recompute#storage-overlap"]').first().click()
  await page.waitForURL(eight+'#storage-overlap')
  const q=main.locator('.check-question').filter({hasText:'第 1202 节只列出'})
  const table=main.locator('table').filter({hasText:'还由两个 Block 的参数持有'})
  const nums=await table.locator('tbody tr').evaluateAll(rows=>rows.map(r=>[...r.querySelectorAll('td')].slice(1).map(t=>Number(t.textContent.replaceAll(',','')))))
  check(JSON.stringify(nums)==='[[12800,0],[1728,1728],[18568,1128],[33096,2856]]','table '+JSON.stringify(nums))
  await q.locator('summary').press('Enter')
  const answer=await q.innerText()
  check(['16,200 + 33,096 − 13,504','17,224 + 33,096 − 14,528','槽 3 和槽 53'].every(s=>answer.includes(s)),'answer')
  const code=main.locator('.language-python pre code').last()
  check((await code.innerText()).trim()===listing.trim(),'listing')
  check(await main.locator('a[href*="/blob/'+prior+'/labs/68-"]').count()===1,'68 source')
  const settings=page.getByRole('button',{name:'阅读设置',exact:true})
  for(const size of [17,16,18,19,20,21,22]){
    if(size!==17){
      await settings.click()
      const slider=page.locator('#reading-preferences input').first()
      await slider.press(size===16?'Home':'ArrowRight')
      if(size===18)await slider.press('ArrowRight')
      await page.keyboard.press('Escape')
    }
    const layout=await q.evaluate(el=>({
      font:getComputedStyle(el).fontSize,doc:document.documentElement.scrollWidth,
      open:el.open,overflow:el.scrollWidth>el.clientWidth+1
    }))
    const scroll=await table.evaluate(el=>{
      el.scrollLeft=el.scrollWidth
      const result=[el.scrollWidth,el.clientWidth,el.scrollLeft]
      el.scrollLeft=0
      return result
    })
    check(layout.open&&!layout.overflow&&layout.doc===width&&layout.font===size+'px','answer layout '+JSON.stringify(layout))
    check(scroll[1]>0&&Math.abs(scroll[0]-scroll[1]-scroll[2])<=1,'table scroll')
    layouts.push({...layout,scroll})
    if(size===22)await snap(q,'answer')
  }
  await settings.click()
  await page.locator('#reading-preferences').getByRole('button',{name:'恢复默认'}).click()
  await page.keyboard.press('Escape')
  await main.getByRole('link',{name:'复算两份并集',exact:true}).click()
  await page.waitForURL(eight+'#storage-union-code')
  await main.locator('#storage-union-code').waitFor()
  const download=page.waitForEvent('download',{timeout:20000})
  await main.getByRole('link',{name:'第十二编训练系统实验包',exact:true}).click()
  const zip=await download
  await zip.saveAs(work+'/training-systems.zip')
  await q.locator('a').click()
  await main.locator('#一个实际的重叠账').waitFor()
  check(decodeURI(page.url())===six+'#一个实际的重叠账','back')
  await inspect(1)
  return {width,theme,states,shots,nums,layouts,errors,download:zip.suggestedFilename(),browser:await page.evaluate(()=>navigator.userAgent)}
}
