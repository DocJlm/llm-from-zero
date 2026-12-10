async page => {
  const {first, second} = __CONFIG__
  const context = page.context()
  const events = {}, unexpected=[], errors=[]
  await context.route('**/*', route => {
    const origin=new URL(route.request().url()).origin
    if (origin!==first && origin!==second) {
      unexpected.push(origin)
      return route.abort()
    }
    return route.continue()
  })
  const observe = p => p.on('pageerror', error => errors.push(error.message))
  const read = p => p.evaluate(()=>({
    page:sessionStorage.getItem('exercise-page'),
    edition:localStorage.getItem('exercise-edition'),
    opener:window.opener!==null
  }))
  observe(page)
  await page.goto(first)
  events.initial=await read(page)
  await page.evaluate(()=>{
    sessionStorage.setItem('exercise-page','7')
    localStorage.setItem('exercise-edition','first')
  })
  await page.reload()
  events.after_reload=await read(page)
  const popupPromise=page.waitForEvent('popup')
  await page.getByRole('button',{name:'另开同源页'}).click()
  const child=await popupPromise
  observe(child)
  await child.waitForLoadState('domcontentloaded')
  events.child_at_open=await read(child)
  await child.evaluate(()=>{
    sessionStorage.setItem('exercise-page','8')
    localStorage.setItem('exercise-edition','second')
  })
  events.child_after_edit=await read(child)
  events.parent_after_edit=await read(page)
  const fresh=await context.newPage()
  observe(fresh)
  await fresh.goto(first)
  events.new_tab=await read(fresh)
  await fresh.goto(second)
  events.other_origin=await read(fresh)
  await fresh.close()
  await child.close()
  events.parent_after_close=await read(page)
  if (unexpected.length || errors.length) throw Error(JSON.stringify({unexpected,errors}))
  return {events,unexpected,errors,browser:await page.evaluate(()=>navigator.userAgent)}
}
