async page=>{
const url=__BASE__
const ctx=await page.context().browser().newContext({viewport:{width:1320,height:920},locale:'en-US',reducedMotion:'reduce'})
try{
  const login=await ctx.request.get(url+'/lab?token='+encodeURIComponent(__ACCESS__))
  if(!login.ok()) throw Error('login '+login.status())
  await ctx.route('**/*',r=> r.request().url().startsWith(url+'/')?r.continue():r.abort())
  const p=await ctx.newPage()
  p.setDefaultTimeout(25000)
  await p.goto(url+'/lab/tree/labs/06-notebook-state/practice-notebook.ipynb',{waitUntil:'domcontentloaded'})
  const nb=p.locator('.jp-NotebookPanel .jp-Notebook').first()
  await nb.waitFor()
  await nb.locator('.jp-RenderedMarkdown h1').first().waitFor()
  const cells=nb.locator('.jp-CodeCell')
const getKernel=async()=>{ const response=await ctx.request.get(url+'/api/sessions');const rows=await response.json();return rows.find(x=>x.path.endsWith('practice-notebook.ipynb'))?.kernel.id }
const launch=async()=>{
  await p.locator('.lm-MenuBar-item').filter({hasText:/^Kernel$/}).click()
  const options=p.locator('.lm-Menu .lm-Menu-item')
  const menu=options.filter({hasText:/Restart Kernel and Run All Cells/i}).first()
  const caption=await menu.innerText({timeout:6000})
  await menu.click()
  const confirm=p.locator('.jp-Dialog button.jp-mod-accept').first()
  await confirm.click({timeout:6500})
  return caption.trim()
}
const run=async i=>{
  const c=cells.nth(i)
  await c.locator('.jp-InputArea-editor').click()
  await p.keyboard.press('Shift+Enter')
}
const expectCell=async(i,n,content)=>{
  const c=cells.nth(i)
  await c.locator('.jp-InputPrompt').filter({hasText:'['+n+']'}).waitFor({state:'attached'})
  const output=c.locator('.jp-OutputArea-output').filter({hasText:content})
  await output.first().waitFor({state:'attached'})
  return {cell:i+1,at:n,output:(await output.first().innerText()).trim().slice(0,90)}
}
let selected
for(let i=0;i<50;i++){
  selected=await getKernel()
  if(selected)break
  await p.waitForTimeout(200)
}
if(!selected)return {sessions:(await (await ctx.request.get(url+'/api/sessions')).json()).map(r=>r.path),items:await p.locator('.jp-Dialog').allTextContents()}
const moved=[]
// Run cells 1,2,3 and then 2 again in a clean kernel.
await p.locator('.jp-NotebookPanel button:is([title="Restart the kernel"],[aria-label="Restart the kernel"])').first().click()
await p.locator('.jp-Dialog button.jp-mod-accept').first().click()
await p.waitForFunction(()=>[...document.querySelectorAll('.jp-NotebookPanel .jp-Toolbar [title]')].some(x=>x.title.toLowerCase().includes('idle')),null,{timeout:2500}).catch(()=>{})
for(const [step,i,value] of [[1,0,'题数'],[2,1,'0.8'],[3,2,'新的答对数'],[4,1,'0.9']]){
  await run(i)
  moved.push(await expectCell(i,step,value))
}
const action=await launch()
const summary=await expectCell(9,10,'检查通过')
const fresh=await expectCell(1,2,'0.8')
return {action,moved,summary,fresh,counts:await cells.locator('.jp-InputPrompt').allTextContents(),code:await cells.count(),notes:await nb.locator('.jp-MarkdownCell').count()}

} finally {await ctx.close()} }
