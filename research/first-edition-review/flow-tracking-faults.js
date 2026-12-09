async page=>{
  const {entry}=__CFG__
  const errors=[],failures=[]
  page.on('pageerror',e=>errors.push(e.message))
  await page.setViewportSize({width:360,height:960})
  const check=(v,why)=>{if(!v)throw Error(why)}
  const box=page.locator('.flow-points')
  const ready=box.locator('.plots[data-key="M8/linear/full|test|16|midpoint"]')
  const retry=box.getByRole('button',{name:'重试'})
  const url='**/flow-points/M8--linear--full--test.json'
  let kind
  await page.route(url,async route=>{
    if(!kind)return route.continue()
    if(kind==='404')return route.fulfill({status:404,body:'missing'})
    if(kind==='broken')return route.fulfill({contentType:'application/json',body:'{'})
    const doc=await (await route.fetch()).json()
    if(kind==='duplicate')doc.rows[5]=doc.rows[4]
    if(kind==='bad-pin')doc.rows[5].actual[0]=0
    if(kind==='other-set')doc.split='dev'
    if(kind==='bad-coordinate')doc.rows[0].dots[23]=[null,0]
    await route.fulfill({json:doc})
  })
  for(const fault of ['duplicate','bad-pin','other-set','bad-coordinate','broken','404']){
    kind=fault
    await page.goto(entry.split('#')[0]+'?test='+fault+'#flow-point-errors')
    await retry.waitFor()
    check(!await box.locator('.plots').count(),'stale figure')
    const warning=await box.getByRole('alert').innerText()
    kind=null
    await retry.click()
    await ready.waitFor()
    check((await box.locator('.worst b').innerText())==='63','unexpected slot')
    failures.push({fault,warning,recovered:true})
  }
  const route=box.getByRole('combobox',{name:'分布与路径',exact:true})
  let release,announce
  const lock=new Promise(r=>{release=r})
  const started=new Promise(r=>{announce=r})
  const slow='**/flow-points/G--linear--full--test.json'
  await page.route(slow,async req=>{
    announce()
    await lock
    await req.fulfill({status:503,body:'late'}).catch(()=>{})
  },{times:1})
  const cancelled=page.waitForEvent('requestfailed',{predicate:r=>r.url().endsWith('G--linear--full--test.json'),timeout:10000})
  await route.selectOption('G/linear/full')
  await started
  await box.getByRole('status').waitFor()
  await route.selectOption('M8/linear/full')
  await ready.waitFor()
  const reason=(await cancelled).failure().errorText
  release()
  await route.selectOption('G/linear/full')
  await box.locator('.plots[data-key="G/linear/full|test|16|midpoint"]').waitFor()
  check(!await box.getByRole('alert').count(),'late error')
  return {failures,reason,reselected:true,errors}
}
