async page => {
  const {ports, saveTo, rows, sample} = __CONFIG__
  const check = (ok, detail) => {if (!ok) throw Error(JSON.stringify(detail))}
  const visits = []
  for (const port of ports) {
    const base = 'http://127.0.0.1:'+port+'/llm-from-zero/'
    for (const width of [320,1280]) {
      await page.setViewportSize({width,height:900})
      await page.goto(base+'zh-cn/resources/#check-lab-zip')
      const main = page.locator('main')
      const instructions = await main.innerText()
      for (const command of ['Get-FileHash','sha256sum','shasum -a 256'])
        check(instructions.includes(command), command)
      check(await page.evaluate(()=>document.documentElement.scrollWidth<=document.documentElement.clientWidth+1),width)
      const link = main.getByRole('link',{name:'实验 ZIP 的 SHA-256 校验总表', exact:true})
      await link.focus()
      await link.press('Enter')
      await page.waitForURL('**/labs/archive-checksums.txt')
      const lines=(await page.locator('body').innerText()).trim().split(/\r?\n/)
      check(lines.length===rows && lines.includes(sample), {port,width,total:lines.length})
      await page.goBack()
      const lab=main.getByRole('link',{name:'取件卡实验',exact:true})
      await lab.click()
      await page.waitForURL('**/zh-cn/labs/answer-windows')
      const zip=main.getByRole('link',{name:'取件卡与滑窗实验包',exact:true})
      let downloaded=false
      if (width===320) {
        const [file]=await Promise.all([page.waitForEvent('download'),zip.click()])
        check(file.suggestedFilename()==='answer-windows.zip',file.suggestedFilename())
        await file.saveAs(saveTo+'/'+port+'/answer-windows.zip')
        check(await file.failure()===null,'download failure')
        await file.delete()
        downloaded=true
      }
      visits.push({port,width,rows:lines.length,downloaded})
    }
  }
  const mobile = await page.context().browser().newContext({
    viewport:{width:390,height:844},deviceScaleFactor:3,isMobile:true,hasTouch:true,locale:'zh-CN'
  })
  const touchVisits=[]
  try {
    const touch=await mobile.newPage()
    for (const port of ports) {
      await touch.goto('http://127.0.0.1:'+port+'/llm-from-zero/zh-cn/resources/#check-lab-zip')
      const device=await touch.evaluate(() => ({
        points:navigator.maxTouchPoints, coarse:matchMedia('(pointer:coarse)').matches,
        width:visualViewport.width, ratio:devicePixelRatio
      }))
      check(device.points>0 && device.coarse && device.width===390 && device.ratio===3,device)
      await touch.getByRole('link',{name:'实验 ZIP 的 SHA-256 校验总表',exact:true}).tap()
      await touch.waitForURL('**/labs/archive-checksums.txt')
      const lines=(await touch.locator('body').innerText()).trim().split(/\r?\n/)
      check(lines.length===rows && lines.includes(sample),port)
      touchVisits.push({port,device,rows:lines.length})
    }
  } finally {
    await mobile.close()
  }
  return {visits,touchVisits}
}
