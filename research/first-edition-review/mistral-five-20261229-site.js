async page => {
  const { base, folder, rows } = __CONFIG__
  const check = (ok, reason) => { if (!ok) throw new Error(JSON.stringify(reason)) }
  const cases = [], errors = [], screens = [], links = [], short = []
  for (const width of [320, 390, 768, 1280]) {
    const touch = width < 768
    const context = await page.context().browser().newContext({
      viewport: { width, height: 980 }, hasTouch: touch, locale: 'zh-CN', reducedMotion: 'reduce'
    })
    try {
      const p = await context.newPage()
      p.setDefaultTimeout(9000)
      p.on('pageerror', e => errors.push(e.message.slice(0, 140)))
      p.on('console', m => { if (m.type() === 'error' || /hydration.*mismatch/i.test(m.text())) errors.push(m.text().slice(0, 160)) })
      p.on('response', r => { if (r.status() >= 400) errors.push(r.status()) })
      p.on('request', r => { if (/^https?:/.test(r.url()) && !r.url().startsWith(base)) errors.push('external') })
      const activate = async el => {
        await el.evaluate(e => e.scrollIntoView({block:'center',behavior:'instant'}))
        if (touch) await el.tap()
        else await el.press('Enter')
      }
      const model = 'zh-cn/models/mistral-general-models#mistral-five-overlap'
      const response = await p.goto(base + model, {waitUntil:'networkidle'})
      check(response.ok(), response.status())
      const panel = p.getByRole('region', { name: '两个词元会用到几份专家权重' })
      const slider = panel.getByRole('slider')
      await panel.waitFor()
      await p.evaluate(() => document.fonts.ready)
      check(await slider.inputValue() === '6', 'initial overlap')
      for (const px of [17, 22]) {
        await p.evaluate(n => {
          document.documentElement.style.setProperty('--ev-doc-font-size', n + 'px')
          document.documentElement.classList.toggle('dark', n === 22)
        },px)
        if (touch) {
          await p.setViewportSize({width,height:640})
          const center = async el => {
            await el.evaluate(e => e.scrollIntoView({behavior:'instant',block:'center'}))
            const box = await el.boundingBox()
            check(box.y>100 && box.y+box.height<640,box)
            return box
          }
          const heading = await center(panel.locator('.toolbar strong'))
          const track = await center(slider)
          await slider.tap({position:{x:Math.round(track.width*.23),y:Math.round(track.height/2)}})
          const from = Number(await slider.inputValue())
          check(from<5,'touch low '+from)
          await slider.tap({position:{x:Math.round(track.width*.78),y:Math.round(track.height/2)}})
          const to = Number(await slider.inputValue())
          check(to>5,'touch high '+to)
          const end = await center(panel.getByRole('status'))
          short.push({width,px,heading:heading.y,track:track.y,answer:end.y,from,to})
          await p.setViewportSize({width,height:980})
        }
        for (const modelName of ['Nano','Flash']) {
          const button = panel.getByRole('button', { name: modelName, exact:true })
          await activate(button)
          check(await button.getAttribute('aria-pressed') === 'true', modelName)
          await slider.focus()
          await slider.press('Home')
          for (let n=0; n<=10; n++) {
            if (n) await slider.press('ArrowRight')
            const row = rows.find(r => r.model === modelName && r.overlap === n)
            const info = await panel.evaluate(el => {
              const ids = [...el.querySelectorAll('ol')].map(list => [...list.children].map(t => +t.textContent))
              return {
                ids, marked: el.querySelectorAll('li.shared').length,
                value: el.querySelector('input').getAttribute('aria-valuetext'),
                values: [...el.querySelectorAll('[role=status] strong')].map(e => Number(e.textContent.replaceAll(',',''))),
                repeated: el.querySelector('.range').textContent,
                font: parseFloat(getComputedStyle(el).fontSize),
                overflow: Math.max(...[el, ...el.querySelectorAll('li,ol,.answer,.legend,.toolbar,.ends,.choices')].map(e => e.scrollWidth - e.clientWidth)),
                body: document.documentElement.scrollWidth - document.documentElement.clientWidth
              }
            })
            const [a,b] = info.ids
            const same = a.filter(i => b.includes(i))
            check(same.length === n && (same.join('、') || '无') === info.repeated && info.marked === n*2, info)
            check(info.value === n+' 个重合' && info.values[0] === row.unique && info.values[1] === row.bytes,info)
            check(info.overflow<=1 && info.body<=1, {width,px,n,info})
            cases.push([width, px, modelName, n, ...info.values, info.font, info.overflow,info.body])
            if (n===6 && ((modelName==='Nano' && px===17)||(modelName==='Flash' && px===22))) {
              const name = 'panel-'+width+'-'+px+'.png'
              const tall = (await panel.boundingBox()).height > 750
              if(tall) await p.setViewportSize({width,height:1280})
              await panel.evaluate(e=>e.scrollIntoView({behavior:'instant',block:'center'}))
              check((await panel.boundingBox()).y > 96, 'clipped panel')
              await panel.screenshot({path:folder+'/'+name,animations:'disabled'})
              screens.push(name)
              if(tall) await p.setViewportSize({width,height:980})
            }
          }
        }
      }
      const follow = async (target,expected) => {
        const link = p.locator('main a[href$="#'+target+'"]:not(.header-anchor)').first()
        await activate(link)
        await p.waitForURL(url => url.hash === '#'+target)
        const heading = p.locator('main #'+target)
        await heading.waitFor()
        const title = await heading.innerText()
        check(title.includes(expected) && !(await p.locator('main .katex-error').count()), title)
        links.push([width,target])
      }
      await follow('two-sets','重复选中几个专家')
      const answer = p.locator('main summary').filter({hasText:'420, 336, 28'})
      await activate(answer)
      check((await answer.locator('..').innerText()).includes('15 种'), 'counts')
      await follow('large4-two-kinds','追两条线')
      await follow('positions-versus-values','三个位置')
      const lookup = p.locator('main summary').filter({hasText:'第二行和第三行'})
      await activate(lookup)
      check((await lookup.locator('..').innerText()).includes('[5, 1]'), 'lookup')
      await follow('mistral-five-overlap','两个词元各选十个专家')
      await panel.waitFor()
    } finally {
      await context.close()
    }
  }
  return {cases,links,errors,screens,short}
}
