async page => {
  const {width,theme,root,work,shots,archive}=__CONFIG__
  const captures=[], errors=[]
  page.on('pageerror',e=>errors.push(String(e)))
  page.on('console',m=>{ if(m.type()==='error'||/hydration.*mismatch/i.test(m.text())) errors.push(m.text()) })
  const size=height=>page.setViewportSize({width,height})
  const assert=(v,message)=>{if(!v)throw Error(message+' '+page.url())}
  const verify=async (id, count) => {
    const h=page.locator(id)
    await h.waitFor()
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'page scroll')
    const sources=page.locator('details.source-list')
    await sources.locator('summary span').filter({hasText:new RegExp('^'+count+' 条$')}).waitFor()
    assert(!await sources.evaluate(el=>el.open),'stale expanded list')
    await sources.locator('summary').press('Enter')
    assert(await sources.locator('li').count()===count,'source count')
    assert(await sources.evaluate(el=>el.scrollWidth<=el.clientWidth+1),'list scroll')
    await h.evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}))
  }
  const visit=async (url, id, count)=>{
    await page.locator('main a[href$="'+url.split('/').at(-1)+id+'"]').first().click()
    await page.waitForURL(root+url+id)
    await verify(id,count)
  }
  const shot=async (label,area)=>{
    const name=label+'-'+width+'.png'
    await size(1400)
    await area.evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}))
    await area.screenshot({path:shots+'/'+name,animations:'disabled'})
    captures.push(name)
    await size(900)
  }
  const tableCheck=async (key,expected)=>{
    const table=page.locator('main table').filter({hasText:key}).first()
    assert((await table.innerText()).includes(expected),'table values '+expected)
    await table.evaluate(el=>{el.scrollLeft=el.scrollWidth})
    const result=await table.evaluate(el=>({right:el.scrollLeft+el.clientWidth,full:el.scrollWidth}))
    assert(result.right+1>=result.full,'unreachable column')
    await table.evaluate(el=>{el.scrollLeft=0})
  }
  await size(900)
  await page.emulateMedia({colorScheme:theme,reducedMotion:'reduce'})
  await page.goto(root+'/papers/pythia',{waitUntil:'load'})
  await page.evaluate(()=>document.fonts.ready.then(()=>true))
  assert(await page.locator('html').evaluate(el=>el.classList.contains('dark'))===(theme==='dark'),'theme')
  await verify('main h1',5)
  assert((await page.locator('main').innerText()).includes('0.009861'),'ARC-Easy')
  await visit('/labs/checkpoint-observer','#per-item',5)
  await tableCheck('zh-model','−16.2226')
  await shot('nll',page.locator('main table').filter({hasText:'zh-model'}).first())
  await visit('/models/pythia','#same-step',6)
  const summary=page.locator('main p').filter({hasText:'70,426,624 个数'}).first()
  assert((await summary.innerText()).includes('最大绝对差为 0'),'tensor comparison')
  await shot('same-step',summary)
  await visit('/labs/count-model-parameters','#stored-elements',4)
  await tableCheck('95,592,502','281,715,176')
  const scalar=page.locator('main li').filter({hasText:'masked_bias'}).first()
  await shot('scalar',scalar)
  const [download]=await Promise.all([page.waitForEvent('download'),page.locator('main a[href$="/'+archive+'"]').click()])
  assert(download.suggestedFilename()===archive,'zip filename')
  await download.saveAs(work+'/'+archive)
  await visit('/models/pythia','#same-step',6)
  return {errors,width,theme,captures,sourceCounts:[5,5,6,4,6]}
}
