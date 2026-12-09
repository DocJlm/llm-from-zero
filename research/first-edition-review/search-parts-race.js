async page=>{
  const {root,width,out,plan}=__CONFIG__
  const failures=[],errors=[],files=[],shots=[]
  const need=(ok,why)=>{if(!ok)throw Error(why)}
  page.on('pageerror',e=>errors.push(String(e)))
  page.on('console',m=>{
    if(m.type()!=='error')return
    if(injecting&&(/integrity|digest|Failed to load resource|全文搜索分组加载失败/i.test(m.text()))){
      failures.push(m.text().split(' TypeError')[0].slice(0,260))
    }else errors.push(m.text())
  })
  const path=name=>new URL('/llm-from-zero/'+name,root).href
  page.on('request',r=>{
    if(!r.url().includes('/assets/search/'))return
    const name=r.url().split('/llm-from-zero/').pop()
    files.push(name)
    if(r.method()!=='GET'||!/^assets\/search\/[a-f0-9]{32}\.json$/.test(name)||
       r.url()!==path(name)||r.headers().referer)errors.push('unexpected search request')
  })
  let injecting=false
  await page.setViewportSize({width,height:830})
  await page.emulateMedia({colorScheme:'dark',reducedMotion:'reduce'})
  await page.goto(root+'/course/02-computer-python/command-line-and-config')
  const open=page.getByRole('button',{name:'搜索教程'})
  const box=page.locator('.VPLocalSearchBox'), input=box.locator('input[type=search]')
  const status=box.getByRole('status')
  const empty=async()=>need(!await box.locator('a.result,.no-results').count(),'unexpected match or empty state')
  const first='把脚本名换回',second='只认文档编号',third='单个注意力'
  const held=plan[first].find(n=>!plan[second].includes(n))
  const broken=plan[third].find(n=>!plan[first].includes(n)&&!plan[second].includes(n))
  need(held&&broken,'select distinct parts')
  let release,arrived,done
  const waiting=new Promise(resolve=>{release=resolve})
  const started=new Promise(resolve=>{arrived=resolve})
  const finished=new Promise(resolve=>{done=resolve})
  await page.route(path(held),async route=>{arrived();await waiting;await route.continue();done()})
  await open.click()
  await input.fill(first)
  const hit=box.locator('a.result.selected[href*="/document-splits#"]')
  try{
    await started
    await status.waitFor()
    await empty()
    await input.fill(second)
    await hit.waitFor({timeout:20000})
  } finally {release()}
  await finished
  await page.waitForFunction(url=>performance.getEntriesByName(url).some(r=>r.responseEnd>0),path(held),{timeout:15000})
  await page.waitForTimeout(400)
  need(await hit.count()===1&&await input.inputValue()===second,'late match replaced newer query')
  const retained=await hit.getAttribute('href')
  await page.unroute(path(held))
  injecting=true
  let damaged=0
  await page.route(path(broken),async route=>{
    damaged++
    await route.fulfill({status:200,contentType:'application/json',body:'[]'})
  })
  await input.fill(third)
  await status.filter({hasText:'部分索引未能加载'}).waitFor({timeout:20000})
  await empty()
  await input.press('Enter')
  need(page.url().endsWith('/command-line-and-config'),'stale navigation')
  const errorText=await status.innerText()
  shots.push('part-error.png')
  await page.screenshot({path:out+'/'+shots[0],animations:'disabled'})
  await page.unroute(path(broken))
  need(damaged===1&&failures.some(s=>/integrity|digest/i.test(s))&&
    failures.some(s=>s.includes('全文搜索分组加载失败')),'expected integrity rejection '+JSON.stringify(failures))
  injecting=false
  await input.fill('')
  await page.waitForTimeout(280)
  await input.fill(third)
  const result=box.locator('a.result[href*="/cache-allocation#"]').first()
  await result.waitFor({timeout:16000})
  const target=await result.getAttribute('href')
  await status.waitFor({state:'detached'})
  await result.click()
  await page.waitForURL(new URL(target,root).href)
  await page.locator('main').getByText('PagedAttention单个注意力',{exact:false}).first().waitFor()
  need(files.filter(k=>k===broken).length===2,'expected a fresh request')
  for(const name of new Set([...plan[first],...plan[second],...plan[third]])){
    need(files.filter(k=>k===name).length===(name===broken?2:1),'unexpected repeat '+name)
  }
  need(files.length===new Set([...plan[first],...plan[second],...plan[third]]).size+1,'extra request')
  return {width,first,second,third,held,retained,broken,damaged,errorText,target,files,failures,errors,shots}
}
