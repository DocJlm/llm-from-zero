/** Cold browser contexts, including any automatic preloads, no simulated network. */
const {chromium} = require(process.argv[2] || 'playwright')
const fs = require('node:fs/promises')
const path = require('node:path')
const crypto = require('node:crypto')
const {gzipSync} = require('node:zlib')
const dist = path.resolve(process.argv[3])
const output = path.resolve(process.argv[4])
const routes = ['course/01-understanding-models/choose-learning-route','course/01-understanding-models/model-parameters-training',
                'models/','reading','labs/crop-coordinates']
const prefix = 'http://127.0.0.1:4267/llm-from-zero/'
async function main() {
  const browser = await chromium.launch({channel:'chrome'})
  const pages = []
  try {
    for(const route of routes) {
      const ctx = await browser.newContext({viewport:{width:390,height:844}})
      try {
        const page=await ctx.newPage()
        await page.goto(prefix+'zh-cn/'+route,{waitUntil:'networkidle'})
        await page.waitForFunction(()=>Boolean(document.querySelector('#app')?.__vue_app__?.config.globalProperties.$frontmatter.id))
        const paths=await page.evaluate(prefix=>[...new Set(performance.getEntriesByType('resource')
          .map(r=>r.name).filter(s=>s.startsWith(prefix)&&new URL(s).pathname.endsWith('.js'))
          .map(s=>decodeURIComponent(s.slice(prefix.length).split('?')[0])))].sort(),prefix)
        const files=[]
        for(const asset of paths) {
          const bytes=await fs.readFile(path.join(dist,asset))
          files.push({asset,bytes:bytes.length,gzip9:gzipSync(bytes,{level:9}).length})
        }
        pages.push({route,files,bytes:files.reduce((s,f)=>s+f.bytes,0),gzip9:files.reduce((s,f)=>s+f.gzip9,0)})
      } finally {await ctx.close()}
    }
  } finally {await browser.close()}
  const themes=(await fs.readdir(path.join(dist,'assets/chunks'))).filter(s=>/^theme\..+\.js$/.test(s))
  if(themes.length!==1) throw Error('Expected one common theme chunk')
  const bytes=await fs.readFile(path.join(dist,'assets/chunks',themes[0]))
  const theme={name:themes[0],bytes:bytes.length,gzip9:gzipSync(bytes,{level:9}).length,sha256:crypto.createHash('sha256').update(bytes).digest('hex')}
  await fs.writeFile(output,JSON.stringify({scope:'JS fetched on a fresh direct visit up to network idle, unique assets; on-disk and local gzip-9 bytes',theme,pages},null,2)+'\n')
  console.log(theme,pages.map(p=>[p.route,p.bytes,p.files.length]))
}
main().catch(err=>{console.error(err);process.exitCode=1})
