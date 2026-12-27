async page=>{
  const {base,folder,sections}=__CONFIG__
  const errors=[],visits=[],pictures=[]
  const [k3,template,molmo,experts,bpe,labels,paper]=Object.keys(sections)
  const check=(ok,note)=>{if(!ok) throw Error(JSON.stringify(note))}
  for(const [width,font] of [[320,22],[390,17],[768,22],[1280,17]]){
    const touch=width<500
    const context=await page.context().browser().newContext({
      viewport:{width,height:960},hasTouch:touch,colorScheme:font===22?'dark':'light',reducedMotion:'reduce'
    })
    try{
      const p=await context.newPage()
      p.setDefaultTimeout(25000)
      const visit={width,font,touch,requests:[],sections:{}}
      let offline=false
      p.on('pageerror',e=>errors.push(e.message.slice(0,165)))
      p.on('console',m=>{if(m.type()==='error'||/hydration.*mismatch/i.test(m.text()))errors.push(m.text().slice(0,135))})
      p.on('request',r=>{if(offline&&/^https?:/.test(r.url()))visit.requests.push([r.method(),r.resourceType()])})
      p.on('response',r=>{if(r.status()>=400)errors.push(r.status())})
      const press=async el=>touch?await el.tap():await el.press('Enter')
      const main=p.locator('main .vp-doc')
      const position=async el=>el.evaluate(e=>e.scrollIntoView({block:'center',behavior:'instant'}))
      const tableCheck=async el=>{
        const info=await el.evaluate(table=>{
          const block=table.closest('.model-comparison')
          const cells=[...table.querySelectorAll('td,th')]
          const bounds=block.getBoundingClientRect()
          const clipped=cells.filter(td=>{
            const r=td.getBoundingClientRect()
            return td.scrollWidth>td.clientWidth+1||r.left<bounds.left-1||r.right>bounds.right+1
          })
          const row=cells.find(td=>td.textContent.trim()==='109482')
          let lineCount=0
          if(row){
            const range=document.createRange()
            range.selectNodeContents(row)
            lineCount=range.getClientRects().length
          }
          return {columns:table.rows[0].cells.length,clipped:clipped.length,
            overflow:Math.max(0,block.scrollWidth-block.clientWidth,table.scrollWidth-table.clientWidth),
            lineCount}
        })
        check(info.columns===3&&!info.clipped&&info.overflow<=1,[width,info])
        return info
      }
      async function visitSection(slug,linked=false){
        const end=slug+'#'+sections[slug]
        if(linked){
          const go=main.locator('a[href$="'+end+'"]')
          check(await go.count()===1,['link',end,await go.count()])
          await position(go)
          await press(go)
          await p.waitForURL('**/'+end)
          await p.waitForLoadState('networkidle')
        }else{
          await p.goto(base+'zh-cn/'+end,{waitUntil:'networkidle'})
        }
        const heading=main.locator('#'+sections[slug])
        await heading.waitFor()
        await main.evaluate((e,size)=>{e.style.fontSize=size+'px'},font)
        await p.evaluate(()=>document.fonts.ready)
        await position(heading)
        const record=await heading.evaluate(el=>{
          const page=document.documentElement
          return {heading:el.textContent.trim(),overflow:page.scrollWidth-page.clientWidth}
        })
        check(record.overflow<=1,[width,slug,record])
        visit.sections[slug]=record
        return heading
      }
      async function reveal(title,term){
        const summary=main.locator('summary').filter({hasText:title})
        await position(summary)
        await press(summary)
        const box=main.locator('details[open]').filter({hasText:title})
        await box.waitFor()
        const found=(await box.innerText()).includes(term)
        check(found,[width,title,term])
        return found
      }
      async function picture(tag,el){
        await position(el)
        const file='branches-'+tag+'-'+width+'.png'
        await p.screenshot({path:folder+'/'+file,animations:'disabled'})
        pictures.push({file,width})
      }
      await visitSection(bpe)
      await visitSection(k3,true)
      const table=main.locator('table').filter({hasText:'109482'})
      check(await table.count()===1,'K3 table')
      check((await table.innerText()).includes('3372'),'token')
      visit.k3Table=await tableCheck(table)
      check(visit.k3Table.lineCount===1,'six-digit ID must remain on one line')
      await picture('ids',table)
      visit.image=await reveal('夹在“北”和“京”','左边 1637')
      await visitSection(labels)
      await visitSection(template,true)
      const dates=main.locator('table').filter({hasText:'116、136'})
      check(await dates.count()===1,'spans')
      visit.dateTable=await tableCheck(dates)
      visit.date=await reveal('为什么每段标出五个字符','6</s>')
      const code=main.locator('details[open] code').filter({hasText:'6</s>'})
      await picture('spans',code)
      const diagram=await visitSection(molmo)
      visit.processor=(await main.innerText()).includes('processing_molmo3.Molmo3Processor')
      check(visit.processor,await diagram.innerText())
      await visitSection(experts)
      visit.answer=await reveal('第一行从 4 变成','分子仍是 28')
      await visitSection(paper,true)
      const card=main.locator('[data-mistral-router]')
      await card.waitFor()
      const choice=card.locator('[data-router-wrong]')
      const slider=card.locator('[data-expert-logit="1"]')
      check(await slider.inputValue()==='1','default')
      await context.setOffline(true)
      offline=true
      await position(choice)
      if(touch) await choice.tap()
      else await choice.press('Space')
      const inspect=async()=>{
        const output=await card.locator('[data-router-output]').innerText()
        const wrong=await card.locator('[data-router-error]').innerText()
        const selected=await card.locator('[data-router-selected]').innerText()
        check(selected.includes('专家0和5'),selected)
        const spill=await main.evaluate(()=>document.documentElement.scrollWidth-innerWidth)
        check(spill<=1,[width,spill])
        return {output,wrong,selected,spill}
      }
      visit.before=await inspect()
      await slider.press('ArrowLeft')
      await slider.press('ArrowLeft')
      check(await slider.inputValue()==='0','two half steps')
      visit.after=await inspect()
      const reset=card.locator('[data-router-reset]')
      await position(reset)
      await press(reset)
      visit.reset=(await slider.inputValue())==='1'&&!await choice.isChecked()
      offline=false
      await context.setOffline(false)
      check(visit.reset&&!visit.requests.length,visit)
      visits.push(visit)
    } finally {await context.close()}
  }
  return {visits,pictures,errors}
}
