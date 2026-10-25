async page => {
 const base='http://127.0.0.1:4213/llm-from-zero/zh-cn/';
 await page.goto(base+'papers/hunyuan-auk');
 await page.setViewportSize({width:320,height:1200});
 await page.locator('.reading-toolbar').waitFor();
 await page.getByRole('button',{name:'阅读设置',exact:true}).click();
 await page.getByRole('button',{name:'恢复默认',exact:true}).click();
 await page.keyboard.press('Escape');
 await page.evaluate(()=>document.documentElement.classList.remove('dark'));
 const formulas=[];
 for(let i=0;i<await page.locator('.katex-display').count();i++){
  const el=page.locator('.katex-display').nth(i);await el.scrollIntoViewIfNeeded();
  formulas.push(await el.evaluate(e=>{const before=e.scrollLeft;e.scrollLeft=e.scrollWidth;const after=e.scrollLeft;const r={before,after,client:e.clientWidth,scroll:e.scrollWidth,overflow:getComputedStyle(e).overflowX};e.scrollLeft=0;return r}));
  await el.screenshot({path:'output/playwright/hunyuan-audio-formal/auk-formula-320-'+i+'.png'});
 }
 if(formulas.some(x=>x.scroll>x.client+1&&x.after<=0))throw Error('formula not scrollable');
 const overflow=await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1);if(overflow)throw Error('page overflow');
 return {passed:true,width:320,formulas,document_overflow:overflow,audit:page.__audioAudit||null,human_listening:false};
}
