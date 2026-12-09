async page => {
  const {root,ballots,width,theme,routes}=__CONFIG__
  const errors=[],hops=[],states=[]
  page.on('pageerror',e=>errors.push(String(e)))
  page.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text())})
  await page.setViewportSize({width,height:900})
  await page.emulateMedia({colorScheme:theme,reducedMotion:'reduce'})
  const require=(cond,why)=>{if(!cond)throw Error(page.url()+' '+why)}
  const fit=async()=>require(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'page overflow')
  const follow=async (from,to)=>{
    if(from)await page.goto(root+'/'+from,{waitUntil:'load'})
    await fit()
    const link=page.locator('main a[href$="/'+to+'"]').first()
    await link.waitFor()
    await link.click()
    await page.waitForURL(root+'/'+to)
    await page.locator('main h1').waitFor()
    await fit()
    hops.push([from,to])
  }
  const read=async (box,s)=>{
    await box.getByText(s,{exact:false}).first().waitFor({timeout:5000})
    states.push(s)
  }
  await follow('papers/llama-1','labs/card-ballots')
  const card=page.locator('.ballot-lab')
  for(const [i,r] of ballots.entries()){
    await card.locator('.ballot-pick select').selectOption(String(i))
    const label=(r.covered?'含有正确签':'没有正确签')+'。交卷为'+r.voted+'，得 '+(r.correct?'1':'0')+' 分'
    await read(card,label)
  }
  await follow(null,'papers/llama-1#vote-budget')
  await page.locator('#vote-budget').waitFor({state:'attached'})
  for(const [a,b] of routes){
    await follow(a,b)
    if(a==='papers/seed-diffusion'){
      const box=page.locator('.repair-lab')
      await read(box,'交付第 2 份，有测试未通过')
      await box.locator('select').nth(1).selectOption('any_in_consumed')
      await read(box,'通过全部测试的候选编号：1')
    }
    if(a==='papers/clasi'||a==='papers/seed-liveinterpret'){
      const box=page.locator('.stream-tail')
      await read(box,'末尾标记进窗 63 / 64 点')
      if(a==='papers/clasi')await box.locator('select').first().selectOption('9000')
      else {
        await box.locator('input[type=checkbox]').check()
        await read(box,'补零 1279 点')
      }
      await read(box,'末尾标记进窗 64 / 64 点')
    }
    if(a==='models/seed-formal-math'){
      const toggle=page.locator('.proof-lab input[type=checkbox]')
      require(!await toggle.isChecked(),'before')
      await toggle.check()
      require(await toggle.isChecked(),'after')
    }
    if(a==='papers/seed-coder'){
      const inputs=page.locator('.stock-lab select')
      await inputs.first().selectOption('出库')
      await inputs.nth(2).selectOption('spm')
      require(await inputs.nth(2).inputValue()==='spm','format')
    }
    await fit()
  }
  return {width,theme,hops,states,errors}
}
