async page => {
 const pages=['models/hunyuan-video','papers/hunyuan-video','papers/hunyuan-video15','labs/turning-boat'],results=[];
 await page.setViewportSize({width:320,height:900});
 for(const slug of pages){
  await page.goto('http://127.0.0.1:4212/llm-from-zero/zh-cn/'+slug);await page.locator('.reading-toolbar').waitFor();
  await page.getByRole('button',{name:'阅读设置',exact:true}).click();await page.locator('#reading-preferences input[min="16"]').fill('22');await page.keyboard.press('Escape');
  if(slug.startsWith('labs'))await page.locator('#full-design summary').click();
  const result=await page.evaluate(()=>({body:document.body.scrollWidth,viewport:innerWidth,offenders:[...document.querySelectorAll('.vp-doc *')].filter(e=>{const r=e.getBoundingClientRect();return r.width>0&&r.right>innerWidth+1&&!e.closest('.katex-mathml,.katex-display,table,pre')}).map(e=>({tag:e.tagName,cls:e.className,text:e.textContent.slice(0,130),right:e.getBoundingClientRect().right})).slice(0,25)}));results.push({slug,...result});
 }
 return {probe_only:true,results};
}
