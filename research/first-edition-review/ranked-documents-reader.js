async page => {
  const { base, reference, destination, screenshot } = __INPUT__
  const errors = []
  const visits = []
  const check = (ok, detail) => { if (!ok) throw Error(JSON.stringify(detail)) }
  page.on('pageerror', error => errors.push(error.message))
  const main = page.locator('main .vp-doc')
  const region = page.getByRole('region', { name:'逐题对比两份检索榜单' })
  const collection = region.getByRole('combobox', {name:'集合'})
  const question = region.getByRole('combobox', {name:'题号'})
  const rank = region.getByRole('combobox', {name:'维数'})
  const depth = region.getByRole('slider', {name:'查看前几名'})

  // Exercise the ordinary controls with the keyboard at each width. In a separate sweep
  // send DOM events for every valid combination and read the rendered text after Vue updates.
  for (const width of [320, 390, 1280]) {
    await page.setViewportSize({width, height:915})
    await page.goto(base+'zh-cn/course/15-applications/retrieval-answer-evaluation')
    await main.getByRole('link',{name:'逐题比较两张榜单', exact:true}).click()
    await page.waitForURL('**/labs/latent-index#same-count')
    await region.waitFor({state:'visible'})
    const lists = region.locator('dd')
    check(await lists.first().innerText()==='15、169、212、513、511', 'initial intersection')
    check(await region.locator('tbody tr').count()===10, 'ten rows')
    for (let i=0; i<5; i++) await depth.press('ArrowLeft')
    check(await lists.first().innerText()==='15、513' && await lists.nth(1).innerText()==='169、212、13','five rows')
    await depth.press('End')
    await question.selectOption('12')
    check(await lists.last().innerText()==='19、367、20、193','MED 12')
    await collection.selectOption('CISI')
    check(await question.inputValue()==='1','reset after changing collection')
    await question.selectOption('11')
    check(await lists.nth(1).innerText()==='1095、1098、372、1099' && await lists.last().innerText()==='1089','CISI 11')
    const dimensions = await region.evaluate(el => [el.clientWidth,el.scrollWidth,el.querySelector('table').scrollWidth,
      document.documentElement.clientWidth,document.documentElement.scrollWidth])
    check(dimensions[1]<=dimensions[0]+1 && dimensions[2]<=dimensions[0]+1 && dimensions[4]<=dimensions[3]+1, dimensions)
    if (width===320 && screenshot) await region.screenshot({path:screenshot})
    await question.selectOption('35')
    await rank.selectOption('10')
    await collection.selectOption('MED')
    check(await question.inputValue()==='1' && await question.locator('option').count()===30, 'bounds after CISI 35')
    await rank.selectOption('100')
    const answer = main.locator('summary').filter({hasText:'169 号'})
    await answer.press('Enter')
    check(await answer.evaluate(el=>el.parentElement.open && el.parentElement.innerText.includes('15 和 513')), 'answer')

    let sweep = 0
    if (width===390) {
      sweep = await region.evaluate(async (root, data) => {
        const [source, query, dimension] = root.querySelectorAll('select')
        const slider = root.querySelector('input')
        const change = async (element, value, type='change') => {
          element.value = String(value)
          element.dispatchEvent(new Event(type,{bubbles:true}))
          await Promise.resolve()
        }
        let tested = 0
        for (const [name, methods] of Object.entries(data)) {
          await change(source,name)
          for (const k of [10,20,50,100]) {
            await change(dimension,k)
            for (let n=1; n<=10; n++) {
              await change(slider,n,'input')
              const cases = methods.term.map((original,i) => {
                const compare = methods[k][i]
                const extract = row => row.ids.slice(0,n).filter((id,j)=>row.positions.includes(j+1))
                const a = extract(original)
                const b = extract(compare)
                return {
                  original, compare, a, b, delta:b.length-a.length,
                  groups:[b.filter(id=>a.includes(id)),b.filter(id=>!a.includes(id)),a.filter(id=>!b.includes(id))]
                }
              })
              const count = condition => cases.filter(condition).length
              const plus = count(row=>row.delta>0)
              const minus = count(row=>row.delta<0)
              const changed = count(row=>row.delta===0 && row.groups[1].length>0)
              for (const [i, row] of cases.entries()) {
                await change(query,i+1)
                const assert = (ok, key) => {
                  if (!ok) throw Error([name,k,n,i+1,key].join(' / '))
                }
                const rows = root.querySelectorAll('tbody tr')
                assert(rows.length===n,'row count')
                for (const [index, tr] of rows.entries()) {
                  assert(tr.cells[0].textContent.trim()===String(index+1),'position')
                  for (const [j, expected] of [row.original,row.compare].entries()) {
                    const cell = tr.cells[j+1].textContent
                    assert(parseInt(cell,10)===expected.ids[index],'ID')
                    assert(cell.includes('✓')===expected.positions.includes(index+1),'hit')
                  }
                }
                const found = [...root.querySelectorAll('dd')].map(el=>el.textContent.trim())
                const expected = row.groups.map(ids=>ids.join('、') || '无')
                assert(JSON.stringify(found)===JSON.stringify(expected),'membership')
                const totals = [...root.querySelectorAll('.answer p')].map(el=>el.textContent.match(/\d+/g).map(Number))
                assert(totals[0].join()===[row.original.positives,n,row.a.length,row.b.length].join(),'hits')
                assert(totals[1].join()===[cases.length,plus,minus,cases.length-plus-minus,changed].join(),'summary')
                tested++
              }
            }
          }
        }
        return tested
      }, reference)
      check(sweep===2600,sweep)
    }
    const zip = main.getByRole('link',{name:'两套集合的排名复查包',exact:true})
    const [download] = await Promise.all([page.waitForEvent('download'),zip.click()])
    check(download.suggestedFilename()==='ranked-documents.zip','filename')
    await download.saveAs(destination+'/'+width+'.zip')
    check(await download.failure()===null, 'download error')
    await download.delete()
    await main.getByRole('link',{name:'论文的两套评测',exact:true}).click()
    await page.waitForURL('**/papers/latent-index#collections')
    await main.getByRole('link',{name:'找出两份前十名单换了哪些文档',exact:true}).click()
    await page.waitForURL('**/labs/latent-index#same-count')
    check(await depth.inputValue()==='10' && await rank.inputValue()==='100','return from paper')
    visits.push({width,dimensions,sweep})
  }
  check(errors.length===0,errors)
  return {visits,errors}
}
