async page => {
  const checks=[],shots=[],assert=(v,m)=>{if(!v)throw Error(m)}
  try{
    await page.setViewportSize({width:320,height:900});await page.waitForFunction(()=>document.querySelector('.VPSidebar').getBoundingClientRect().right<=1)
    const table=page.locator('.vp-doc table').nth(1)
    const before=await table.evaluate(e=>({tabindex:e.getAttribute('tabindex'),overflow:getComputedStyle(e).overflowX,client:e.clientWidth,scroll:e.scrollWidth}))
    assert(before.tabindex==='0'&&before.scroll>before.client&&before.overflow==='auto','table keyboard scroll semantics')
    await table.focus();for(let i=0;i<15;i++)await table.press('ArrowRight')
    await page.waitForFunction(()=>{const t=document.querySelectorAll('.vp-doc table')[1];return t.scrollLeft>=t.scrollWidth-t.clientWidth-2})
    await table.evaluate(e=>scrollTo({top:scrollY+e.getBoundingClientRect().top-130,behavior:'instant'}))
    const after=await table.evaluate(e=>({left:e.scrollLeft,rightColumn:e.querySelector('thead th:last-child').getBoundingClientRect().right,container:e.getBoundingClientRect().right,width:document.documentElement.scrollWidth,viewport:innerWidth}))
    assert(after.rightColumn<=after.container+2&&after.width<=after.viewport,'rightmost metric visible')
    checks.push({table:before,after});const shot='output/playwright/research1702-formal/mobile320-table-end.png';await page.screenshot({path:shot,animations:'disabled'});shots.push(shot)
    await page.setViewportSize({width:1440,height:1000})
    await page.getByRole('navigation',{name:'相关讲解与实验',exact:true}).getByRole('link',{name:'把一句话连回它实际采用的证据',exact:true}).click()
    await page.waitForURL('**/labs/evidence-reading')
    const sums=await page.locator('.vp-doc').getByRole('link',{name:'文件校验值',exact:true}).getAttribute('href')
    const downloaded=await page.evaluate(async href=>{const response=await fetch(href);return {status:response.status,text:await response.text()}},sums)
    const expected=[
      '5a69b7905dfaf0d28b53746d6f65e0d2c00a4d3cb1332f76ba60eeca5946efe9  evidence-reading-v1.zip',
      'a8a1521b92018c058adbddd6cb90f645eb8fd9bb215fd2fe47b9dc96d399bd86  reading-task-v1.json',
      'fed97ba4283a48a96c8e294ad2640856c858f5d227ede5de02e5f3317c971495  my-reading-template.txt'
    ].join('\n')+'\n'
    assert(downloaded.status===200&&downloaded.text===expected,'checksum file names and hashes')
    checks.push({checksumDownload:downloaded})
    const block=page.locator('.vp-doc .language-powershell')
    const buttons=await block.locator('button').evaluateAll(es=>es.map(e=>({title:e.title,ariaLabel:e.getAttribute('aria-label'),className:e.className})))
    checks.push({commandButtons:buttons})
    await page.locator('.vp-doc').getByRole('link',{name:'课程中的两个互动',exact:true}).click();await page.waitForURL('**/17-independent-research/reading-research-evidence')
    return {passed:Object.values(page.researchQA).every(a=>!a.length),checks,shots,diagnostics:page.researchQA}
  }catch(e){return {passed:false,error:String(e),checks,shots,diagnostics:page.researchQA}}
}
