async page => {
  const base = __ADDRESS__
  const cases = __CASES__
  const errors = [], runs = []
  page.on('pageerror',e=>errors.push(e.message))
  await page.addInitScript(()=>{
    window.received = []
    window.alert = message => window.received.push(message)
  })
  for (const item of cases) {
    await page.goto(base+'/pages/'+item.locale+'/',{waitUntil:'load'})
    const button = page.getByRole('button',{name:item.label,exact:true})
    await button.click()
    const observed = await page.evaluate(()=>window.received)
    if (observed.length!==1 || observed[0]!==item.message) throw new Error('button '+item.locale)
    runs.push({...item,message:observed[0]})
  }
  return {runs,errors}
}
