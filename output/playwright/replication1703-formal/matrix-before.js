async page => {
  const checks=[]
  await page.setViewportSize({width:320,height:900})
  await page.waitForFunction(()=>document.querySelector('.VPSidebar').getBoundingClientRect().right<=1)
  const root=page.locator('[data-replication-mode="trace"]')
  await root.getByRole('combobox',{name:'数值精度',exact:true}).selectOption('float32')
  const geometry=await root.locator('.rt-matrices').evaluate(e=>({
    viewport:innerWidth,
    pageWidth:document.documentElement.scrollWidth,
    root:{client:e.closest('.rt-lab').clientWidth,scroll:e.closest('.rt-lab').scrollWidth,right:e.closest('.rt-lab').getBoundingClientRect().right},
    grid:{client:e.clientWidth,scroll:e.scrollWidth,right:e.getBoundingClientRect().right,overflow:getComputedStyle(e).overflowX},
    tables:[...e.querySelectorAll('table')].map(t=>({client:t.clientWidth,scroll:t.scrollWidth,right:t.getBoundingClientRect().right,tabindex:t.getAttribute('tabindex'),overflow:getComputedStyle(t).overflowX,lastCellRight:t.querySelector('tr:last-child td:last-child').getBoundingClientRect().right}))
  }))
  checks.push(geometry)
  return {passed:geometry.tables.every(t=>t.right<=geometry.root.right),scope:'pre-repair check of matrix extent at 320px; failure expected from inspected screenshot',checks,diagnostics:page.researchQA}
}
