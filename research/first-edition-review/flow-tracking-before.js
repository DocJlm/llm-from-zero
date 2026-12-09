async page=>{
  const {entry}=__CFG__
  const box=page.locator('.flow-points')
  const errors=[]
  page.on('pageerror',e=>errors.push(e.message))
  await page.goto(entry)
  await box.locator('.plots').waitFor()
  const show=()=>box.locator('.worst b').innerText()
  const worst=[await show()]
  await box.getByRole('button',{name:'64',exact:true}).click()
  worst.push(await show())
  const glob='**/flow-points/M8--linear--full--test.json'
  let injected=0
  await page.route(glob,async route=>{
    const data=await (await route.fetch()).json()
    data.rows[5]=data.rows[4]
    ++injected
    await route.fulfill({json:data})
  })
  const done=page.waitForResponse(glob)
  await page.reload()
  await (await done).finished()
  await box.getByRole('button',{name:'64',exact:true}).click()
  await box.locator('.plots[data-key$="|64|midpoint"]').waitFor()
  await box.getByRole('button',{name:'16',exact:true}).click()
  const message=await box.getByRole('status').innerText()
  const retry=await box.getByRole('button',{name:'重试'}).count()
  return {worst,injected,message,retry,errors}
}
