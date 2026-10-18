from pathlib import Path

folder=Path('output/playwright/unified1617-formal')
source=(folder/'layout.js').read_text(encoding='utf-8')
start=source.index('    const clipboard=')
end=source.index('    await raw.locator',start)
tail=source[end:]
tail=tail.replace("await capture('desktop-vocabulary')", "await capture('desktop-vocabulary')")
prefix='''async page => {
  const checks=[],shots=[],assert=(v,m)=>{if(!v)throw Error(m)}
  const root=mode=>page.locator('[data-unified-mode="'+mode+'"]')
  const capture=async name=>{const path='output/playwright/unified1617-formal/'+name+'.png';await page.screenshot({path});shots.push(path)}
  async function dark(value){
    await page.setViewportSize({width:1440,height:1000})
    const now=await page.locator('html').evaluate(e=>e.classList.contains('dark'))
    if(now!==value)await page.getByRole('switch',{name:value?'切换为深色':'切换为浅色',exact:true}).click()
    await page.locator(value?'html.dark':'html:not(.dark)').waitFor()
  }
  try{
    const raw=root('vocabulary').locator('details.raw')
    const clipboard=await page.evaluate(()=>navigator.clipboard.readText())
    const shown=await raw.locator('pre').textContent()
    assert(clipboard.replace(/\\r\\n/g,'\\n')===shown,'only native Windows CRLF differs')
    assert(JSON.stringify(JSON.parse(clipboard))===JSON.stringify(JSON.parse(shown)),'full precision JSON exact equality')
    checks.push({clipboardJSONExact:true,normalization:'Windows CRLF to LF only',status:await root('vocabulary').getByRole('status').innerText()})
'''
with (folder/'layout-v2.js').open('x',encoding='utf-8',newline='\n') as f:f.write(prefix+tail)
search=(folder/'search.js').read_text(encoding='utf-8')
needle="    await query.fill('夹角大于90度')"
search=search.replace(needle,"    await query.fill('zzqunifiednomatch987654321')\n    await page.waitForFunction(()=>document.querySelectorAll('.VPLocalSearchBox a').length===0)\n"+needle)
search=search.replace("checks.push({bodyQuery:await query.inputValue(),hits})","assert(hits.length<4&&hits.some(h=>h.href.includes('#_7-7-')),'fresh narrow body results')\n    checks.push({bodyQuery:await query.inputValue(),hits})")
search=search.replace("search-body.png","search-body-v2.png")
with (folder/'search-v2.js').open('x',encoding='utf-8',newline='\n') as f:f.write(search)
print('follow-ups prepared; original artifacts preserved')
