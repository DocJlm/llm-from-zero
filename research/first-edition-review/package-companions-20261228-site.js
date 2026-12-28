async page => {
  const {base, versions, original, examples, folder, special} = __CONFIG__
  const controls=[], errors=[]
  function check(ok,info) { if(!ok) throw Error(JSON.stringify(info)) }
  for (const width of [320,1280]) {
    const mobile=width===320
    const c=await page.context().browser().newContext({
      viewport:{width,height:915},hasTouch:mobile,reducedMotion:'reduce',acceptDownloads:true
    })
    try {
      const p=await c.newPage()
      p.setDefaultTimeout(20000)
      p.on('pageerror',e=>errors.push(e.message.slice(0,150)))
      p.on('response',r=>{ if(r.status()>=400)errors.push(r.status()) })
      p.on('request',r=>{ if(!r.url().startsWith(base)||r.method()!=='GET')errors.push(r.method()) })
      const activate=el=>mobile?el.tap():el.press('Enter')
      const response=await p.goto(base+'zh-cn/resources/',{waitUntil:'networkidle'})
      check(response.ok(),response.status())
      const box=p.getByRole('region',{name:'核对下载文件'})
      const status=box.locator('#zip-status')
      const record=box.locator('.record')
      const link=status.getByRole('link',{name:'来源与修改说明'})
      const checks=[]
      async function verify(kind,hash,old=false) {
        await status.getByText(kind,{exact:true}).waitFor()
        await record.getByText(hash,{exact:true}).first().waitFor()
        check(await link.count()===(old?1:0),[kind,hash,await status.innerText()])
        check(await box.evaluate(b=>b.scrollWidth<=b.clientWidth+1 && document.documentElement.scrollWidth<=innerWidth+1),[width,kind,hash])
        checks.push(kind)
      }
      const chooser=box.locator('input[type=file]')
      const sample=versions[1]
      await chooser.setInputFiles(examples.older)
      await verify('匹配历史版本',sample.previous,true)
      check((await status.innerText()).includes('只缺来源说明'),width)
      const downloaded=p.waitForEvent('download')
      await activate(link)
      const file=await downloaded
      check(file.suggestedFilename()==='THIRD_PARTY_NOTICES.md',file.suggestedFilename())
      await file.saveAs(folder+'/'+width+'.md')
      await chooser.setInputFiles(examples.current)
      await verify('与现用 ZIP 一致',sample.current)
      await chooser.setInputFiles(examples.unknown)
      await verify('清单中没有这个摘要',examples.unknownHash)
      check((await status.innerText()).includes('文件名相同'),width)
      await activate(box.getByRole('button',{name:'粘贴摘要'}))
      async function enter(hash) {
        await box.locator('#zip-sha').fill(hash)
        await activate(box.getByRole('button',{name:'核对摘要'}))
      }
      for (const row of versions) {
        await enter(row.previous)
        await verify('匹配历史版本',row.previous,true)
        check((await record.innerText()).includes(row.current),row.path)
        await enter(row.current)
        await verify('与现用 ZIP 一致',row.current)
        await activate(record.locator('summary'))
        check((await record.innerText()).includes(row.member),row.member)
      }
      await enter(original)
      await verify('匹配路径修订前的原包',original)
      await enter(special)
      await verify('与现用 ZIP 一致',special)
      await activate(record.locator('summary'))
      check((await record.innerText()).includes('勿用全书的同名文件覆盖'),width)
      controls.push({width,checks})
    } finally { await c.close() }
  }
  return {controls,errors}
}
