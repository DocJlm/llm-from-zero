async page => {
  const errors = []
  const visits = []
  const expected = [['1,600','330/384','0/96','0/96','0','0.2865','6,603.65'],
                    ['1,800','346/384','0/96','0/96','0','0.3003','7,921.56'],
                    ['2,000','332/384','0/96','0/96','0','0.2882','6,297.81']]
  const check = (ok, label) => { if (!ok) throw Error(JSON.stringify(label)) }
  page.on('pageerror', error => errors.push(error.message))
  for (const port of [4288, 4289]) {
    const root = 'http://127.0.0.1:'+port+'/llm-from-zero/'
    for (const width of [320, 390, 1280]) {
      await page.setViewportSize({width,height:900})
      await page.goto(root+'zh-cn/course/16-multimodal/unified-multimodal#unified-observed')
      const lesson = page.locator('main .vp-doc')
      await lesson.getByRole('link',{name:'为什么选第 1,800 步',exact:true}).click()
      await page.waitForURL('**/unified-multimodal#ten-validation-steps')
      await page.waitForFunction(()=>Boolean(document.querySelector('#app')?.__vue_app__))
      const table = lesson.locator('table').filter({hasText:'三项平均成功率'})
      const data = await table.locator('tbody tr').evaluateAll(rows => rows.map(row => Array.from(row.cells, c => c.innerText)))
      check(JSON.stringify(data)===JSON.stringify(expected),data)
      const bounds = await table.evaluate(table => {
        const last=table.rows[1].cells[6]
        for(let box=last.parentElement;box;box=box.parentElement){
          if(box.scrollWidth>box.clientWidth+1 && ['scroll','auto'].includes(getComputedStyle(box).overflowX)){
            box.scrollLeft=box.scrollWidth
            break
          }
        }
        const r=last.getBoundingClientRect()
        return {right:r.right,left:r.left,width:document.documentElement.clientWidth}
      })
      check(bounds.right<=bounds.width+1 && bounds.left>=0, {width,bounds})
      const link = lesson.getByRole('link',{name:'十个检查点与验证预测',exact:true})
      check(await link.evaluate(a=>a.href)===root+'labs/checkpoint-selection/checkpoint-selection.zip','zip link')
      const [file] = await Promise.all([page.waitForEvent('download'),link.click()])
      check(await file.failure()===null && file.suggestedFilename()==='checkpoint-selection.zip','download')
      await file.delete()
      check((await lesson.locator('code').allTextContents()).some(t=>t.includes('b_select_complete_v2.py --runs')), 'formal command')
      visits.push({port,width,tableRows:data.length,download:file.suggestedFilename(),rightmostColumnVisible:true})
    }
  }
  check(!errors.length,errors)
  return {visits,errors}
}
