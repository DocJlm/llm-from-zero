/** Click the four production download links and compare each browser-saved file. */
const fs = require('node:fs/promises')
const crypto=require('node:crypto')
const os=require('node:os')
const path=require('node:path')
const assert=require('node:assert/strict')
const {chromium}=require(process.argv[2]||'playwright')
const base='http://127.0.0.1:4267/llm-from-zero/zh-cn/labs/'
async function main(){
  const dest=await fs.mkdtemp(path.join(os.tmpdir(),'llm-first-four-browser-'))
  const r=JSON.parse(await fs.readFile(path.join(__dirname,'replay.json'),'utf8'))
  const browser=await chromium.launch({channel:'chrome'})
  const rows=[]
  try{
    const page=await browser.newPage({viewport:{width:390,height:844}})
    for(const slug of ['one-parameter','count-model-parameters','checkpoint-observer','practice-audit']){
      await page.goto(base+slug,{waitUntil:'networkidle'})
      const link=page.locator('.vp-doc a[href$="/first-four-labs.zip"]')
      assert.equal(await link.count(),1)
      const pending=page.waitForEvent('download')
      await link.click()
      const download=await pending
      const filename=path.join(dest,slug+'.zip')
      await download.saveAs(filename)
      assert.equal(await download.failure(),null)
      const raw=await fs.readFile(filename)
      const hash=crypto.createHash('sha256').update(raw).digest('hex')
      assert.equal(hash,r.sha256)
      rows.push({slug,filename:download.suggestedFilename(),sha256:hash,bytes:raw.length})
    }
  }finally{await browser.close()}
  await fs.writeFile(path.join(__dirname,'downloads.json'),JSON.stringify(rows,null,2)+'\n')
  console.log(JSON.stringify({pages:rows.length,download:path.join(dest,rows[0].slug+'.zip')}))
}
main().catch(e=>{console.error(e);process.exitCode=1})
