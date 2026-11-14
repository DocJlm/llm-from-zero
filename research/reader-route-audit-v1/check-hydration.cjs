/** Visit every catalog URL through a direct navigation against the local production preview. */
const fs = require('node:fs/promises')
const path = require('node:path')
const { chromium } = require(process.argv[2] || 'playwright')
const directory = __dirname
const root = path.resolve(directory, '../..')
const base = 'http://127.0.0.1:4267/llm-from-zero'
const output = path.resolve(process.argv[3] || path.join(directory,'production-hydration.json'))

async function main() {
  const catalog = JSON.parse(await fs.readFile(path.join(root,'docs/.vitepress/theme/data/catalog.json'),'utf8'))
  const browser = await chromium.launch({channel:'chrome', headless:true})
  const records = []
  let cursor = 0
  async function worker() {
    const context = await browser.newContext({viewport:{width:390,height:844}})
    try {
      while (cursor < catalog.length) {
        const item = catalog[cursor++]
        const page = await context.newPage()
        const errors = new Set()
        page.on('pageerror', error => errors.add(error.message))
        page.on('console', msg => {
          if (msg.type()==='error' || /hydrat|mismatch/i.test(msg.text()) && msg.type()==='warning') errors.add(msg.text())
        })
        const url = base+item.link
        let status = null
        let width = null
        let loadedId = null
        try {
          const response = await page.goto(url,{waitUntil:'load',timeout:30000})
          status = response?.status()
          await page.waitForFunction(id=>document.querySelector('#app')?.__vue_app__?.config.globalProperties.$frontmatter.id===id,item.id,{timeout:12000})
          await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))))
          const state = await page.evaluate(()=>({
            id:document.querySelector('#app').__vue_app__.config.globalProperties.$frontmatter.id,
            width:document.documentElement.scrollWidth
          }))
          loadedId = state.id
          width = state.width
        } catch (error) {
          errors.add(error.message.split('\n')[0])
        } finally {
          await page.close()
        }
        records.push({id:item.id,route:item.link,status,loadedId,width,errors:[...errors]})
      }
    } finally {
      await context.close()
    }
  }
  try {
    await Promise.all(Array.from({length:3},()=>worker()))
  } finally {
    await browser.close()
  }
  records.sort((a,b)=>a.route.localeCompare(b.route))
  const issues=records.filter(r=>r.status!==200 || r.loadedId!==r.id || r.width!==390 || r.errors.length)
  const report={base,viewport:390,pages:records.length,uniqueRoutes:new Set(records.map(r=>r.route)).size,
                issues,records}
  await fs.writeFile(output,JSON.stringify(report,null,2)+'\n')
  console.log(JSON.stringify({pages:report.pages,issues:issues.length,sample:issues.slice(0,3)}))
  if(issues.length || report.uniqueRoutes!==catalog.length) process.exitCode=1
}
main().catch(error=>{console.error(error);process.exitCode=1})
